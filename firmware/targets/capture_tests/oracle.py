"""Generate digital lines in ITU-R BT.656-5 numbering. No target or transport."""
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import csv

def check_pins(xml):
    # ST DS14791 rev 11 table 21, pages 125-127, 133. Alternate input study.
    pins = (("P11","PA9",9),("R11","PA10",9),("A8","PC8",9),("B8","PC9",9),
            ("C14","PB0",9),("G14","PN9",10),("D15","PB6",9),("E12","PB7",9),
            ("P13","PA6",9))
    src = Path(__file__).resolve().parents[3]/"integrated/revb0/13-ai-n657-pinmap.csv"
    with src.open(newline="") as fp:
        rows = {r["ball"]:r for r in csv.DictReader(fp)}
    tree = ET.parse(xml)
    for i,(ball,pad,af) in enumerate(pins):
        net = "CAM_"+("D"+str(i) if i<8 else "PCLK")
        via = "DCMIPP_"+("D"+str(i) if i<8 else "PIXCLK")
        r = rows[ball]
        assert (r["physical_pin_name"],r["selected_alt_function"],r["schematic_net"])==(pad,via,net)
        node, = tree.findall(f"./nets/net[@name='{net}']/node[@ref='U1301']")
        assert (node.get("pin"),node.get("pinfunction"))==(ball,pad+"_"+ball)
        print(f"{net} {ball} {pad} AF{af} PSSI input candidate only")
    print("PASS nine native camera inputs match draft DCMIPP ball map. Raw PSSI unbound.")

def check(exe, count):
    w = {525:1716,625:1728}[count]
    # Digital line transitions. The pattern changes with both x and line.
    if count==525:
        changes={1:3,4:1,20:0,264:1,266:3,283:2}
        origin=[115,377]
    else:
        changes={1:1,23:0,311:1,313:3,336:2,624:3}
        origin=[140,453]
    def pixel(y,x):
        return 16+((y*91+x*19+(x^y)*13)%220)
    raw=bytearray()
    state=None
    for y in range(1,count+1):
        state=changes.get(y,state)
        raw.extend(b"\xff\x00\x00"+bytes([[0x9d,0xb6,0xda,0xf1][state]]))
        raw.extend(b"\x80\x10"*((w-1448)//2))
        raw.extend(b"\xff\x00\x00"+bytes([[0x80,0xab,0xc7,0xec][state]]))
        data=bytearray(b"\x80\x10"*720)
        if not state&1:
            data[1::2]=bytes(pixel(y,x) for x in range(720))
        raw.extend(data)
    assert len(raw)==w*count
    def stats(y0):
        crop=[[int(sum(pixel(y,x) for x in range(a,a+8))/8+0.5)
               for a in range(8,712,8)] for y in range(y0,y0+54)]
        def diff(rows):
            return sum(abs(a-b) for row in rows for a,b in zip(row,row[1:]))
        return sum(map(sum,crop)),diff(crop),diff(zip(*crop))
    expected=list(map(stats,origin))
    def test(buf,fault=False):
        run=subprocess.run([exe,str(count)],input=buf,capture_output=True)
        if fault:
            assert run.returncode==1 and not run.stdout,(run.returncode,run.stdout)
            return
        assert run.returncode==0,run.stderr
        assert [tuple(map(int,s.split())) for s in run.stdout.splitlines()]==expected
    for shift in (0,1,2,3,4,w-1444,w-1443,w-1):
        # Start in the middle of the first active field. Enough for one full
        # period after the initial lock and then part of the next period.
        start=70*w+shift
        test((raw*3)[start:start+2*len(raw)])
    for line in (origin[0],origin[1],count-1):
        data=bytearray(raw*2)
        i=(count+line-1)*w
        data[i+3]^=1
        test(data[70*w:],True)
    test(bytes(len(raw)),True)
    test((raw*2)[70*w:-1],True)
    print(count,"PASS eight varied-content crops with split buffers, five invalid streams",expected)

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    check(sys.argv[1],525)
    check(sys.argv[1],625)
    if len(sys.argv)==3:
        check_pins(sys.argv[2])
