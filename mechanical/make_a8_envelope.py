#!/usr/bin/env python3
"""Generate A8 native netless 40x40 KiCad frame board outline and illustrated inspection preview.
This is NOT an electrically routed design or fabrication release.
"""
from pathlib import Path
import uuid,json,math
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/aio/a8/mech/'+s))
O=(100,100);size=40;corners=[(100,102),(102,100),(138,100),(140,102),(140,138),(138,140),(102,140),(100,138)]
lines=['(kicad_pcb (version 20250114) (generator "pcbnew") (general (thickness 0.8)) (paper "A4")',
'(title_block (title "the1darkj WHOOP AIO 40mm mechanical only") (date "2026-12-05") (rev "A8 / FRAME") (comment 1 "NO ELECTRICAL NETS OR ROUTED COPPER; NOT FOR FABRICATION"))',
'(layers (0 "F.Cu" signal) (1 "In1.Cu" signal) (2 "In2.Cu" signal) (3 "In3.Cu" signal) (4 "In4.Cu" signal) (31 "B.Cu" signal) (32 "B.Adhes" user) (33 "F.Adhes" user) (34 "B.Paste" user) (35 "F.Paste" user) (36 "B.SilkS" user) (37 "F.SilkS" user) (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user) (47 "Dwgs.User" user) (48 "Cmts.User" user))',
'(setup (pad_to_mask_clearance 0))',
'(net 0 "")']
for i,a in enumerate(corners):
 b=corners[(i+1)%len(corners)];lines.append(f'(gr_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (uuid {U("edge"+str(i))}))')
for i,x in enumerate([107.25,132.75]):
 for j,y in enumerate([107.25,132.75]):
  k=i*2+j+1;uid=U('H'+str(k));lines.append(f'''(footprint "MountingHole:MountingHole_3mm" (layer "F.Cu") (at {x} {y}) (uuid {uid})
    (property "Reference" "H{k}" (at 0 -2.8) (layer "F.SilkS") (effects (font (size 0.7 0.7) (thickness 0.12))))
    (property "Value" "MOUNT_TARGET" (at 0 2.8) (layer "F.Fab") (effects (font (size 0.7 0.7) (thickness 0.12)) (hide yes)))
    (attr exclude_from_pos_files exclude_from_bom)
    (pad "" np_thru_hole circle (at 0 0) (size 3.0 3.0) (drill 3.0) (layers "*.Cu" "*.Mask")))''')
def text(t,x,y,z=0.9,layer='F.SilkS'):
 lines.append(f'(gr_text "{t}" (at {x} {y} 0) (layer "{layer}") (effects (font (size {z} {z}) (thickness {z*0.15:.3f}))) (uuid {U(t+str(x)+str(y)+layer)}))')
text('FRONT',120,104,1.4);text('the1darkj',120,116,2.0);text('WHOOP AIO / A8',120,120,0.85);text('BAT -   +',120,134.5,1.0)
text('SN P1-____',120,137,0.85);text('M4',103,111,0.9);text('M2',137,111,0.9);text('M3',103,129,0.9);text('M1',137,129,0.9)
text('DOWN FLOW + ToF',120,126,0.85,'B.SilkS')
# arrow pointing front (up) on top & bottom
for layer in ['F.SilkS','B.SilkS']:
 arrow=[(120,105.8),(122.6,109.4),(121.1,109.4),(121.1,112.8),(118.9,112.8),(118.9,109.4),(117.4,109.4)]
 pts=' '.join(f'(xy {x} {y})' for x,y in arrow)
 lines.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid {U(layer+"frontArrow")}))')
# Design reservation rectangles on drawing layer, *not* component footprints.
for name,rect in [('AI REGION',(108.5,112.5,118,123.5)),('FC REGION',(122,112.5,131.5,123.5)),('DOWN OPTICS',(114.2,124,125.8,131.8))]:
 x0,y0,x1,y1=rect
 lines.append(f'(gr_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.1) (type default)) (fill none) (layer "Dwgs.User") (uuid {U(name)}))')
 text(name,(x0+x1)/2,(y0+y1)/2,.65,'Dwgs.User')
