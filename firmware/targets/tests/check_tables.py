"""Verify both imported setup sequences against explicit pinned checkouts."""
from pathlib import Path
import hashlib
import subprocess
import sys
import re

def source(repo, pin, name, sha):
    data = subprocess.check_output(['git','-C',repo,'show',pin+':src/'+name])
    if hashlib.sha256(data).hexdigest()!=sha: raise ValueError(name)
    return data.decode('utf8')

pmw=source(sys.argv[1], '374d488ebbf23b51797ea18141eec8e9c4d9bdd7', 'Bitcraze_PMW3901.cpp',
           '15b45b16faff735496511ca3c0b41d14ad7f1cda80d7f1112b42db33163314c3')
tof=source(sys.argv[2], '5aa46e743913186c448aaf86dd0f12071fddc0a2','vl53l1x_class.cpp',
           '3e4d7d6fa0bee4b279fdd1c095b40db615c694441007995d0a38cd378f64a317')
tables=(Path(__file__).resolve().parents[1]/'down/sensor_tables.h').read_text()
words=r'(0x[0-9a-fA-F]+)'
pmw=pmw.split('::initRegisters()')[1].split('}')[0]
tof=tof.split('VL51L1X_DEFAULT_CONFIGURATION[]')[1].split('}')[0]
def writes(text):
    return re.findall(r'registerWrite\('+words+', '+words+r'\);',text)
profile=re.findall(r'\{'+words+', '+words+r'\}',tables)
registers=re.findall(words,tables.split('range_init[] = {')[1])
if len(profile)!=73 or writes(pmw)!=profile: raise ValueError("PMW register mismatch")
if ('PMW_WAIT_AT = '+str(len(writes(pmw.split('delay(100)')[0])))) not in tables:
    raise ValueError("PMW wait offset")
if len(registers)!=91 or registers!=re.findall(r'^\s*'+words,tof,re.M):
    raise ValueError("ST register mismatch")
print('PASS pinned Bitcraze 73 register pairs and delay, ST 91 default bytes')
