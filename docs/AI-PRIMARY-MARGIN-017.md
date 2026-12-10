# Rev B0 017 — primary regulator feedback tolerance ECO (DRAFT, NOT FOR FABRICATION)

Single-agent Power/AI scope. Dependent feature branch off 011 (`bcd6364`), not a merge into main or integration. 016 consolidated draft and 010–015 branches recovered independently and retained; 017 must be reconciled with 016 only after independent review. No extra components, sensors or nets. This is an electrical-defect correction within feature freeze.

## Electrical change
Replace R1601 (511k 1%) and R1602 (91k 1%) with 51.1k / 9.1k 0.1% thin-film 0402 parts RT0402BRD0751K1L and RT0402BRD079K1L. Both are listed active by DigiKey with ±25 ppm/K TCR, 63 mW rating; 9.1k also verified against Yageo product sheet. No change to enable, independent pilot paths, layout footprint count or nominal voltage. Generator, schematic and BOM updated. This lowers the feedback-bias error by 10× and tightens ratio tolerance. TI permits the bottom resistor <=100k; original application example uses 91k. Lower impedance is a design choice, requiring control-loop and transient validation. No purchase made.

## Static screen
KCL: Vout=Vfb*(1+Rtop/Rbottom)+Ifb*Rtop. Use independent extremes for Vfb (0.495–0.505 V in PWM), bias ±100 nA (both signs as a conservative screen), each resistor's 0.1% initial tolerance plus 0.25% TCR for up to 100 K excursion from 25 C. No aging, self-heating or PCB leakage budget. New nominal 3.30769 V; range 3.25013–3.36582 V. Old initial-tolerance-only screen 3.16898–3.44967 V; old min differs slightly from 011 conservative arithmetic. Supervisor worst rising threshold 3.07*1.015*1.025=3.19395 V. New margin +56.18 mV vs old -24.97 mV. Not a guarantee across load/line transients, ripple, startup, load distribution, fault or aging; no physical tests. The nominal divider load rises from 5.49 to 54.95 uA, ~0.164 mW added while enabled. No new component bodies; actual mass unchanged is not measured. No lowering of monitor threshold. Keep forced PWM assumption; do not infer PFM accuracy. Primary and AON startup/shutdown timing, hold-up during arbitrary power removal, local monitoring validity and all other rails still unresolved. No 40 mm fit claim. Full native ERC/DRC and PCB routing are outstanding.

## Sources
- TI TPS63802 SLVSEU9D Rev D, pp 6 and 19, https://www.ti.com/lit/ds/symlink/tps63802.pdf
- TI TPS3808 SBVS050N Rev N Aug 2026, table 6.5/6.6, https://www.ti.com/lit/ds/symlink/tps3808.pdf; nominal threshold from 015 review.
- https://www.digikey.com/en/products/detail/yageo/RT0402BRD0751K1L/1069313
- https://www.digikey.com/en/products/detail/yageo/RT0402BRD079K1L/1069439
- https://yageogroup.com/component-documentation/download/specsheet/RT0402BRD079K1L

## Reproduce
`python3 integrated/revb0/primary011/generate_ai_main_supply.py`, `python3 integrated/revb0/primary011/primary_margin.py`, `python3 integrated/revb0/primary011/test_ai_main_supply.py`, `python3 validation/run_a8.py`. Static graph and footprint tests are not ERC. Do not order the four boards.
