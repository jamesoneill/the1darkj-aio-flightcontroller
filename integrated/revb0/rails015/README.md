# Nuron Rev B0 · Native supply paths

13 December 2026 · [Issue 15](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/15) · **Keep unpowered.** Parent 04f5436. This is a schematic connectivity review. The PCB remains incomplete. There is no change in parts, mass or measured energy.

## Main result

KiCad 10.0.8 identifies 14 supply nets by one input each. Those nets serve 24 power inputs. Each has a drawn path back to J601.2 on BAT_CELL through R801 to VBAT. The route traverses at least one passive component after the apparent source. Converters are conditional energy transfers. A switch pin is not a regulated output. The 1 mΩ shunt R801 lacks bundled geometry in the inventory. J601 is the copper battery interface, on board and excluded from component quantity, with DNP false.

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

U2001.5 and U2601.5 are unused ST outputs grounded per [TI LM66100 Rev A, p. 3](https://www.ti.com/lit/ds/symlink/lm66100.pdf). Pin 3 senses the corresponding output. Keep both ST flags against #FLG602 visible pending independent ERC disposition. No extra drivers or flags, pin-type changes or exclusions were introduced.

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

The 158 checked terminals cover the reviewed paths and selected control, feedback and return points. The script checks the native XML against the inventory and the ERC error identities. Its 208 adverse cases use temporary in-memory changes. No result approves the unresolved errors.

See [the B0.3 timing and boot review](B03.md) for the conditional shutdown deficit, isolated buffered clocks and reproduction commands.
