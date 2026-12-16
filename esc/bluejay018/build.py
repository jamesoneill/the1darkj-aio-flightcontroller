"""Offline A/X comparison. Explicit local fixtures only, never a board release."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from bb51_paths import inspect_paths, verify_interfaces
from lower import check, Lower
from topology import SHA, audit, extract

TREE = '2a7dc8bc85a735c7deddf8f827a162af1f7a894a'
AS31 = '0b45d13387f5c7f5b99f79c323b999edb65282d1025081d39067154b2d013063'
FIXTURES = {
    '5_24': 'ea861f300bdfc12bfaf3f88d82c53ba4610039b83f160f131725b573f7e0865b',
    '10_48': 'd93e9be4985ed21866c4e3e802c991a825d6d724e5956e88e376912ed1e8307a',
    '20_96': 'd85d735d5472469cb9c3114a99a22946186d9a679250dd39ed51f4b5f3061c30',
    '120_24': '59cb26f3bf0f4c04fc25c32f6f48bebd00e7e73ec43f2485760007f884030b9e',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def decode(data):
    rom = {}
    ended = False
    for row in data.splitlines():
        check(not ended and row.startswith(b':'), 'invalid HEX line')
        rec = bytes.fromhex(row[1:].decode('ascii'))
        check(len(rec) >= 5 and len(rec) == rec[0]+5 and sum(rec)%256 == 0, 'HEX length/checksum')
        if rec == bytes.fromhex('00000001ff'):
            ended = True
            continue
        check(rec[3] == 0 and rec[0], 'unsupported HEX record')
        for addr,val in enumerate(rec[4:-1],int.from_bytes(rec[1:3],'big')):
            check(addr not in rom and (addr < 0x4000 or 0xf000 <= addr < 0xf7fd),
                  'overlap or reserved address')
            rom[addr] = val
    check(ended and rom, 'missing image or EOF')
    return rom


def inspect(rom, dt, pwm):
    def block(a,n):
        return bytes(rom[i] for i in range(a,a+n))
    check(block(0,3) == bytes.fromhex('022ffd') and rom[0x2ffd] == 2, 'reset vector')
    entry = int.from_bytes(block(0x2ffe,2),'big')
    check(0x80 <= entry < 0x2ffd and rom[entry+21] == 0x12, 'startup call')
    off = int.from_bytes(block(entry+22,2),'big')
    check(block(off,16) == bytes.fromhex('c290 c292 c294 d291 d293 d295 75d5ff 22'),
          'bridge inactive levels')
    check(block(entry+39,15) == bytes.fromhex('75902a 75f23f 75a53f 75902a 75d5ff'),
          'P1 latch must precede push-pull')
    check(block(0x3040,16) == f'#A_X_{dt:02d}#'.ljust(16).encode() and
          block(0x3050,16) == b'#BLHELI$EFM8B51#' and rom[0x300a] == pwm,'settings')
    return {'bb51':inspect_paths(rom, dt, pwm), 'entry':hex(entry),'off':hex(off),'populated_bytes':len(rom),
            'memory_sha256':sha(b''.join(a.to_bytes(2,'big')+bytes([v]) for a,v in sorted(rom.items())))}


def assemble(src, assembler, dt, pwm):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        def run(source):
            (root/'candidate.asm').write_text(source)
            p = subprocess.run([assembler,'-l','candidate.asm'],cwd=root,check=True,
                               capture_output=True,timeout=20,text=True)
            check((p.stdout+p.stderr).splitlines()==['Begin Pass #1','Begin Pass #2'], p.stderr)
            return (root/'candidate.lst').read_text()
        lower = Lower(src,dt,[24,48,96].index(pwm))
        first = run(lower.emit())
        check(len(lower.files) == 20, 'unexpected included files')
        code = lower.relax(first)
        listing = run(code)
        data = (root/'candidate.hex').read_bytes()
        rom = decode(data)
        return rom, {**inspect(rom,dt,pwm),'input_files':len(lower.files),
                     'lowered_sha256':sha(code.encode()),'listing_sha256':sha(listing.encode()),
                     'hex_sha256':sha(data)}, data


def address_map(rom):
    intervals = []
    for address in sorted(rom):
        if not intervals or address != intervals[-1][1]:
            intervals.append([address, address])
        intervals[-1][1] += 1
    return [{'start': hex(a), 'end_exclusive': hex(b), 'bytes': b-a,
             'sha256': sha(bytes(rom[i] for i in range(a, b)))} for a,b in intervals]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for key in ('bluejay','as31','references','netlist'):
        args.add_argument('--'+key,type=Path,required=True)
    args.add_argument('--comparison-output', type=Path, help='new local directory for unqualified comparison files')
    a = args.parse_args()
    assembler = a.as31.resolve()
    check(sha(assembler.read_bytes()) == AS31, 'unexpected assembler')
    layout = extract(a.bluejay)
    netlist = ET.parse(a.netlist)
    board = audit(layout,netlist)
    board['io'] = verify_interfaces(netlist)
    board['netlist_sha256'] = sha(a.netlist.read_bytes())
    git = ['git','-C',str(a.bluejay)]
    for ref in (SHA,'v0.21.1-RC1'):
        check(subprocess.check_output(git+['rev-parse',ref+':src'],text=True).strip()==TREE,
              'upstream source differs')
    results = {}
    outputs = {}
    with tempfile.TemporaryDirectory() as work:
        # Use tracked content only. Never run upstream scripts or read checkout overrides.
        src = Path(work)
        tree = subprocess.check_output(git+['ls-tree','-r',TREE],text=True)
        for line in tree.splitlines():
            metadata,name=line.split('\t')
            mode,kind,oid=metadata.split()
            check(mode in ('100644','100755') and kind=='blob' and
                  (src/name).resolve().is_relative_to(src),'source tree entry')
            (src/name).parent.mkdir(exist_ok=True,parents=True)
            data = subprocess.check_output(git+['cat-file','blob',oid])
            check(hashlib.sha1(f'blob {len(data)}'.encode()+bytes(1)+data).hexdigest()==oid,'source file')
            (src/name).write_bytes(data)
        for fixture, digest in FIXTURES.items():
            dt,pwm=map(int,fixture.split('_'))
            first = assemble(src,assembler,dt,pwm)
            second = assemble(src,assembler,dt,pwm)
            check(first == second,'non-reproducible assembly')
            ref = (a.references/f'upstream{fixture}.hex').read_bytes()
            check(sha(ref)==digest, 'wrong reference')
            check(first[0]==decode(ref), 'reference address or byte mismatch')
            for n, run in enumerate((first, second), 1):
                outputs[f'A_X_{fixture}.run{n}.NO-FLASH.hex.fixture'] = run[2]
            results[fixture] = {**first[1], 'address_map': address_map(first[0]),
                                'run_hex_sha256':[sha(run[2]) for run in (first, second)],
                                'reference_sha256':digest,'identical_builds':2,
                                'all_addresses_and_bytes_match':True}
    if a.comparison_output:
        # Only after all tuples match. Never overwrite a previous run.
        a.comparison_output.mkdir(mode=0o700)
        (a.comparison_output / 'README.txt').write_text(
            'Offline comparison fixtures only. Never flash or distribute. No approved ESC timing.\n'
            f'Bluejay {SHA}. See upstream GPL and Silicon Labs terms.\n')
        for name, data in outputs.items():
            path = a.comparison_output / name
            path.write_bytes(data)
            check(path.read_bytes() == data, 'comparison output changed')
    print(json.dumps(dict(assembler_sha256=AS31,bluejay_src_tree=TREE,board=board,
                          comparison_only=results,selected_pwm=None,selected_deadtime=None,
                          approved_for_flash=False,qualified_board_target=False),indent=2))


if __name__ == '__main__':
    main()
