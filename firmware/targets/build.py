#!/usr/bin/env python3
"""Issue 18. Offline, isolated cross-builds only. No device or firmware write path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from wiring import PIN_MAP, check_groups
from at32_audit import source_contract

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BF = "f788303e009a5d3b5f151345db622bd756b0b7e0"
PINS = {
    "src/config": "7ae8fa24341d4105cd1ae76922c35b7daca00359",
    "lib/modules/dronecan/libcanard": "601ed35467e0ac38819df17cd7c918de19f62d58",
    "lib/modules/mavlink": "6b4243f0e54b42ddb1e65df7a3a5e8c99d15ec1f",
}
ENV = dict(os.environ, SOURCE_DATE_EPOCH="1796238960", TZ="UTC", LC_ALL="C",
           GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1")
CC = "arm-none-eabi-gcc"
BOARD = "WHOOPB0DEV"


def check(condition, why):
    if not condition:
        raise RuntimeError(why)


def call(cwd, *args, log=None):
    if log is None:
        return subprocess.check_output(args, cwd=cwd, text=True, env=ENV).strip()
    with log.open("w") as out:
        print("$", *args, file=out, flush=True)
        p = subprocess.run(args, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, env=ENV)
        print("exit", p.returncode, file=out)
    if p.returncode:
        print(*log.read_text().splitlines()[-22:], sep="\n")
        raise SystemExit(f"Build failed. See {log}")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checkout(src, dest, sha):
    check(call(src, "git", "rev-parse", "HEAD") == sha, f"pin mismatch in {src}")
    call(src, "git", "clone", "--quiet", "--no-checkout", "--local", "--no-hardlinks",
         str(src), str(dest))
    call(dest, "git", "checkout", "--quiet", "--detach", sha)
    check(call(dest, "git", "rev-parse", "HEAD") == sha, "checkout failed")


def inventory(elf, expect, forbid):
    nm = call(elf.parent, "arm-none-eabi-nm", elf.name)
    elf.with_suffix(".nm").write_text(nm + "\n")
    for s in expect:
        check(s in nm, f"{elf.name} missing {s}")
    for s in forbid:
        check(s not in nm, f"{elf.name} unexpectedly links {s}")
    size = call(elf.parent, "arm-none-eabi-size", elf.name)
    print(size, "\nsha256", digest(elf), flush=True)
    return {"size": size, "sha256": digest(elf), "map_sha256": digest(elf.with_suffix(".map"))}


def build_fc(bf, out, bench, jobs):
    mode = "fc-null" if bench else "fc-resources"
    flags = "-DWHOOP_B0_BENCH" if bench else ""
    extra = "EXTRA_LD_FLAGS=down-m4.o"
    if bench:
        src = HERE/"down"
        for name in ("at32.h","board.h","acquire.h"):
            shutil.copyfile(src/name, bf/"src/main/fc"/name)
        shutil.copyfile(HERE.parent/"flow_velocity.h", bf/"src/main/fc/flow_velocity.h")
        call(bf, CC, "-mcpu=cortex-m4", "-mfloat-abi=hard", "-mfpu=fpv4-sp-d16", "-mthumb",
             "-std=c11", "-pedantic", "-Wall", "-Wextra", "-Werror", "-fno-fast-math",
             "-fno-lto", "-O2", "-I"+str(HERE.parent), "-c", src/"board.c", "-o", "board-m4.o",
             log=out/"board-m4.log")
        extra += " board-m4.o"
    call(bf, "make", f"-j{jobs}", "elf", "CONFIG_DIR=../local/firmware/targets",
         f"CONFIG={BOARD}", f"EXTRA_FLAGS={flags}", extra, log=out / (mode + ".log"))
    for ext in (".map", ".elf"):
        name = f"betaflight_AT32F435G_{BOARD}{ext}"
        shutil.copyfile(bf / "obj/main" / name, out / (mode + ext))
    required = ["taskNuronDown", "nuronDownTask", "nuronDownLog", "nuronDownBind", "down_poll_flow", "down_poll_range", "down_estimate", "flow_estimate_ground_speed", "icm426xxGyroInit", "gpsUpdate", "crsfFrameStatus", "max7456", "adcInit"]
    adapter = ["nuronSampleTick","nuronSamples","nuronAdapter"]
    motor = ["dshotPwmEnableMotors", "esc4wayProcess", "escSerialWriteByte"]
    return inventory(out / (mode + ".elf"),
                     required + (adapter + ["motorNullVTable", "motorEnableNull"] if bench else motor),
                     motor if bench else adapter)


def build_acquisition(bf, out):
    src = HERE/"down"
    sources = [src/"acquire.c", HERE.parent/"flow_velocity.c"]
    host = bf/"acquisition-host"
    flags = ("-std=c11", "-pedantic", "-Wall", "-Wextra", "-Werror", "-I"+str(HERE.parent))
    call(bf, "gcc", *flags, "-fsanitize=undefined", "-fno-sanitize-recover=all",
         *sources, src/"test.c", "-lm", "-o", host)
    call(bf, host, log=out/"acquisition-host.log")
    arch = ("-mcpu=cortex-m4", "-mfloat-abi=hard", "-mfpu=fpv4-sp-d16", "-mthumb")
    name = "down-m4.o"
    sources.append(src/"down_task.c")
    flags += ("-fno-fast-math", "-fno-lto",)
    call(bf, "gcc", *flags, "-O2", "-fsanitize=undefined", "-fno-sanitize-recover=all",
         *sources, src/"test_task.c", "-lm", "-o", host)
    call(bf, host, log=out/"diagnostic-host.log")
    call(bf, CC, *arch, *flags, "-O2", "-nostdlib", "-r", *sources, "-o", name,
         log=out/"acquisition-m4.log")
    symbols = call(bf, "arm-none-eabi-nm", name)
    check(not call(bf, "arm-none-eabi-nm", "-u", name), "unresolved acquisition dependency")
    for symbol in ("down_poll_flow", "down_poll_range", "down_estimate", "flow_estimate_ground_speed"):
        check(symbol in symbols, "missing acquisition symbol "+symbol)
    (out/"acquisition-m4.nm").write_text(symbols+"\n")
    return {"sha256": digest(bf/name), "betaflight_diagnostic_task": True, "adapters_bound": False, "raw_diagnostic_adapter": "fc-null only", "calibrated": False}


def build_line_probe(bf, out):
    src = HERE/"n657"
    units = [src/"line.c", src/"selftest.c", src/"stream.c", src/"stream_probe.c", src/"vision.c", src/"capture.c",
             HERE.parent/"tvp5150_start.c", HERE.parent/"ai_link.c"]
    host = bf/"line-host"
    call(bf, "gcc", "-std=c11", "-pedantic", "-Wall", "-Wextra", "-Werror",
         "-I"+str(HERE.parent), "-DHOST_TEST", *units, "-o", host)
    call(bf, host, log=out/"line-host.log")
    platform = Path("src/platform/STM32")
    arch = ("-mcpu=cortex-m55", "-mfloat-abi=soft", "-mthumb")
    objects = []
    for unit in [platform/"startup/startup_stm32n657xx.s", *units]:
        obj = unit.stem + ".o"
        call(bf, CC, *arch, "-ffreestanding", "-Wall", "-Wextra", "-Werror", "-Oz",
             "-ffunction-sections", "-fdata-sections", "-I"+str(HERE.parent),
             "-c", unit, "-o", obj)
        objects.append(obj)
    name = "n657-ram"
    call(bf, CC, *arch, "-nostartfiles", "-nostdlib",
         "-T"+str(platform/"link/STM32N657XX_RAM.ld"), *objects,
         "-Wl,--gc-sections,-u,eepromData,-Map,n657-ram.map", "-o", name+".elf",
         log=out/"n657-ram.log")
    for ext in (".map", ".elf"):
        shutil.copyfile(bf/(name+ext), out/(name+ext))
    return inventory(out/(name+".elf"),
                     ["Reset_Handler", "bt656_inspect", "ai_link_crc16_ccitt", "self_test_code",
                      "tvp_begin", "tvp_step", "tvp_stop", "nv_analyse", "nv_accept", "vision_probe", "stream_probe", "tvp_inspect_line",
                      "nv_start", "nv_feed", "nv_poll", "nv_queue_start", "nv_claim", "nv_finish", "nv_take", "capture_probe", "eepromData"], ["motorDevInit"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bf", type=Path, required=True, help="Local pinned Betaflight checkout with submodules")
    p.add_argument("--netlist", required=True, type=Path, help="Fresh native KiCad XML")
    p.add_argument("--out", type=Path, required=True, help="New empty output directory outside the repo")
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    src, out = args.bf.resolve(), args.out.resolve()
    check(1 <= args.jobs <= 32, "invalid job count")
    check(out != ROOT and ROOT not in out.parents, "keep binary outputs outside the repository")
    check(call(ROOT, CC, "-dumpversion") == "13.3.1", "use Arm GNU Toolchain 13.3.Rel1")
    out.mkdir(parents=True, exist_ok=False)
    result = {"betaflight": BF, "submodules": PINS,
              "compiler": call(ROOT, CC, "--version").splitlines()[0],
              "resource_map_sha256": digest(ROOT/"firmware/pilot015/betaflight-resources.h"),
              "pin_map_sha256": digest(ROOT/"firmware/pilot015/pin-resource-allocation.csv"),
              "board_sha256": digest(HERE/"configs"/BOARD/"config.h"),
              "patch_sha256": digest(HERE/"bf-local.diff"),
              "nuron_sha256": digest(HERE/"bf-nuron.diff"),
              "flight_ready": False, "physical_validation": False, "fabrication_approval": False}
    resources = call(ROOT, "python3", "firmware/check_fc_resources.py", "--netlist",
                     str(args.netlist.resolve()))
    (out/"netlist-check.json").write_text(resources + "\n")
    check(json.loads(resources)["resource_consistency_passed"], "resource check failed")
    result["endpoint_checks"] = check_groups(ET.parse(args.netlist))
    result["netlist_sha256"] = digest(args.netlist)
    result["diagnostic_source_sha256"] = {
        str(f.relative_to(ROOT)): digest(f)
        for f in sorted([*(HERE/"down").glob("*.[ch]"), *(HERE/"n657").glob("*.[ch]"),
                         HERE/"build.py", HERE/"wiring.py", HERE/"at32_audit.py", PIN_MAP, HERE/"verify.py", HERE.parent/"check_fc_resources.py",
                         *(HERE.parent/name for name in ("ai_link.h", "ai_link.c",
                                                         "tvp5150_start.h", "tvp5150_start.c",
                                                         "flow_velocity.h", "flow_velocity.c"))])
    }
    with tempfile.TemporaryDirectory(prefix="whoop.") as td:
        root = Path(td)
        bf = root/"bf"
        checkout(src, bf, BF)
        check(call(bf, "git", "rev-list", "-n", "1", "2026.12.1") == BF, "missing Betaflight tag")
        for path, pin in PINS.items():
            check(call(bf, "git", "rev-parse", "HEAD:"+path) == pin, "submodule pin mismatch")
            checkout(src/path, bf/path, pin)
        call(bf, "git", "apply", "--check", str(HERE/"bf-local.diff"))
        call(bf, "git", "apply", str(HERE/"bf-local.diff"))
        # Restore the single context prefix for blank lines in the unified diff.
        patch = root / "nuron.patch"
        patch.write_text("".join((line or " ") + "\n"
                                 for line in (HERE/"bf-nuron.diff").read_text().splitlines()))
        call(bf, "git", "apply", "--check", str(patch))
        call(bf, "git", "apply", str(patch))
        result["at32"] = source_contract(bf)
        print(json.dumps(result["at32"], sort_keys=True), flush=True)
        for relative in ("firmware/targets/configs/"+BOARD+"/config.h",
                         "firmware/pilot015/betaflight-resources.h"):
            dest = root / "local" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/relative, dest)
        result["acquisition-m4"] = build_acquisition(bf, out)
        result["n657-ram"] = build_line_probe(bf, out)
        result["fc-null"] = build_fc(bf,out,True,args.jobs)
        result["fc-resources"] = build_fc(bf,out,False,args.jobs)
    (out/"manifest.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
