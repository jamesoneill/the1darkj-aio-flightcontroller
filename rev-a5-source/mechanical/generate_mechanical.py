#!/usr/bin/python3
"""Build a native, deliberately netless KiCad mechanical/orientation study.

Not an electrical layout, not a fabrication release. Coordinates in mm from
the front-left corner, looking down onto the top of the installed board.
"""
from pathlib import Path
import json
import math
import pcbnew as p

ROOT = Path(__file__).resolve().parent
LIB = ROOT / "WhoopAIO.pretty"
BASE = "whoop-aio-rev-a4-mechanical"
LIB.mkdir(exist_ok=True)
O = (100, 100)

def pt(x, y):
    return p.VECTOR2I(p.FromMM(x+O[0]), p.FromMM(y+O[1]))

arrow = '''(footprint "Front_Arrow_Silk_4x5"
 (version 20260206) (generator "pcbnew")
 (layer "F.Cu")
 (descr "Orientation artwork only: arrow points local -Y; no copper")
 (attr board_only exclude_from_pos_files exclude_from_bom)
 (property "Reference" "G" (at 0 3.2) (layer "F.Fab")
  (effects (font (size 0.7 0.7) (thickness 0.12)) (hide yes)))
 (property "Value" "FRONT" (at 0 4.2) (layer "F.Fab")
  (effects (font (size 0.7 0.7) (thickness 0.12)) (hide yes)))
 (fp_poly (pts (xy 0 -2.5) (xy 2 -0.5) (xy 0.65 -0.5)
  (xy 0.65 2.5) (xy -0.65 2.5) (xy -0.65 -0.5) (xy -2 -0.5))
  (stroke (width 0) (type solid)) (fill solid) (layer "F.SilkS"))
)
'''
(LIB / 'Front_Arrow_Silk_4x5.kicad_mod').write_text(arrow)

def padfile(name, pads):
    lines = [f'(footprint "{name}" (version 20260206) (generator "pcbnew")',
             '(layer "F.Cu") (attr smd exclude_from_pos_files exclude_from_bom)',
             '(descr "Provisional mechanical pad proposal; no nets; not production released")',
             '(property "Reference" "J" (at 0 0) (layer "F.Fab") (effects (font (size 0.65 0.65) (thickness 0.1)) (hide yes)))',
             f'(property "Value" "{name}" (at 0 0) (layer "F.Fab") (effects (font (size 0.65 0.65) (thickness 0.1)) (hide yes)))']
    for n,x,y,w,h in pads:
        lines.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.2))')
    lines.append(')')
    (LIB / f'{name}.kicad_mod').write_text('\n'.join(lines)+'\n')

padfile('Motor_3_Phase_Pads_DRAFT', [(1,0,-1.8,1.7,1.2),(2,0,0,1.7,1.2),(3,0,1.8,1.7,1.2)])
padfile('Camera_3_Pads_DRAFT', [(1,-1.5,0,1.0,1.5),(2,0,0,1.0,1.5),(3,1.5,0,1.0,1.5)])
padfile('Front_ToF_6_Pads_DRAFT', [(n+1,n-2.5,0,.70,1.00) for n in range(6)])
padfile('Battery_2_Pads_DRAFT', [(1,-2,0,2.5,2.6),(2,2,0,2.5,2.6)])
padfile('Debug_6_Pads_DRAFT', [(n+1,(n-2.5)*1.0,0,.65,.8) for n in range(6)])

b = p.BOARD()
# Stackup is an engineering target only. No routed copper is present.
b.SetCopperLayerCount(6)
d=b.GetDesignSettings()
d.SetBoardThickness(p.FromMM(1.0))
d.m_MinClearance=p.FromMM(.15)
d.m_TrackMinWidth=p.FromMM(.15)
d.m_CopperEdgeClearance=p.FromMM(.25)
d.m_MinSilkTextHeight=p.FromMM(.6)
d.m_MinSilkTextThickness=p.FromMM(.12)
d.m_SilkClearance=p.FromMM(.12)

