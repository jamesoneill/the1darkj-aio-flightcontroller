"""Populate a fresh PlatformIO cache for the locked #19 offline replay on Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from build019 import LIBRARIES, VERSIONS
from offline019 import tree
from verify_integrated import require


LIB_OWNERS = dict(NeoPixelBus="makuna", ArduinoJson="bblanchon",
                  ESPAsyncWebServer="esp32async", ESPAsyncTCP="esp32async")


class LockedArchive:
    """Check the actual downloaded or cached file before PlatformIO unpacks it."""

    def download(self, url, checksum=None):
        require(checksum == self.expected, "Registry mirror checksum differs from lock")
        path = super().download(url, checksum)
        with open(path, "rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        require(actual == self.expected, f"Archive expected {self.expected}, got {actual}")
        self.verified = True
        return path


def provision(dest):
    core = dest / "core"
    core.mkdir()
    os.environ["PLATFORMIO_CORE_DIR"] = str(core)
    os.environ["PLATFORMIO_SETTING_ENABLE_TELEMETRY"] = "no"
    from platformio import __version__
    from platformio.package.manager.library import LibraryPackageManager
    from platformio.package.manager.platform import PlatformPackageManager
    from platformio.package.manager.tool import ToolPackageManager

    class Platform(LockedArchive, PlatformPackageManager):
        pass

    class Tool(LockedArchive, ToolPackageManager):
        pass

    class Library(LockedArchive, LibraryPackageManager):
        pass

    require(__version__ == "6.1.18", "Unexpected PlatformIO")
    libs = dest / "libs"
    libs.mkdir()
    locks = json.loads(Path(__file__).with_name("offline019.lock.json").read_text())
    require(set(locks) == set(LIBRARIES) == set(LIB_OWNERS), "Unexpected library list")
    managers = {"platforms": Platform(), "packages": Tool()}
    records = json.loads(Path(__file__).with_name("archives019.lock.json").read_text())
    require(len(records) == len(LIBRARIES) + len(VERSIONS), "Unexpected archive count")
    for package, version in {**VERSIONS, **LIBRARIES}.items():
        if package in LIBRARIES:
            name = package
            owner = LIB_OWNERS[name]
            directory = libs / (name + "@" + version)
            directory.mkdir()
            manager = Library(str(directory))
            path = directory / name
        else:
            kind, name = package.split("/")
            owner = "platformio"
            manager = managers[kind]
            path = core / package
        spec = manager.ensure_spec(f"{owner}/{name}@{version}")
        print("Resolving", spec.humanize(), flush=True)
        registry = manager.fetch_registry_package(spec)
        release = manager.pick_best_registry_version(registry["versions"], spec)
        require(release and release["name"] == version, "Release drift: " + name)
        archive = manager.pick_compatible_pkg_file(release["files"])
        require(archive, "No compatible archive for " + name)
        sha = archive["checksum"]["sha256"]
        record = dict(name=name, version=version, owner=owner, archive_sha256=sha)
        print(json.dumps(record), flush=True)
        require(record in records, f"Unreviewed archive {record}")
        manager.expected = sha
        manager.verified = False
        # PlatformIO installs only the chosen registry release, without floating dependencies.
        manager.install(spec, skip_dependencies=True)
        require(manager.verified, name + " archive not checked")
        metadata = json.loads((path / ".piopm").read_text())
        require(metadata["version"] == version, name + " package mismatch")
        if package in LIBRARIES:
            record["tree_sha256"] = tree(path)
            require(record["tree_sha256"] == locks[name],
                    f"{name} locked {locks[name]} actual {record['tree_sha256']}")
        with (dest / "registry.jsonl").open("a") as stream:
            print(json.dumps(record, sort_keys=True), file=stream)
    crc_source = core / "packages/framework-arduinoespressif8266/tools/elf2bin.py"
    require(hashlib.sha256(crc_source.read_bytes()).hexdigest() ==
            "3e0bc208e0c783eca57a29829eb9b0d30731163154215d97b6c7d79206f367b4",
            "Arduino image builder differs from reviewed source")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    provision(parser.parse_args().destination.resolve())
