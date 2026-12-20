# Nuron Rev B0 · Native supply paths

The merged schematic at `c45ea8e` produced 16 errors and 65 warnings in KiCad 10.0.8. Six were passive DC supply paths already connected on the drawing. After recording the actual source at each downstream wire and assigning the fitted part candidates, native ERC reported **10 errors and 65 warnings**. The later ESC package review cleared 24 footprint-link warnings, leaving 10 errors and 41 warnings. [ESC land drawings](../../../esc/bluejay018/README.md#esc-mosfet-lands-for-the-b0-layout) The before/after native netlists have identical assignments and pin types on all 1,695 physical terminals. The schematic remains an unfinished, unpowered prototype. [Issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15)

## Power paths

The original 14 supply findings cover 24 power inputs. All trace to J601.2 on BAT_CELL through the 1 mΩ R801 shunt to VBAT. J601 is the copper battery interface and R801 still lacks bundled geometry. Six fitted passives conduct DC to their respective consumers. Their power flags use KiCad's convention for a driven supply behind a passive component. The flags have no physical footprint or BOM quantity. [KiCad electrical connection checks](https://docs.kicad.org/10.0/en/eeschema/eeschema.html#_power_pins_and_power_flags)

**Seven of those 14 nets rely on missing controls.** AI_CHARGE_REQUEST has two inputs and a pull-down. The latest XML connects it to U2402.1 and U2403.1. It does not drive U2401.MR as an earlier milestone described. U2403.4 reaches U2201.3 but lacks an active request. Five supply enables and the UART isolator enable also have only inputs and pull-downs. AI_EN reaches only U101.20 and R104.1. AI_NRST reaches only U1301.C2. Keep the rails disabled. An unconditional strap would bypass sequencing and reserve supervision.

| ERC representative | Additional power inputs | Intended supply after VBAT |
|---|---|---|
| U301.4 | — | U610.6 → FB630 → 3V3_VIDEO |
| U1101.B1 | U1101.J4 | U610.6 → FB1101 → +3V3_GPS, J6 open |
| U701.4 through U704.4 | Four separate findings | R7160, R7260, R7360, R7460, each a fitted 0 Ω link to VBAT |
| U2601.1 | — | R2601 → R2602 → local CTRL_DIODE_IN, 440 Ω nominal |
| U303.20 | U1301.D4 | U2201 → U2001 → AI_PRIMARY_VIN → U320.6 → L320 → 1V8_AI_AUX |
| U303.4 and U303.32 | Two separate findings | 1V8_AI_AUX through R316 and R317 respectively |
| U1301.F1 | — | 1V8_AI_AUX via FB1301 to the PMU |
| U1301.K4 | U1301.P2, R3 | 1V8_AI_AUX via FB1302 to the analogue supply |
| U1301.J1 | U1301.J2, J3 | AI_PRIMARY_VIN → U1501.5 → L1501 → AI_1V8_SMPS_INPUT |
| U1301.M5 | U1301.M6–M9 | J1–J3 → internal switch H1–H3 → L1301 → AI_CORE, feedback F3 |

**The eighth outstanding supply error is U2601.1.** Its local input has R2602.2 and C2601.1 (1 µF) as its only other endpoints. R2601 and R2602 intentionally limit current into the LM66100 and its 44 µF nominal reservoir. AI_CONTROL_VIN supplies U2501, U2701, three logic gates and associated pull-ups. At 3.0 V VBAT, 444.4 Ω worst series resistance and zero diode loss, maintaining the 2.424074 V conservative rising threshold allows 1.296 mA. At 1.5 mA the same ideal supply reaches just 2.3334 V. The opposite resistance corner limits a hard short to about 9.64 mA at 4.2 V. Lowering the resistances changes that battery fault and startup current. Closing this finding requires a reviewed worst-case aggregate load including transitioning inputs, diode drop, capacitor charging and the final sequencer load, plus a startup/brownout and stored-energy check. [Original resistor fault screen](../../../docs/AI-CONTROL-RESERVOIR-033.md), [control-valid threshold and retention screen](B03.md)

U2001.5 and U2601.5 are unused ST outputs grounded per [TI LM66100 Rev A, p. 3](https://www.ti.com/lit/ds/symlink/lm66100.pdf). Pin 3 senses the corresponding output. TI directs the unused open-drain ST pin to ground. The native audit now identifies each conflict against #FLG602 by its two pin UUIDs, sheet, grounded open-collector ST terminal and LM66100DCKR ordering code. It records both as datasheet-directed connections. The raw result still includes all ten errors. Eight are unresolved supply findings. The schematic preserves the terminal types and mandatory ground connections.

### Reservoir startup and sustained discharge

The native supply bank is 44.5 µF nominal. It includes five 100 nF bypasses in addition to C2602 and C2603. The 1 µF C2601 is on the input side of U2601. R2503/R2504 pull up the two open-drain comparator outputs, R2701 pulls up the supervisor output, and both 10 kΩ gate pull-downs draw supply current while U2902/U2903 drive high. The canonical request is held low. The discharge rows show the demand a future sequencer would create.

| Output state | Pulls conducting | Current left for ICs, leakage and future logic at 2.5 V VBAT | At 3.0 V VBAT |
|---|---|---:|---:|
| Reset asserted, both auxiliary rails low | R2503, R2701 | 122 µA | 1,247 µA |
| CTRL valid and idle, both rails low | R2503 | 146 µA | 1,272 µA |
| CTRL valid and both discharges requested, both rails above threshold | R2504, R2803, R2804 | −343 µA | 782 µA |
| Same request, AUX18 low and AUX33 still high | R2503, R2504, R2803, R2804 | −368 µA | 757 µA |

These figures evaluate (VBAT − 2.424074 V)/444.4 Ω minus the load through the conducting resistors at −1%, assuming zero diode loss and full output swing. Negative headroom means the DC source cannot maintain the conservative rising threshold in that model. An already valid supervisor has hysteresis. In the last row at 2.5 V, even with zero IC current the modeled equilibrium is below the conservative early falling threshold (2.36495 V). A transient request can instead draw on the precharged bank. The current and discharge duration of the eventual sequencer matter. [Nexperia 74LVC1G97, tables 4 and 8](https://assets.nexperia.com/documents/data-sheet/74LVC1G97.pdf) · [TI TPS3808, electrical and timing characteristics](https://www.ti.com/lit/ds/symlink/tps3808.pdf)

The CI shutdown report also integrates this load line. As a sensitivity case, holding other draw at 50 µA with an ideal diode and nominal capacitors gives a cold 0 → 2.424074 V crossing at 87.2 ms (2.5 V VBAT) or 34.5 ms (3 V VBAT). The TPS3808 open-CT release delay follows the crossing. A previously charged, *isolated* 44.5 µF output under the last table load gives 31.1 ms from 2.8 V to 2.36495 V. Each case freezes the pull states. Real POR behavior, body-diode precharge, gate transitions, capacitor bias, leakage, source sag, and rail crossings change the time. The TLV6700 needs up to 450 µs above 1.8 V at startup. Nexperia specifies 4 µA maximum static gate supply current at its rail-input test condition and up to 500 µA additional at its intermediate-input test point. The illustrative 50 µA cannot bound those transitions. Leave U2601.1 open in ERC pending startup, retention and warm-retry evidence. [TI TLV6700, §7.5](https://www.ti.com/lit/ds/symlink/tlv6700.pdf#page=5) · [TI LM66100, §§6.5 and 8.3.2](https://www.ti.com/lit/ds/symlink/lm66100.pdf)

## Six fitted DC paths

| Sites | Physical source and load | DC screen |
|---|---|---|
| R7160, R7260, R7360, R7460 | Each VBAT link feeds one EFM8BB51F16G-C-QFN20 VDD pin 4, a test pad, 4.7 µF and 100 nF to ground. | ERJ2GE0R00X is a 0402 jumper with 50 mΩ maximum resistance. At an illustrative 100 mA the link drops at most 5 mV and dissipates at most 0.5 mW. G-grade operating VDD is 1.8–5.5 V, over −40 to 85 °C. |
| FB630 | U610.6 supplies the THS7314D U301.4 through the bead, with two 100 nF and two 10 µF bypass capacitors on 3V3_VIDEO. | BLM21PG221SN1D is 0805, 220 Ω at 100 MHz and 45 mΩ maximum DCR. At the THS7314's specified full-temperature 24 mA maximum quiescent current at 3.3 V, the DC drop is at most 1.08 mV. The driven video outputs require additional current. |
| FB1101 | U610.6 supplies both MIA-M10Q B1 and J4, the 10 kΩ reset pull-up, 4.7 µF and 100 nF on +3V3_GPS. J6 is open for common VCC/V_IO operation. | The same bead drops at most 4.5 mV at the receiver's 100 mA startup example. The capacitor charging current and the regulator's startup response require separate measurement. |

The Panasonic series specifies a 1 A rated jumper current with temperature derating. The Murata part specifies 2 A at 85 °C and 1.25 A at 125 °C. Both are component limits. A 2.5–4.2 V screen at VBAT gives 2.495 V at the ESC VDD link's 100 mA example at the low end. Apply the actual board's shunt loss, voltage transients, motor switching, supply decoupling and link current before accepting the ESC rail. A 3.219573 V lower divider estimate for U610 gives 3.215 V at 100 mA after the GNSS bead. Converter ripple, terminal voltage under load, capacitor bias, inrush, ferrite impedance versus frequency and resonance remain unmeasured. Inspect return placement and scope each supply at its IC. [Panasonic ERJ2GE0R00X](https://na.industrial.panasonic.com/products/resistors/smd-chip-resistors/lineup/chip-resistors/series/57490/model/59955), [Panasonic jumper data](https://api.pim.na.industrial.panasonic.com/file_stream/main/fileversion/255705#page=8), [Silicon Labs EFM8BB51 electrical characteristics](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=20), [Murata BLM21PG221SN1D specifications](https://www.murata.com/en-eu/api/pdfdownloadapi?cate=cgsubChipFerriBead&partno=BLM21PG221SN1D#page=3), [TI THS7314 supply current](https://www.ti.com/lit/ds/symlink/ths7314.pdf#page=4), [u-blox MIA-M10Q power requirements](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf#page=15)

Part counts remain unchanged. The candidate components' typical subtotal is about 23.2 mg (four 0.8 mg jumpers and two 10 mg beads). The selected bead geometry still needs bundling and inspection. The jumper land is bundled and awaits board approval. Battery energy per flight remains unmeasured.

## Limits of the voltage check

For PWM feedback accuracy ±1%, nominal feedback V and independent resistor tolerance t, the high case uses V × 1.01 × (1 + Rtop × (1+t) / (Rbottom × (1−t))). Reverse the tolerance signs for the low case.

- [TPS63802 Rev D, pp. 4, 6](https://www.ti.com/lit/ds/symlink/tps63802.pdf) gives 0.500 V. R610/R611 at 511/91 kΩ ±1% yield 3.219573–3.398057 V. Compare with [THS7314 Rev A, p. 2](https://www.ti.com/lit/ds/symlink/ths7314.pdf) at 3–5 V and [MIA-M10Q R08, pp. 9–13](https://content.u-blox.com/sites/default/files/documents/MIA-M10Q_DataSheet_UBX-22015849.pdf) with common VCC/V_IO and VIO_SEL open.
- [TPS62823 Rev C, pp. 3, 5](https://www.ti.com/lit/ds/symlink/tps62823.pdf) gives 0.600 V. R320/R321 at 200/100 kΩ ±0.1% yield 1.779626–1.820426 V. Compare with [TVP5150AM1 Rev E, p. 74](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf) at 1.65–1.95 V for the three decoder inputs and [STM32N657 DS14791 Rev 11, pp. 109–110, 141–142](https://www.st.com/resource/en/datasheet/stm32n657z0.pdf) at 1.62–1.89 V for VDDA18PMU and VDDSMPS. The latter uses a separate [TPS6282618 Rev I, p. 3](https://www.ti.com/lit/ds/symlink/tps62826.pdf) fixed 1.8 V path.
- [TPS2553 Rev G, pp. 4–5](https://www.ti.com/lit/ds/symlink/tps2553.pdf) specifies 2.5–6.5 V on IN. The [EFM8BB51 Rev 1.1, p. 20](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf) VDD range is 1.8–5.5 V. The links pass battery transients directly. No cutoff, current or protection rating follows.

The divider limits omit bias, ripple, filter drops, transients, load regulation and operating-mode changes. They cannot establish startup, off-state isolation, boot, brownout behaviour, clock margins or pilot independence. The control feed falls by 0.440 V per mA nominal before the diode. Verify actual load and inrush. The next electrical change needs an independently reviewed request, sequencing, reset and isolation circuit with hardware fault responses and timing evidence.

## Repeat on the restored branch

Run from repository root with a new export. KiCad must return 5 for the existing findings. The audit rejects a changed error set until reviewed.

```sh
set -eu
out=$(mktemp -d)
sch=hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
d=integrated/revb0/rails015
kicad-cli sch export netlist --format kicadxml -o "$out/net.xml" "$sch"
rc=0
kicad-cli sch erc --severity-all --exit-code-violations --format json -o "$out/erc.json" "$sch" || rc=$?
test "$rc" -eq 5
python3 -B "$d/trace.py" "$out/net.xml" "$out/erc.json" > "$out/paths.json"
python3 -B "$d/test_paths.py" "$out/net.xml" "$out/erc.json"
```

The 186 checked terminals cover the reviewed paths and selected control, feedback and return points. The script checks the native XML against the inventory and the ERC error identities. Its 274 adverse cases use temporary in-memory changes. No result approves the unresolved errors.

See [the B0.3 timing and boot review](B03.md) for the conditional shutdown deficit, isolated buffered clocks and reproduction commands.