title=b.GetTitleBlock()
title.SetTitle('the1darkj WHOOP AIO - MECHANICAL / ORIENTATION STUDY ONLY')
title.SetRevision('A4 / P1')
title.SetDate('2026-12-05')
title.SetComment(0,'NOT FOR FABRICATION - no electrical nets, routing or component-fit proof')
title.SetComment(1,'33 x 33 mm and 25.5 mm hole grid are packaging targets')
title.SetComment(2,'Arrow points toward camera / optional front ToF; underside sensors face down')
b.SetTitleBlock(title)

def line(a,z,layer=p.Edge_Cuts,width=.05):
    sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_SEGMENT)
    sh.SetStart(pt(*a));sh.SetEnd(pt(*z));sh.SetLayer(layer)
    sh.SetWidth(p.FromMM(width));b.Add(sh);return sh

def arc(a,m,z,layer=p.Edge_Cuts,width=.05):
    sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_ARC)
    sh.SetArcGeometry(pt(*a),pt(*m),pt(*z));sh.SetLayer(layer)
    sh.SetWidth(p.FromMM(width));b.Add(sh);return sh

def circle(x,y,r,layer=p.Dwgs_User,width=.1):
    sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_CIRCLE)
    sh.SetCenter(pt(x,y));sh.SetEnd(pt(x+r,y));sh.SetLayer(layer)
    sh.SetWidth(p.FromMM(width));b.Add(sh);return sh

def rect(x0,y0,x1,y1,layer=p.Dwgs_User,width=.12):
    sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_RECT)
    sh.SetStart(pt(x0,y0));sh.SetEnd(pt(x1,y1));sh.SetLayer(layer)
    sh.SetWidth(p.FromMM(width));b.Add(sh);return sh

def text(s,x,y,h=.8,layer=p.F_SilkS,angle=0):
    t=p.PCB_TEXT(b);t.SetText(s);t.SetPosition(pt(x,y));t.SetLayer(layer)
    t.SetTextSize(p.VECTOR2I(p.FromMM(h),p.FromMM(h)))
    t.SetTextThickness(p.FromMM(max(.12,h*.16)))
    if layer == p.B_SilkS: t.SetMirrored(True)
    t.SetTextAngle(p.EDA_ANGLE(angle,p.DEGREES_T));b.Add(t);return t

def fp(lib,name,ref,value,x,y,bottom=False):
    f=p.FootprintLoad(lib,name)
    if f is None: raise RuntimeError(name)
    f.SetReference(ref);f.SetValue(value);f.SetPosition(pt(x,y))
    if lib == str(LIB): f.SetFPID(p.LIB_ID('WhoopAIO',name))
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    b.Add(f)
    if bottom: f.Flip(pt(x,y),False)
    return f

# Rounded square outline: 33 mm outer size, R2 corners.
r=2; k=2-math.sqrt(2)
line((2,0),(31,0));arc((31,0),(33-k,k),(33,2))
line((33,2),(33,31));arc((33,31),(33-k,33-k),(31,33))
line((31,33),(2,33));arc((2,33),(k,33-k),(0,31))
line((0,31),(0,2));arc((0,2),(k,k),(2,0))

mounts=[(3.75,3.75),(29.25,3.75),(3.75,29.25),(29.25,29.25)]
for n,(x,y) in enumerate(mounts,1):
    f=fp('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_3mm',f'H{n}','MOUNT_TARGET',x,y)
    # Hole is an actual NPTH, while a 5.5 mm hardware clearance is provisional.
    for g in list(f.GraphicalItems()):
        if g.GetLayer() in [p.F_CrtYd,p.F_Fab]: f.Remove(g)
    circle(x,y,2.75,p.Dwgs_User,.1)

