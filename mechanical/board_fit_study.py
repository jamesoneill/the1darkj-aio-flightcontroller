#!/usr/bin/env python3
"""Draw early floorplanning zones, not actual manufacturable footprints/routing."""
from pathlib import Path
import csv,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch
ROOT=Path(__file__).resolve().parent
DARK='#111317';GOLD='#f6c655';PALE='#f0f0e9';MUTED='#abb0b4';ZONE='#2e3137';CYAN='#66c8d9';RED='#e9938a'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
fig=plt.figure(figsize=(16,10),facecolor=DARK,dpi=180)
fig.text(0.055,0.944,'the1darkj  /  WHOOP AIO',color=PALE,weight='bold',fontsize=29)
fig.text(0.057,0.903,'REV A6  •  1S Li-ion  •  DESIGN ENVELOPE STUDY',color=GOLD,fontsize=14,weight='bold')
fig.text(0.945,0.945,'5 DEC 2026',color=MUTED,fontsize=12,ha='right')
fig.add_artist(plt.Line2D([.055,.947],[.885,.885],transform=fig.transFigure,color=GOLD,lw=1.5))

def board(ax,title):
 ax.set_aspect('equal');ax.set_xlim(-2.6,42.6);ax.set_ylim(-2.5,43);ax.axis('off')
 ax.add_patch(Rectangle((0,0),40,40,facecolor='#181c20',edgecolor=PALE,lw=2))
 for x in (7.25,32.75):
  for y in (7.25,32.75):
   ax.add_patch(Circle((x,y),3.4,edgecolor='#4e545b',facecolor='none',lw=1,ls='--'))
   ax.add_patch(Circle((x,y),1.5,edgecolor=PALE,facecolor=DARK,lw=1.4))
 ax.text(20,42,title,color=PALE,weight='bold',ha='center',fontsize=12)
 ax.text(20,-1.7,'40 mm trial outline  /  25.5 mm hole pitch',color=MUTED,ha='center',fontsize=8)

def r(ax,x,y,w,h,label,color=GOLD,fs=8):
 ax.add_patch(Rectangle((x,y),w,h,facecolor=ZONE,edgecolor=color,lw=1.1,alpha=.97))
 ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=fs,weight='bold',color=PALE)
ax1=fig.add_axes([.035,.27,.40,.57],facecolor=DARK);board(ax1,'TOP • FRONT / CAMERA EDGE ↑')
# Zone locations denote broad budgets, not literal pads/occupied footprints
r(ax1,12.5,31,15,6,'CAM / VTX  •  ↑ FRONT',GOLD,9)
r(ax1,1.3,16.5,7,12,'M4 / M3\nESC POWER',RED,8)
r(ax1,31.7,16.5,7,12,'M2 / M1\nESC POWER',RED,8)
r(ax1,9.3,23,11,6,'ELRS 2.4G\nRF AREA',CYAN)
r(ax1,20.7,23,10,6,'M10 GNSS\nRF AREA',CYAN)
r(ax1,9.8,13.2,11,9,'STM32N6 +\nFLASH / AI',GOLD,8)
r(ax1,21.6,13.2,10.6,9,'AT32F435\nGYRO / BF',GOLD)
r(ax1,9.8,3.3,10,8,'CVBS TAP\nVIDEO / OSD',CYAN)
r(ax1,21.2,3.3,11,8,'BUCK/BOOST\nAI RAILS',GOLD)
ax1.annotate('',xy=(20,37.5),xytext=(20,35.1),arrowprops=dict(arrowstyle='-|>',color=PALE,lw=2))
ax1.text(20,30.5,'the1darkj',ha='center',color=GOLD,fontsize=11,weight='bold')
ax2=fig.add_axes([.44,.27,.40,.57],facecolor=DARK);board(ax2,'BOTTOM • DOWNWARD OPTICS ↓')
r(ax2,12.3,13.2,14.0,13.6,'PMW3901\nFLOW + LENS',CYAN,10)
r(ax2,28.3,15.3,7.6,8.2,'VL53L1X\nDOWN',CYAN,8)
r(ax2,11.0,30,18,6,'ESC / RAIL CLEARANCE\nNO AI BELOW OPTICS',RED,8)
r(ax2,11.0,4,18,6,'BATTERY LEADS\nBAT+   BAT−',GOLD,9)
ax2.text(20,27.6,'CLEAR OPTICAL PATH\nFRAME + BATTERY MUST NOT BLOCK',color=MUTED,fontsize=7.3,ha='center',va='bottom')
ax2.annotate('',xy=(20,37.5),xytext=(20,34.5),arrowprops=dict(arrowstyle='-|>',color=PALE,lw=2))
ax2.text(20,39,'↑ FRONT',color=PALE,ha='center',fontsize=8)
fig.text(.07,.212,'NOT A ROUTED BOARD',color=GOLD,weight='bold',fontsize=16)
fig.text(.07,.183,'The 40 × 40 mm outline is a feasibility trial, not a final mechanical specification.',color=PALE,fontsize=11)
fig.text(.07,.158,'Blocks are reserved functional zones, not component/trace placement. Optical and RF keepouts unvalidated.',color=MUTED,fontsize=10)
fig.text(.07,.122,'MUST PROVE:  N6 BGA breakout • 24 FET thermal paths • battery + motor copper • RF isolation • optical lens clearance.',color=PALE,fontsize=10)
fig.add_artist(plt.Line2D([.055,.947],[.095,.095],transform=fig.transFigure,color='#46474c',lw=1))
fig.text(.055,.06,'BLACK MASK  /  WHITE SILK  /  GOLD PADS  /  NO DECORATIVE LEDs',fontsize=11,weight='bold',color=GOLD)
fig.savefig(ROOT/'rev-a6-board-envelope.png',facecolor=DARK,bbox_inches='tight',pad_inches=.1)
plt.close(fig)
with (ROOT/'board-envelope-study.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Parameter','33mm legacy','40mm feasibility trial','Status']);w.writerows([
 ['Overall X,Y','33,33','40,40','Not fixed until full placement'],
 ['Mounting hole pitch','25.5','25.5','Retained trial; check M2 stand-off/prop guard'],
 ['Hole diameter','3.0','3.0','Legacy mechanical placeholder; M2 hole dimensions review'],
 ['Corner hole centre to board edge','3.75','7.25','40mm improves perimeter region but not proof of fit'],
 ['Front orientation','Camera + FRONT arrow','Camera + FRONT arrow','Fixed'],
 ['Downward PMW3901 optics','Reserved','Reserved underside','Test lens/battery clearance'],
 ['Downward VL53L1X','Reserved','Reserved underside','Test optical path and surface reflections'],
 ['Onboard STM32N657','8x8 VFBGA142','Reserved area','Needs HDI/breakout and full power sequencing'],
 ['GNSS RF antenna','coax external','coax external','External sky-facing antenna remains'],
 ['ELRS antenna','external antenna','external antenna','Qualified 50ohm RF tuning required'],
 ['Four ESCs','24 discrete MOSFETs','24 discrete MOSFETs','Thermal + routing not proved']])
(ROOT/'geometry-status.json').write_text(json.dumps({'board_mm_legacy':33,'board_mm_trial':40,'hole_pitch_mm':25.5,'hole_diameter_mm_placeholder':3.0,'note':'Illustrative zones; NOT PCB routing or manufacturer constraints; original Rev A4 PCB remains 33mm unmodified; 40mm is only an option'},indent=2)+'\n')
print(ROOT/'rev-a6-board-envelope.png')
