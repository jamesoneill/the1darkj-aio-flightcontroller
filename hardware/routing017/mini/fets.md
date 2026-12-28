# ESC package trial · #17 and #18

**The trial replaces 24 package outlines with 12 while retaining 24 independently gated switches.** For each motor phase, one [Vishay SiA537EDJ-T1-GE3](https://www.vishay.com/en/product/62934/) contains a P-channel high side and N-channel low side. The B0 schematic, BOM and board retain their original devices. This geometry study confers no motor rating or release approval.

## Electrical crosswalk

The [data sheet, page 1](https://www.vishay.com/docs/62934/sia537edj.pdf#page=1) shows the **bottom** of the package. Viewed from above on the PCB, pin 1 is lower left. The bottom row runs 1, 2, 3 and the top row 6, 5, 4 from left to right. Each exposed drain land repeats its terminal number.

| Original device | Gate 1 | Source 2 | Drain 3 |
|---|---|---|---|
| AO3401A, high side | 5 · G2 | 4 · S2 · VBAT | 3 · D2 · right paddle |
| IRLML6244, low side | 2 · G1 | 1 · S1 · GND | 6 · D1 · left paddle |

The [crosswalk](fets.csv) retains each high-side reference as the trial package identifier. The adjacent low-side row aliases that package. Keep each gate separate. Connect **all four drain lands** to that phase in copper. The two dies have separate drains. All 72 original terminal assignments agree with the native XML and ESC net intent. The isolated study implements the dual symbol and verifies the exported netlist. Production reference and BOM migration remain on hold.

## Geometry and fit

[Vishay AN826, drawing 70487](https://www.vishay.com/docs/70487/70487.pdf) gives 0.300 × 0.325 mm terminal lands on 0.650 mm pitch at y = ±0.9125 mm. Drain lands measure 0.613 × 0.950 mm at x = ±0.4665 mm. The 0.160 mm dimension spans half the central gap. Minimum copper spacing is 0.275 mm. The trial uses copper-sized paste and 0.050 mm mask expansion per edge, leaving 0.175 mm nominal web. Confirm release, mask registration, drain voiding and inspection with the assembler.

[Package drawing 73001](https://www.vishay.com/docs/73001/73001.pdf) gives a 2.05 mm square nominal body, 2.15 mm square maximum and 0.80 mm maximum height. The trial courtyard adds 0.25 mm around the maximum envelope. KiCad 10.0.8 measured 83.6352 mm² across the twelve native courtyard polygons versus 330.4944 mm² originally. Under the [capacity model](../capacity/README.md), the spaced lower bound drops by 264.327 mm². This change alone still leaves a **44.890 mm² shortfall** among known fitted lands. An isolated 4 × 3 fixture at 2.80 mm pitch with four rotations and the existing 0.20 mm clearance returned zero ordinary DRC violations and 58 unrouted connections.

## Electrical limits

- [Vishay pages 1–3](https://www.vishay.com/docs/62934/sia537edj.pdf#page=2) give maximum on-resistances at 25 °C using pulses up to 300 µs and 2% duty. At +2.5 V the N die gives 33 mΩ at 4.8 A. At −2.5 V the P die gives 70 mΩ at −3.3 A. At ±1.8 V these rise to 42 mΩ at 2.5 A and 104 mΩ at −1 A. Using the 2.5 V figures illustratively, a 2 A path through **different phases** dissipates 0.412 W in conduction alone. Actual RMS currents, hot resistance and switching losses remain unknown.
- The 4.5 A magnitude is package-limited. Ambient current and 1.9 W dissipation entries at 25 °C use a 25.4 mm square FR4 test board for five seconds. Steady-state junction-to-ambient resistance reaches 110 °C/W on that board. Check both dies together, nearby bridges, actual copper spreading and cooling. Do not add the two die ratings.
- The [original P](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) and [original N](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlml6244-datasheet-en.pdf) drain limits fall from −30 V and +20 V to −20 V and +12 V respectively. Both gate limits fall from ±12 V to ±8 V. Establish margins for cell sag, braking, regeneration, inductive ringing and source bounce.
- [EFM8BB51 table 4.18](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=32) allows a 2.0 V high and 0.5 V low at 2.5 V VDD under its respective 9 mA and 8 mA high-drive tests. A 2.5 V cell cannot guarantee 2.5 V across either gate. Vishay characterizes switching at 1 Ω generator resistance. The schematic uses 22 Ω series resistors and 100 kΩ pulls. Check reset bias, gate charge, Miller coupling, diode recovery, dead time and the existing neutral-sense issue before considering the change. Mass, flight energy and sourcing remain unverified.
