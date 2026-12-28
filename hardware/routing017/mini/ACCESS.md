# Test access and seven missing lands · #16 and #17

**Placement study only.** Stage priorities, pilot independence, test coverage and release holds stay unchanged. The motor phase pads, mounting keepouts, C601, C3001 and C3002 retain their original geometry. No power, mass, runtime or routing gain is established.

The access CSV covers **44 sites and 64 terminals**. KiCad 10.0.8 read the 11 local patterns and their closed courtyards. Each pad number matches a node in a fresh Rev B0 XML export. The CSV records the native net at each pad, including two isolated contacts. Dimensions in mm refer to drawn courtyard centrelines, before the separate 0.15 mm gap. Keep the existing board and process rules. A placement reservation does not qualify an interface, change the schematic library or resolve an inventory hold.

## Bare contacts

All contact patterns expose copper through mask, with no paste. Numbers increase from left to right in the unrotated front view. Check rear mirroring, pin-one identification and fixture orientation against the assembled board.

| References | Trial geometry in mm | Condition |
| --- | --- | --- |
| TP101–106, TP192–195, TP292–295, TP392–395, TP492–495, TP610–613, TP670, TP1501, TP1601 | Keep Ø1.00 copper, reserve 1.20 square | All 29 require probe access. This trial moves TP1501 and TP1601 and uses smaller probe footprints. Update the fixture and verify probe identification before adoption. |
| J1003–1006, J1010–1011 | 1.00 square copper, reserve 1.20 square | J1003–1006 shrink from 2.50 square. Requires probe-based ELRS service and validation of ground and supply contacts. Keep larger lands if wire attachment or current requirements demand them. |
| J1201, J1202 | Ø1.00 on 1.27 pitch, four and five targets | J1201 retains D+, D−, ground and isolated pad 4 despite the old three-pad name. No VBUS feed or sensing circuit. J1202 pad 4 is a rail reference. Prevent backfeed and verify USB signal integrity. |
| J902 | Four 1.00 × 1.50 rounded pads on 1.50 pitch | Extend the project's J901 camera pattern by one pad. Check VTX wire size, current, solder access, strain relief and harness exit. |
| J501, J601 | Keep all eight existing lands and add 0.25 around each array | Retain J501 pad 5 NC and J601 battery polarity. Lead exits, mechanical support and battery current remain unverified. |

[INGUN GKS-050-0018](https://ingun.com/en/products/GKS-050-series/GKS-050-0018) has a 0.50 mm tip, 0.78 mm barrel, 1.27 mm grid and 1 N spring force at working stroke. A centred 1.00 mm target leaves a nominal 0.25 mm radial tip allowance. Check mask registration, fixture tolerance, probe sweep, KS-050 receptacles, approach on each face, local board support, simultaneous forces and post-assembly access. Require direct access to every test node before accepting this option.

For 35 single contacts, rectangular bounds with the 0.15 mm gap shrink by up to **132.80 mm²** if all trial courtyards apply. This compares 31 squares of side 2.15 and four of side 3.65 against 35 of side 1.35. Keeping both original PG courtyards reduces the estimate to 127.20 mm². The original circular test courtyards occupy less than their bounding boxes. This estimate cannot be deducted from a polygon-area result.

## Supplier drawings and open selections

- **FB1301 and FB1302** use the [Murata BLM15AG SN family, §12.1, p. 7](https://media.onzuu.com/static/datasheets/murata-electronics-blm15pd121sn1d.pdf#page=7). The two 0.40 × 0.50 lands have a 0.40 gap. No MPN or impedance selected. Check both filters independently for bias, current, resistance, droop, resonance and thermal margin. Keep the PMU and analogue outputs separate from the SMPS input.
- **L1301** uses the 1 µH DFE201612P-1R0M=P2 candidate. [Murata J(E)TE243A-0033A-01, sheet 5](https://www.y-ic.es/datasheet/e3/DFE201612P-1R0M-P2.pdf#page=6) shows a 2.40 span, 0.80 gap and 1.80 height. The [family catalogue](https://www.murata.com/~/media/webrenewal/products/inductor/chip/tokoproducts/wirewoundmetalalloychiptype/m_dfe201612p.ashx?la=zh-cn) differs. The trial uses the larger drawing. Obtain the current part-specific land and check saturation, heating, switch loop and snubber against [ST AN5967, table 6](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=14).
- **Y301** retains pins 1 and 2 on DEC_XTAL1 and DEC_XTAL2. The [Abracon ABM3 drawing, p. 3](https://abracon.com/Resonators/ABM3.pdf#page=3) gives 1.90 × 2.40 lands on 4.10 pitch. [ABM3-14.31818MHZ-D2Y-T](https://abracon.com/parametric/crystals/ABM3-14.31818MHZ-D2Y-T) confirms a two-pad fundamental version. Initial ±20 ppm and stability ±30 ppm consume the entire [TI ±50 ppm budget, §3.16](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf#page=22) before ageing and load error. Select a tighter grade, verify startup, ESR and drive, and size C318 and C319 from measured parasitics. No clock MPN approved.