# Consistent top/bottom physical orientation. Flip about vertical axis only.
fp(str(LIB),'Front_Arrow_Silk_4x5','G1','FRONT',16.5,3.85)
fp(str(LIB),'Front_Arrow_Silk_4x5','G2','FRONT',16.5,3.85,bottom=True)
text('FRONT',16.5,7.45,1.0)
text('FRONT',16.5,7.45,1.0,p.B_SilkS)
text('WHOOP AIO',16.5,9.7,1.05)
text('REV A4 / P1',16.5,11.3,.7)
text('the1darkj',16.5,14.2,1.4)
text('BOTTOM',16.5,9.7,.85,p.B_SilkS)

# QUADX labels follow Betaflight mixerQuadX order, viewed from above.
# The eventual electrical layout/firmware must make these correspondences real.
for ref,lab,x,y,labelx in [('J_M4','M4',1.75,10.8,4.3),('J_M2','M2',31.25,10.8,28.7),
                         ('J_M3','M3',1.75,22.2,4.3),('J_M1','M1',31.25,22.2,28.7)]:
    fp(str(LIB),'Motor_3_Phase_Pads_DRAFT',ref,lab+'_DRAFT',x,y)
    text(lab,labelx,y,.8)

fp(str(LIB),'Camera_3_Pads_DRAFT','J_CAM','CAMERA_DRAFT',9.5,1.65)
for label,x in [('5V',8),('G',9.5),('V',11)]:text(label,x,3.2,.6)
text('CAM',9.5,4.6,.75)

fp(str(LIB),'Front_ToF_6_Pads_DRAFT','J_TOF','FRONT_TOF_DNP_DRAFT',23.5,1.65)
for n in range(6):text(str(n+1),21+n,3.1,.6)
text('F-TOF DNP',23.5,4.6,.65)

fp(str(LIB),'Battery_2_Pads_DRAFT','J_BAT','BATTERY_DRAFT',16.5,30.55)
text('BAT-',14.5,28.5,.75);text('BAT+',18.5,28.5,.75)
text('1S',16.5,32.3,.65)

# Debug access proposal on underside. Its footprint is not a pin assignment.
fp(str(LIB),'Debug_6_Pads_DRAFT','J_DBG','DEBUG_DRAFT',16.5,25.7,bottom=True)
text('DEBUG',16.5,27.1,.65,p.B_SilkS)

# Small serial field; only ink, no decorative copper or LEDs.
text('S/N',12.8,25.3,.7)
rect(14.6,24.7,20.9,25.9,p.F_SilkS,.12)
text('P1 - MECH',16.5,29.0,.65,p.B_SilkS)

# Mechanical reservations are on non-manufacturing layers, not on copper.
# No sensor pad, lens model or PCB hole is invented here.
rect(5.7,11.7,17.7,23.7,p.User_1,.16)
text('FLOW LENS',11.7,16.5,.85,p.User_1)
text('12 x 12 TARGET',11.7,18,.65,p.User_1)
rect(18.5,13.7,26.5,19.7,p.User_1,.16)
text('DOWN ToF',22.5,16,.7,p.User_1)
text('8 x 6 TARGET',22.5,17.5,.6,p.User_1)

# Known package bodies are separated from deliberately generous aperture targets.
rect(8.7,14.7,14.7,20.7,p.User_2,.1)
text('PMW3901 BODY',11.7,21.7,.55,p.User_2)
rect(20.05,15.45,24.95,17.95,p.User_2,.1)
text('VL53L1X BODY',22.5,20.8,.55,p.User_2)

# Tentative reservoir envelope for review only; no electrical placement implied.
circle(23.4,24.6,3.15,p.User_3,.1)
text('C_BAT',23.4,24.3,.7,p.User_3)
text('D6.3 TARGET',23.4,25.4,.5,p.User_3)

def dim(a,z,height):
    q=p.PCB_DIM_ALIGNED(b);q.SetLayer(p.Dwgs_User)
    q.SetStart(pt(*a));q.SetEnd(pt(*z));q.SetHeight(p.FromMM(height))
    q.SetUnitsMode(p.DIM_UNITS_MODE_MM);q.SetPrecision(2)
    q.SetUnitsFormat(p.DIM_UNITS_FORMAT_NO_SUFFIX)
    q.SetTextSize(p.VECTOR2I(p.FromMM(1),p.FromMM(1)))
    q.SetTextThickness(p.FromMM(.15));q.SetLineThickness(p.FromMM(.12))
    q.SetArrowLength(p.FromMM(1));q.SetExtensionOffset(p.FromMM(.5))
    q.SetExtensionHeight(p.FromMM(1));b.Add(q);q.Update()

