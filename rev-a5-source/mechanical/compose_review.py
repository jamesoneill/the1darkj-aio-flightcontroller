#!/usr/bin/env python3
"""Compose exact native KiCad output into a review sheet; no invented PCB art."""
from pathlib import Path
import base64
import re

ROOT=Path(__file__).resolve().parent
raw=(ROOT/'plots/dimensioned-native.svg').read_text()
# KiCad's board-area canvas clips the dimension lines outside Edge.Cuts. Keep
# all native geometry untouched and expand only its presentation viewport.
expanded=re.sub(r'width="[^"]+" height="[^"]+" viewBox="[^"]+"',
                'width="52mm" height="57mm" viewBox="-10 -12 52 57"',raw,count=1)
end=expanded.index('>', expanded.index('<svg'))+1
expanded=expanded[:end]+'\n<rect x="-10" y="-12" width="52" height="57" fill="white"/>\n'+expanded[end:]
(ROOT/'dimensioned-mechanical.svg').write_text(expanded)

def uri(path,mime):
    return f'data:{mime};base64,'+base64.b64encode(path.read_bytes()).decode()

top=uri(ROOT/'renders/top-native.png','image/png')
dim=uri(ROOT/'dimensioned-mechanical.svg','image/svg+xml')
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1350" viewBox="0 0 1800 1350">
<rect width="1800" height="1350" fill="#f4f3ee"/>
<rect width="1800" height="172" fill="#141618"/>
<rect x="0" y="166" width="1800" height="6" fill="#d4ac56"/>
<g font-family="DejaVu Sans, sans-serif">
<text x="58" y="77" fill="white" font-size="48" font-weight="700">the1darkj · WHOOP AIO</text>
<text x="60" y="124" fill="#d7b970" font-size="23">REV A4 / P1  ·  FRONT DIRECTION &amp; FRAME INTERFACE</text>
<text x="1740" y="67" text-anchor="end" fill="white" font-size="23">MECHANICAL REVIEW</text>
<text x="1740" y="107" text-anchor="end" fill="#cbd0d4" font-size="19">5 December 2026</text>
<text x="1740" y="139" text-anchor="end" fill="#cbd0d4" font-size="16">Actual KiCad plots and rendering</text>
<text x="62" y="226" fill="#141618" font-size="26" font-weight="700">TOP / CAMERA EDGE</text>
<text x="942" y="226" fill="#141618" font-size="26" font-weight="700">DIMENSIONS / UNDERSIDE RESERVATIONS</text>
<rect x="54" y="250" width="824" height="725" rx="14" fill="white"/>
<image x="62" y="258" width="808" height="707" href="{top}"/>
<rect x="920" y="247" width="820" height="907" rx="14" fill="white"/>
<image x="930" y="254" width="800" height="877" href="{dim}"/>
<text x="65" y="1027" fill="#141618" font-size="27" font-weight="700">One physical front, marked on both sides.</text>
<text x="65" y="1064" fill="#3b454a" font-size="21">Camera and optional front ToF connect at the arrow edge.</text>
<text x="65" y="1098" fill="#3b454a" font-size="21">Downward flow and range sensors look out below the PCB.</text>
<text x="65" y="1132" fill="#3b454a" font-size="21">Black mask · white silk · gold pads · no decorative LEDs.</text>
<rect x="0" y="1192" width="1800" height="158" fill="#141618"/>
<rect x="58" y="1225" width="8" height="76" fill="#d4ac56"/>
<text x="90" y="1251" fill="#e4c780" font-size="25" font-weight="700">NOT FOR FABRICATION</text>
<text x="90" y="1289" fill="white" font-size="21">33 × 33 mm outline and 25.5 mm mounting grid are targets. Full electronic fit is unproved.</text>
<text x="90" y="1321" fill="#cbd0d4" font-size="19">Bare, netless mechanical template. Pad positions, layer stack and optical clearances remain subject to electrical and frame design.</text>
</g></svg>'''
(ROOT/'mechanical-review.svg').write_text(svg)
print('Wrote dimensioned-mechanical.svg and mechanical-review.svg')
