#!/usr/bin/env python3
"""2D CAD-derived footprint/pad view. Not a populated 3D model or fabrication output."""
from pathlib import Path
import sys,math,json
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'integrated'));from sexpr_audit import parse,children,one
board=parse((R/'hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text());F=children(board,'footprint')
scale=20; out=Image.new('RGB',(1800,1040),'#10151b'); draw=ImageDraw.Draw(out)
fontdir=Path('/usr/share/fonts/truetype/dejavu');font=lambda size,bold=False:ImageFont.truetype(str(fontdir/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),size)
large=font(37,True); body=font(20); small=font(13); tiny=font(10,True)
stats=json.loads((R/'validation/b0-placement-study.json').read_text())
draw.text((40,25),'the1darkj  /  Rev B0',font=large,fill='#f5f6f6');draw.text((40,77),f"CAD-derived PARTIAL placement study — {stats['placed_electrical_footprints']} electrical footprints, {stats['named_nets']} named nets, zero routed tracks",font=body,fill='#ffc26f')
for side,left in [('F',55),('B',945)]:
 top=170
 def xy(x,y):return (left+(x-100 if side=='F' else 140-x)*scale,top+(y-100)*scale)
 def poly(pts,fill,outline=None,width=1):draw.polygon([xy(x,y) for x,y in pts],fill=fill,outline=outline,width=width)
 def rot(x,y,a):t=math.radians(a);return x*math.cos(t)-y*math.sin(t),x*math.sin(t)+y*math.cos(t)
 poly([(100,102),(102,100),(138,100),(140,102),(140,138),(138,140),(102,140),(100,138)],'#20262b','#b6a66d',2)
 draw.text((left,125),('TOP · COMPONENT SIDE' if side=='F' else 'BOTTOM · SENSOR SIDE (VIEWED FROM BELOW)'),font=font(22,True),fill='#ffffff')
 for f in F:
  ref=next(p[2] for p in children(f,'property') if p[1]=='Reference'); a=one(f,'at');x,y=map(float,a[1:3]);fl=one(f,'layer')[1]
  if ref.startswith('H') and ref[1:].isdigit():
   cx,cy=xy(x,y);draw.ellipse((cx-60,cy-60,cx+60,cy+60),outline='#556069',width=1);draw.ellipse((cx-30,cy-30,cx+30,cy+30),fill='#10151b',outline='#8b959a',width=2);continue
  if fl!=side+'.Cu':continue
  # actual courtyard and body rectangles, not a guessed component image
  for kind in ('fp_rect','fp_line'):
   for e in children(f,kind):
    l=one(e,'layer')[1];p=one(e,'start');q=one(e,'end');a,b=x+float(p[1]),y+float(p[2]);c,d=x+float(q[1]),y+float(q[2]);
    if l.endswith('.Fab') and kind=='fp_rect':poly([(a,b),(a,d),(c,d),(c,b)],'#3d4449','#77828a',1)
    if l.endswith('.CrtYd'):
     if kind=='fp_rect':draw.line([xy(a,b),xy(a,d),xy(c,d),xy(c,b),xy(a,b)],fill='#667681',width=1)
     else:draw.line([xy(a,b),xy(c,d)],fill='#667681',width=1)
  for p in children(f,'pad'):
   a=one(p,'at');size=one(p,'size');px,py=map(float,a[1:3]);w,h=map(float,size[1:3]);angle=float(a[3]) if len(a)>3 else 0
   if p[3]=='circle':cx,cy=xy(x+px,y+py);draw.ellipse((cx-w*scale/2,cy-h*scale/2,cx+w*scale/2,cy+h*scale/2),fill='#dfb85c')
   else:
    pts=[]
    for rx,ry in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]:tx,ty=rot(rx,ry,-angle);pts.append((x+px+tx,y+py+ty))
    poly(pts,'#dfb85c')
  # label on top of CAD footprint (preview annotation, not silkscreen)
  cx,cy=xy(x,y);label=ref;ft=small if ref.startswith(('U','J','Y')) else tiny; box=draw.textbbox((0,0),label,font=ft);w=box[2]-box[0];h=box[3]-box[1];draw.rectangle((cx-w/2-1,cy-h/2-2,cx+w/2+1,cy+h/2+3),fill='#20262b');draw.text((cx-w/2,cy-h/2-2),label,font=ft,fill='#edf2f4')
 draw.text((left,top+810),'40 × 40 mm target  ·  four 3 mm mounting holes',font=body,fill='#c4cdd4')
draw.text((40,1000),'Gold = existing footprint pads  |  grey = library body/courtyard  |  unshown parts still unplaced  |  NOT FOR FABRICATION',font=body,fill='#ffc26f')
out.save(R/'renders/Rev-B0-actual-CAD-partial-placement.png')
