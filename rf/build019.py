"""Compile and inspect RX in disposable clones. No upload action or flashable output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import target019
from integrity019 import verify_image
from verify_integrated import require

VERSIONS = {
    'platforms/espressif8266': '4.2.1',
    'packages/toolchain-xtensa': '2.100300.220621',
    'packages/tool-scons': '4.40801.0',
    'packages/tool-esptool': '1.413.0',
    'packages/tool-esptoolpy': '1.30000.201119',
    'packages/framework-arduinoespressif8266': '3.30102.0',
}
LIBRARIES = {
    'NeoPixelBus': '2.8.4', 'ArduinoJson': '7.4.2',
    'ESPAsyncTCP': '2.0.0', 'ESPAsyncWebServer': '3.8.1',
}
MAVLINK = 'e54a8d2e8cf7985e689ad1c8c8f37dc0800ea87b'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def offline_options(options):
    """Reject changed defaults, credentials or malformed fields before offline replay."""
    wanted = {'wifi-on-interval': 60, 'domain': 0, 'lock-on-first-connection': True}
    require(type(options) is dict and set(options) == set(wanted) | {'flash-discriminator'},
            'Unknown or absent RX option')
    for key, expected in wanted.items():
        require(type(options[key]) is type(expected) and options[key] == expected,
                'Unexpected RX default ' + key)
    seed = options['flash-discriminator']
    require(type(seed) is int and 1 <= seed <= 0xffffffff, 'Invalid discriminator')
    # Upstream generates a fresh discriminator for actual devices. For this
    # disposable test fixture derive it solely from the two fixed Git revisions.
    revision = (target019.ELRS + '/' + target019.TARGETS).encode('ascii')
    return {**wanted, 'flash-discriminator': int(digest(revision)[:8], 16) or 1}


def check_tail(image, offset, entry):
    """Account for every byte after the four fixed metadata slots."""
    require('logo_file' not in entry and entry.get('prior_target_name'), 'Unexpected target trailer')
    trailer = bytes.fromhex('beefcafe') + entry['prior_target_name'].upper().encode('ascii') + bytes(1)
    require(len(trailer) == 23 and image[offset+2704:] == trailer, 'Missing or changed target trailer')
    return len(trailer)


def read_json(path):
    return json.loads(path.read_bytes())


def metadata(raw):
    """Parse the ESP8285 application segment table and ELRS metadata, independently."""
    require(len(raw)>=0x1008 and raw[:2] == b'\xe9\x02' and raw[0x1000:0x1001] == b'\xe9', 'ESP8285 header')
    n = raw[0x1001]
    require(0 < n <= 16, 'Segment count')
    pos = 0x1008
    for _ in range(n):
        require(pos + 8 <= len(raw), 'Truncated segment')
        pos += 8 + struct.unpack_from('<I', raw, pos+4)[0]
    # Checksum ends at a multiple of 16 after the last payload byte.
    start = (pos + 16) & ~15
    require(start + 2704 <= len(raw) <= 0xf3000, 'Metadata extent or FS overlap')
    fields = raw[start:start+2704]
    product, lua, options, layout = [fields[a:b].rstrip(b'\0').decode()
        for a,b in [(0,128),(128,144),(144,656),(656,2704)]]
    return start, product, lua, json.loads(options), json.loads(layout or '{}')


def run(*args, cwd, env):
    subprocess.run(args, cwd=cwd, check=True, env=env, stdin=subprocess.DEVNULL, stdout=sys.stderr)


def capture(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def memory_map(core, output):
    objdump = (core/'packages/toolchain-xtensa/bin/xtensa-lx106-elf-objdump').resolve()
    headers = capture(objdump, '-h', 'firmware.elf', cwd=output)
    sections = {}
    for name,size,addr in re.findall(r'^\s*\d+\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)',headers,re.M):
        if int(addr,16):
            sections[name] = dict(vma='0x'+addr,bytes=int(size,16))
    require({'.data','.noinit','.text','.irom0.text','.text1','.rodata','.bss'} <= sections.keys(),
            'Missing ESP8285 section')
    require(sections['.irom0.text']['vma']=='0x40201010', 'Linker layout drift')
    return sections


def build(targets, firmware, xml, core, local_libs, mavlink):
    from offline019 import block_network, seed
    block_network()
    require(capture('git','rev-parse','HEAD',cwd=mavlink)==MAVLINK,'wrong local MAVLink repository')
    locked = target019.main(targets, firmware, xml)
    require(locked == read_json(Path(__file__).with_name('target019.lock.json')), 'Target lock drift')
    env = {k:v for k,v in os.environ.items() if not k.startswith('PLATFORMIO_')}
    env.update(PLATFORMIO_CORE_DIR=str(core.resolve()), PLATFORMIO_SETTING_ENABLE_TELEMETRY='no',
               CI='true', GIT_TERMINAL_PROMPT='0')
    env.update(GIT_ALLOW_PROTOCOL='file', GIT_CONFIG_COUNT='1',
               GIT_CONFIG_KEY_0='url.'+mavlink.resolve().as_uri()+'.insteadOf',
               GIT_CONFIG_VALUE_0='https://github.com/mavlink/c_library_v2.git')
    pio = [sys.executable,'-I','-m','platformio']
    with TemporaryDirectory(prefix='elrs019-') as directory:
        tmp=Path(directory)
        require(capture(*pio,'--version',cwd=tmp)=='PlatformIO Core, version 6.1.18','PlatformIO version')
        src=tmp/'elrs/src'
        hw=src/'hardware'
        for repo,dst,sha in [(firmware,src.parent,target019.ELRS),(targets,hw,target019.TARGETS)]:
            run('git','clone','-q','--no-hardlinks','--no-checkout',str(repo.resolve()),str(dst),cwd=tmp,env=env)
            run('git','checkout','-q','--detach',sha,cwd=dst,env=env)
        require(capture('git','describe','--all','--exact-match',cwd=src).endswith('/4.1.0'),
                'Checkout must include ExpressLRS 4.1.0 tag')
        require(not (src/'super_defines.txt').exists(), 'Local credential overrides not allowed')
        pinned=seed(src/'.pio/libdeps'/target019.ENV,LIBRARIES,local_libs)
        run(*pio,'run' ,'-e',target019.ENV,'-j','4',cwd=src,env=env)
        deps=src/'.pio/libdeps'/target019.ENV
        for folder,versions in [(core,VERSIONS),(deps,LIBRARIES)]:
            for name,version in versions.items():
                require(read_json(folder/name/'.piopm')['version']==version,name+' version mismatch')
        require(capture('git','rev-parse','HEAD',cwd=deps/'c_library_v2')==MAVLINK,'MAVLink revision')
        out=src/'.pio/build'/target019.ENV
        elf=(out/'firmware.elf').read_bytes()
        require(elf[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<HH',elf,16)==(2,94),
                'Expected Xtensa 32-bit little-endian executable')
        image=out/'firmware.bin'
        bare=image.read_bytes()
        end,product,_,options,layout=metadata(bare)
        require(product=='Unified' and not layout, 'Expected bare unified image')
        require(len(bare) == end + 2704, 'Unexpected bytes on unified input')
        integrity = verify_image(bare, end)
        options = offline_options(options)
        # Use the upstream configurator on the temporary image only. Its RF coefficients
        # are inherited uncalibrated values and must never be treated as a B0 setting.
        run(sys.executable,'python/UnifiedConfiguration.py','--target',locked['upstream'],
            '--options',json.dumps(options, sort_keys=True),str(image),cwd=src,env=env)
        raw=image.read_bytes()
        offset,product,lua,actual,profile=metadata(raw)
        require(offset==end and bare[:end]==raw[:end] and options==actual, 'Application changed')
        entry=read_json(hw/'targets.json')['anyleaf']['rx_2400']['single-radio']
        require(product==entry['product_name'] and lua==entry['lua_name'], 'Product mismatch')
        require(verify_image(raw, offset)==integrity, 'RX integrity changed')
        tail_bytes=check_tail(raw, end, entry)
        require(offline_options(actual) == options, 'Options changed')
        expected=read_json(hw/target019.LAYOUT)
        require(profile=={**expected, **entry['overlay']}, 'Hardware overlay mismatch')
        require(target019.resolve(entry,profile)==locked['hardware'], 'GPIO mismatch')
        return dict(offline_library_digests=pinned, sockets_disabled=True, integrity=integrity, platformio='6.1.18',versions=VERSIONS,libraries=LIBRARIES,mavlink=MAVLINK,
            firmware=target019.ELRS,targets=target019.TARGETS,environment=target019.ENV,
            target=locked['upstream'], native_xml_sha256=digest(xml.read_bytes()),
            application_bytes=end, application_sha256=digest(raw[:end]),elf_sha256=digest(elf),
            sections=memory_map(core,out),
            configured_bytes=len(raw), configured_sha256=digest(raw),
            offline_test_only=True, trailer_bytes=tail_bytes, options=options,
            gpio_count=len(locked['hardware']['gpio']),profile_roundtrip=True,
            target_compiled=True, firmware_retained=False, pa_calibrated=False,
            physical_validation=False, flash_allowed=False, approval=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('targets','firmware','xml','core','local_libs','mavlink'):
        parser.add_argument(name,type=Path)
    print(json.dumps(build(**vars(parser.parse_args())),indent=2))