lines.append(')')
out=D/'the1darkj-rev-a8-40mm-frame.kicad_pcb';out.write_text('\n'.join(lines)+'\n')
# Draw a precise illustrated top-down view (for review only)
W,H=1400,1050;im=Image.new('RGB',(W,H),'#0c1015');d=ImageDraw.Draw(im)
try:
 font='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
 big=ImageFont.truetype(font,45);mid=ImageFont.truetype(font,26);sm=ImageFont.truetype(font,21);xl=ImageFont.truetype(font,34)
except:big=mid=sm=xl=ImageFont.load_default()
d.text((70,40),'the1darkj / WHOOP AIO',font=big,fill='#eeeae6');d.text((72,104),'REV A8   •   EFFICIENCY / LOW-MASS TRIAL',font=mid,fill='#c8b676')
S=17;ox,oy=215,220
p=lambda x,y:(round(ox+(x-100)*S),round(oy+(y-100)*S))
poly=[p(x,y) for x,y in corners]
d.polygon(poly,fill='#171c20');d.line(poly+[poly[0]],fill='#c1a05d',width=5,joint='curve')
for x in [107.25,132.75]:
 for y in [107.25,132.75]:
  cx,cy=p(x,y);r=3.0/2*S;d.ellipse([cx-r,cy-r,cx+r,cy+r],fill='#0c1015',outline='#bcab67',width=4)
d.polygon([p(x,y) for x,y in arrow],fill='#fffaf2')
def center(x,y,s,font,color='#e9e6df'):
 t=p(x,y);bbox=d.textbbox((0,0),s,font=font);d.text((t[0]-(bbox[2]-bbox[0])/2,t[1]-(bbox[3]-bbox[1])/2),s,font=font,fill=color)
center(120,104,'FRONT',xl);center(120,116,'the1darkj',big,'#dfbf74');center(120,121.1,'AIO   |   REV A8',sm);center(120,135,'BAT -       +',mid);center(120,138,'P1-000_',sm)
for s,x,y in [('M4',103.6,111),('M2',136.4,111),('M3',103.6,129),('M1',136.4,129)]:center(x,y,s,sm)
for k,(x,y) in enumerate([(105,115),(131,115),(105,125),(131,125)]):
 cx,cy=p(x,y);d.rounded_rectangle([cx-18,cy-34,cx+18,cy+34],radius=6,fill='#98743e',outline='#ddc282',width=2)
# Outline zones intentionally not parts
for label,(x0,y0,x1,y1) in [('AI', (109,113,117,124)),('FC',(123,113,131,124)),('FLOW',(113.8,125,120.2,131)),('ToF',(121,125,126,131))]:
 a,b=p(x0,y0),p(x1,y1);d.rounded_rectangle([*a,*b],radius=9,outline='#666d78',width=2)
 center((x0+x1)/2,(y0+y1)/2,label,sm,'#a1acb7')
d.text((950,260),'MECHANICAL TARGET',font=mid,fill='#dfbf74')
for i,msg in enumerate(['40 × 40 mm outline','25.5 × 25.5 mm holes','4 × 3.0 mm NPTH','6-layer feasibility target','FRONT faces camera','Downward optical clearance','Black mask / white ink / gold pads']):
 d.text((950,315+i*63),msg,font=sm,fill='#efeee9')
d.line((950,794,1320,794),fill='#5e5547',width=2)
d.text((950,815),'NOT ROUTED',font=mid,fill='#dd927f');d.text((950,855),'No electrical footprints,',font=sm,fill='#e0dcd5');d.text((950,886),'copper or Gerbers.',font=sm,fill='#e0dcd5')
d.text((70,970),'A8 FRAME STUDY  •  PROVISIONAL MECHANICAL TARGET — NOT FOR PCB FABRICATION',font=sm,fill='#b8aca0')
prev=D/'the1darkj-rev-a8-40mm-frame-preview.png';im.save(prev)
(D/'a8-mechanical-manifest.json').write_text(json.dumps({'outline_mm':[40,40],'mount_grid_mm':[25.5,25.5],
 'hole_diameter_mm':3.0,'mount_centres_mm':[[7.25,7.25],[32.75,7.25],[7.25,32.75],[32.75,32.75]],
 'stackup':'6-layer 0.8mm unapproved target','brand':'the1darkj','front':'negative Y / camera side',
 'estimated_bare_board_material_mass_g':3.182,'board_mass_model_only':True,'status':'MECHANICAL ONLY - NOT FOR FAB'},indent=2)+'\n')
print(out,prev)
