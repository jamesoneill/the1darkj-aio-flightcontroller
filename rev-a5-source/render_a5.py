#!/usr/bin/env python3
from pathlib import Path
import cairosvg
R=Path(__file__).resolve().parent
out=R/'power-core-a5'
svg='''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1060" viewBox="0 0 1600 1060">
<defs>
  <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#10171d"/><stop offset="1" stop-color="#17232b"/></linearGradient>
  <linearGradient id="box" x1="0" x2="1"><stop stop-color="#23333c"/><stop offset="1" stop-color="#1a282f"/></linearGradient>
  <marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8Z" fill="#e7b85d"/></marker>
  <marker id="gray" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7Z" fill="#8c9ba3"/></marker>
</defs>
<style>
 tspan {dominant-baseline:middle} text{font-family:Arial,Helvetica,sans-serif} .title{fill:#f8f1df;font-size:44px;font-weight:800;letter-spacing:1px}.sub{fill:#aebbc2;font-size:20px}.label{fill:#f7eddf;font-size:22px;font-weight:700}.small{fill:#c4d2d8;font-size:17px}.micro{fill:#91a5af;font-size:15px}.chip{fill:url(#box);stroke:#57707a;stroke-width:1.5}.gold{stroke:#e7b85d;stroke-width:4;fill:none;marker-end:url(#ar)}.dashed{stroke:#8c9ba3;stroke-width:3;stroke-dasharray:9 8;fill:none;marker-end:url(#gray)}.chipgold{fill:#19272e;stroke:#c5964a;stroke-width:2}.open{stroke:#e58b6a;stroke-width:2;stroke-dasharray:6 6;fill:#241e1d}.pill{fill:#2b3a40;stroke:#56656e;stroke-width:1}.status{fill:#e7b85d;font-size:15px;font-weight:700}
</style>
<rect width="1600" height="1060" fill="url(#bg)"/>
<path d="M0 150H1600" stroke="#354651"/><path d="M0 980H1600" stroke="#354651"/>
<text class="title" x="90" y="80">the1darkj  /  WHOOP AIO</text>
<text class="sub" x="90" y="124">REV A5  •  POWER DISTRIBUTION  •  1S Li-ion  •  FOUR PROTOTYPES</text>
<path d="M1430 124V65M1417 85L1430 62L1443 85" stroke="#e7b85d" fill="none" stroke-linecap="round" stroke-width="6"/><text x="1430" y="146" fill="#e7b85d" font-size="15" text-anchor="middle" font-weight="700">FRONT</text>
<rect x="70" y="390" width="252" height="175" rx="16" class="chipgold"/>
<text x="99" y="439" class="label">1S Li-ion</text><text x="99" y="474" class="small">2.8–4.2 V design range</text>
<text x="99" y="505" class="small">220 µF battery reservoir</text><text x="99" y="536" class="micro">Protected cell / charger external</text>
<path d="M322 477H374V249H420" class="gold"/><path d="M374 477H420" class="gold"/><path d="M374 477V729H420" class="dashed"/><path d="M374 477V894H420" class="dashed"/>
<rect x="420" y="190" width="330" height="137" rx="16" class="chipgold"/>
<text x="446" y="226" class="label">TPS63802 · buck-boost</text><text x="446" y="260" class="small">0.47 µH  •  511k / 91k</text><text x="446" y="292" class="micro">3.308 V nominal · power always ON</text>
<path d="M750 249H816" class="gold"/>
<rect x="816" y="175" width="335" height="157" rx="16" class="chip"/>
<text x="842" y="208" class="label">+3V3_FC</text><text x="842" y="241" class="small">Betaflight / ELRS / GPS</text><text x="842" y="270" class="small">Downward flow + ToF</text><text x="842" y="302" class="micro">AI failure cannot power down flight MCU</text>
<path d="M1151 249H1202V321H1251" class="gold"/>
<rect x="1251" y="289" width="284" height="124" rx="16" class="chip"/>
<text x="1275" y="328" class="label">3V3_VIDEO</text><text x="1275" y="359" class="small">Filtered CVBS buffer rail</text><text x="1275" y="390" class="micro">Matches Rev A4 vision net</text>
<rect x="420" y="416" width="330" height="137" rx="16" class="chipgold"/>
<text x="446" y="451" class="label">TPS61023 · boost</text><text x="446" y="487" class="small">1 µH  •  680k / 91k</text><text x="446" y="519" class="micro">5.041 V nominal · video default ON</text>
<path d="M750 483H816" class="gold"/>
<rect x="816" y="428" width="335" height="124" rx="16" class="chip"/>
<text x="842" y="463" class="label">+5V_VIDEO</text><text x="842" y="498" class="small">Analogue camera + VTX</text><text x="842" y="530" class="micro">Ferrite filter / load tests pending</text>
<path d="M1151 483H1251" class="gold"/>
<rect x="1251" y="426" width="284" height="128" rx="16" class="chip"/>
<text x="1275" y="463" class="label">Pilot FPV remains</text><text x="1275" y="493" class="small">Camera → OSD → VTX</text><text x="1275" y="526" class="micro">Shared tap to AI decoder</text>
<rect x="420" y="661" width="330" height="126" rx="16" class="open"/>
<text x="446" y="697" class="label">AI power sequencer</text><text x="446" y="728" class="small">N6 rails / discharge / isolation</text><text x="446" y="758" fill="#eda891" font-size="16">NOT YET DESIGNED</text>
<path d="M750 723H816" class="dashed"/>
<rect x="816" y="663" width="335" height="120" rx="16" class="open"/>
<text x="842" y="699" class="label">STM32N6 + decoder</text><text x="842" y="728" class="small">AI + model memory</text><text x="842" y="757" fill="#eda891" font-size="16">DO NOT POWER FROM FC RAIL</text>
<rect x="420" y="833" width="330" height="122" rx="16" class="open"/>
<text x="446" y="866" class="label">4 × 1S ESC bridges</text><text x="446" y="895" class="small">Direct VBAT motor power</text><text x="446" y="927" fill="#eda891" font-size="16">FET/gate design outstanding</text>
<path d="M750 892H816" class="dashed"/>
<rect x="816" y="833" width="335" height="122" rx="16" class="chip"/>
<text x="842" y="868" class="label">Motors M1–M4</text><text x="842" y="897" class="small">5 A/channel: validation target</text><text x="842" y="929" class="micro">Motor mapping follows FRONT arrow</text>
<rect x="1240" y="665" width="292" height="265" rx="16" fill="#1a272e" stroke="#465760" stroke-width="1.5"/>
<text x="1261" y="703" class="label">Bench gates</text>
<text x="1261" y="750" class="small">01  Input droop &amp; hotplug</text><text x="1261" y="786" class="small">02  Regulator ripple</text><text x="1261" y="822" class="small">03  Video + GPS noise</text><text x="1261" y="858" class="small">04  ESC peak current</text><text x="1261" y="894" class="small">05  Thermal / RF / AI</text>
<text x="90" y="1012" fill="#e7b85d" font-size="18" font-weight="700">A5 = CONNECTED POWER SUBSECTION, NOT A ROUTED OR FABRICABLE AIO</text>
<text x="1500" y="1011" fill="#a8b9c0" font-size="16" text-anchor="end">the1darkj  •  2026-12-05</text>
</svg>'''
(out/'rev-a5-power-architecture.svg').write_text(svg)
cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/'rev-a5-power-architecture.png'),output_width=1600,output_height=1060)
print('SVG PNG created')