dim((0,0),(33,0),-7)
dim((3.75,3.75),(29.25,3.75),-7)
dim((0,0),(0,33),7)
dim((3.75,3.75),(3.75,29.25),7)
text('ALL DIMENSIONS mm - TARGET ONLY',16.5,-10,1,p.Dwgs_User)
text('4 x D3.00 NPTH / R2 CORNERS',16.5,36,.9,p.Dwgs_User)
text('33 x 33 OUTLINE / 25.5 x 25.5 MOUNT GRID',16.5,38,.75,p.Dwgs_User)
text('NOT FOR FABRICATION - NETLESS MECHANICAL TEMPLATE',16.5,41,.8,p.Dwgs_User)

out=ROOT/(BASE+'.kicad_pcb')
p.SaveBoard(str(out),b)
# A coherent 1.0 mm six-layer placeholder is recorded, but the fabricator must
# replace it with a validated impedance / copper-weight / thermal stackup.
stack='''\n\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.12) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.15) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.23) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In3.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 4" (type "core") (thickness 0.15) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "In4.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 5" (type "prepreg") (thickness 0.12) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG") (dielectric_constraints no)
\t\t)'''
data=out.read_text().replace('\n\t(setup','\n\t(setup'+stack,1)
out.write_text(data)
# Prove that KiCad itself parses the result, rather than relying on text shape.
check=p.LoadBoard(str(out))
if not check: raise RuntimeError('KiCad parse failed')
(ROOT/'fp-lib-table').write_text('(fp_lib_table\n (lib (name "WhoopAIO")(type "KiCad")(uri "${KIPRJMOD}/WhoopAIO.pretty")(options "")(descr "Draft mechanical artwork and solder-pad proposals"))\n)\n')
metadata={
 'brand':'the1darkj',
 'branding_artwork_date':'2026-12-05',
 'brand_silkscreen':{'layer':'F.SilkS','centre_mm':[16.5,14.2],'text_height_mm':1.4},
 'status':'MECHANICAL_ORIENTATION_STUDY_NOT_FOR_FABRICATION',
 'board_size_mm':[33,33], 'corner_radius_mm':2,
 'mount_grid_mm':[25.5,25.5], 'mount_hole_diameter_mm':3,
 'mount_hole_centres_mm':mounts,
 'origin':'top-left of board in top view', 'front_vector':[0,-1],
 'stackup_target_mm':1.0, 'stackup_target_copper_layers':6,
 'bottom_flow_allowance_mm':[5.7,11.7,17.7,23.7],
 'bottom_tof_allowance_mm':[18.5,13.7,26.5,19.7],
 'pmw3901_with_L214_package_envelope_mm':[6,6,3.08],
 'vl53l1x_package_envelope_mm':[4.9,2.5,1.56],
 'package_envelopes_are_not_frame_apertures':True,
 'front_tof_pad_bank':{'centre_mm':[23.5,1.65],'pad_size_mm':[.70,1.00],'pitch_mm':1.00,
  'pins':{'1':'+2V8_TOF','2':'GND','3':'I2C2_SCL','4':'I2C2_SDA','5':'GPIO1_RESERVED_MAIN_NC','6':'TOF_FRONT_XSHUT'}},
 'motor_positions_default_QUADX':{'M1':'rear-right','M2':'front-right','M3':'rear-left','M4':'front-left'},
 'pad_positions_provisional':True,'complete_electrical_fit_proven':False,
 'track_segments':len(list(check.GetTracks())),
 'net_count':len(list(check.GetNetsByNetcode().values())),
 'footprints':len(list(check.GetFootprints())),
 'manufacturing_outputs_released':False
}
(ROOT/'geometry.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata,indent=2))
