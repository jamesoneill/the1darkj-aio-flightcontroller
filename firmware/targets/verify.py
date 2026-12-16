"""Inspect actual linked Arm ELFs and bind the evidence to two clean runs."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import subprocess
from at32_audit import linked_boot

def require(value, error):
    if not value:
        raise ValueError(error)

def segments(raw):
    require(raw[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<HH',raw,16)==(2,40),
            'Expect a little-endian Arm ELF32 executable')
    entry, phoff = struct.unpack_from('<II',raw,24)
    stride, count = struct.unpack_from('<HH',raw,42)
    require(stride==32 and count and phoff+32*count<=len(raw),'Invalid program headers')
    regions=[]
    for i in range(count):
        kind, offset, va, _, filesz, size, flags, _ = struct.unpack_from('<8I',raw,phoff+i*32)
        if kind!=1:
            continue
        require(offset+filesz<=len(raw) and filesz<=size and 0<size<=2**32-va,'Bad extent')
        require(flags in (4,5,6),'Unexpected load permissions')
        require(all(va+size<=lo or va>=lo+n for lo,n,_,_,_ in regions),'Overlapping LOAD')
        regions.append((va,size,flags,offset,filesz))
    require(any(lo <= (entry & ~1) < lo+n and f==5 for lo,_,f,_,n in regions),'Invalid entry')
    return regions

def linked_gpio(raw,regions,nm):
    matches=re.findall(r'^([\da-f]+) [A-Za-z] ioDefUsedMask(?:\.\S+)?$',nm,re.M)
    require(len(matches)==1,'Missing GPIO lookup')
    address=int(matches[0],16)
    offsets=[ofs+address-lo for lo,_,_,ofs,n in regions if lo<=address<=lo+n-16]
    require(len(offsets)==1,'Mask location ambiguous')
    masks=struct.unpack_from('<8H',raw,offsets[0])
    require(masks==(0xffff,0xfeff,0xe000,0,0,0,0,12),'PB8 or package lookup invalid')
    return masks,offsets[0]

def audit(elf):
    raw=elf.read_bytes()
    regions=segments(raw)
    row={'sha256':hashlib.sha256(raw).hexdigest(), 'PT_LOAD':regions}
    if elf.name=='n657-ram.elf':
        nm=subprocess.check_output(['arm-none-eabi-nm',elf],text=True)
        for symbol in ('tvp_begin','tvp_step','tvp_stop','nv_analyse','nv_accept','vision_probe','stream_probe','tvp_inspect_line','bt656_inspect','nv_start','nv_feed','nv_poll','nv_queue_start','nv_claim','nv_finish','nv_take','capture_probe'):
            require(len(re.findall(r'^[a-f0-9]+ [Tt] '+symbol+r'$',nm,re.M))==1,'Missing '+symbol)
        require(len(regions)==2 and [r[2] for r in regions]==[5,6] and
                regions[0][0]==0x24000000 and regions[1][0]%32==0 and regions[1][4]==0,
                'RAM diagnostic layout drift')
    else:
        nm=subprocess.check_output(['arm-none-eabi-nm',elf],text=True)
        row['boot']=linked_boot(raw,regions,nm)
        row['io_mask'],at=linked_gpio(raw,regions,nm)
        damaged=bytearray(raw)
        damaged[at+3]|=1
        try:
            linked_gpio(damaged,regions,nm)
        except ValueError:
            row['PB8_remap_rejected']=True
        else:
            raise ValueError('Corrupt GPIO table was accepted')
        listing=subprocess.check_output(['arm-none-eabi-objdump','-d','--disassemble=taskNuronDown',elf],text=True)
        require('<nuronDownTask>' in listing and b'NURON_DOWN\0' in raw,'Diagnostic missing')
        bench=elf.name=='fc-null.elf'
        require(('<nuronSampleTick>' in listing)==bench, 'Sensor task dispatch drift')
        for name in ('nuronAdapter','nuronSamples','nuronSampleTick','nuronClaim',
                     'nuronRead','nuronWrite','nuronExchange','nuronRelease','nuronPins'):
            require(bool(re.search(r'^[a-f0-9]+ [a-zA-Z] '+name+r'$',nm,re.M))==bench,
                    'Raw capture link drift '+name)
        row['raw_sensor_capture_linked']=bench
        row['calibrated_estimator']=False
        row['task_branch']=listing.split('<taskNuronDown>:',1)[1].strip().splitlines()
    damaged=bytearray(raw)
    at=struct.unpack_from('<I',raw,28)[0]
    for i in range(struct.unpack_from('<H',raw,44)[0]):
        if struct.unpack_from('<I',raw,at)[0]==1:
            struct.pack_into('<I',damaged,at+24,7)
            break
        at+=32
    try:
        segments(damaged)
    except ValueError:
        row['RWX_rejected']=True
    else:
        raise ValueError('Corrupt permissions were accepted')
    return row

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first',type=Path)
    parser.add_argument('second',type=Path)
    a=parser.parse_args()
    require(not a.first.samefile(a.second),'Need separate runs')
    evidence={'flight_ready':False,'physical_validation':False,'fabrication_approval':False}
    for name in ['fc-null','fc-resources','n657-ram']:
        for d in (a.first,a.second):
            manifest=json.loads((d/'manifest.json').read_text())
            report=audit(d/(name+'.elf'))
            require(report['sha256']==manifest[name]['sha256'],'Manifest mismatch')
            require(name not in evidence or report==evidence[name], 'Reproduction mismatch')
            evidence[name]=report
    print(json.dumps(evidence,indent=2))

if __name__=='__main__':
    main()
