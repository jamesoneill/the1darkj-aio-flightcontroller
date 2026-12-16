# Pilot and AI boundary in Rev B0 | #15 and #18

**Unfinished engineering prototype. Electrical acceptance remains blocked.**
This check reads the canonical KiCad schematic export. It preserves known gaps
as regression checks so adding a driver or substituting a part triggers review.
There are no component, routing, firmware, mass or operating energy changes.

## Reproduce from the repository root

Use KiCad 10.0.8 as pinned in [CI](../../../.github/workflows/nuron-boundary.yml).

```bash
d=integrated/revb0/boundary015
xml=$(mktemp)
kicad-cli sch export netlist --format kicadxml -o "$xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 -B "$d/boundary.py" "$xml" > /tmp/pilot-boundary.json
python3 -B "$d/test_boundary.py" "$xml" -v
python3 validation/run_a8.py
python3 scripts/release_gate.py --phase integration
python3 scripts/release_gate.py --phase production
```

Production must stay blocked. CI records the tested merge revision, native XML,
JSON evidence, tests and hashes in the pilot-evidence artifact. The JSON includes
all endpoints on mixed nets, exact protected signal memberships, selected supply
anchors and the 16 binary combinations of FC, MAIN, AUX 3.3 V and AUX 1.8 V.
These are conditional exposures. Empty review lists confer no clearance.

## How the partition works

Match every exported component to its sheet in the [inventory](../../../manufacturing/b0-component-inventory-DRAFT.csv).
Exclude schematic power flags. Treat sheets 06 and 13–29 as AI except U1401
(the bridge) and its FC side C1401, R1401 and R1402. Sheet 05 puts U301,
C301/302/312/315 and R301–304 on the pilot side and the remaining parts on
AI. All other sheets belong to the non-AI domain named pilot. DNP option pins
remain visible in the XML. Validate critical fitted states and use the existing
[pin checks](../../../firmware/targets/wiring.py) for all N657 balls, sensor
nets, video defaults and decoder pins. The checker enumerates nets between
these domains. Components spanning rails require the additional analysis below.
A netlist cannot model internal paths, PCB faults, parasitics or off-board wiring.

| Mixed nets | Electrical exposure and required evidence |
|---|---|
| VBAT and GND | The 15 AI battery endpoints and common return remain present even with AI disabled. U610 for FC, U670 for ELRS and U620 for video share the battery with the AI front end. Bound inrush, shorts, discharge, ground shift, rail dips and retention through resets. Independent supply names give no guarantee of continuity. |
| +3V3_FC, FC_AI_TX, FC_AI_RX and AI_UART_ISO_EN | FC PB10 drives U1401.5. U1401.4 reaches PB11 with R1402 to FC. R1401 holds OE low with no other authority. PA9/PA10 to U1003 are separate from this UART, with test pads J1006/J1005. Keep takeover and failsafe local to FC and radio. |
| 3V3_AI_MAIN, N657_UART_RX and N657_UART_TX | U1401.8 reaches B9 with R1403 to MAIN. B14 drives U1401.1. Check both directions for a stuck line, either supply absent and intermediate ramp voltages. [TXU0202 SCES942A](https://www.ti.com/lit/ds/symlink/txu0202.pdf) pin table and §9.3.4 specify isolation conditions. Do not extrapolate partial-power limits through the entire ramp. |
| AI_BUFFER_SOURCE | U301.7 drives R304 into COM1 U302.11 even with AUX off. The switch feeds R305/R306, C303 then U303.1. Bound leakage, powered-off input voltage, disable margin and faults reflected into the common buffer. [TMUX1072 SCDS382C](https://www.ti.com/lit/ds/symlink/tmux1072.pdf) pin table and §§6.5, 8.4.1 apply. PF3 held low defeats R307. The internal pull-down also competes with release. |

## Video load and default power

R622 pulls U620 EN to VBAT. PB8 ends on FC_VIDEO_DISABLE with R105.
Q620/R623/R624 and the alternate R906 camera feed are DNP. R905 selects
+5V_VIDEO for J901. J902 uses that same rail and VTX_CTRL from U101.40.
Check startup and undervoltage against [TPS61023 SLVSF14B](https://www.ti.com/lit/ds/symlink/tps61023.pdf)
§§6.5 and 7.3.2. A default enable does not prove a stable video supply.

J901.3 has one R301 termination and feeds both U301 inputs through C301/C302.
Both channels share U301 and FC power through FB630. U301.8 drives R302
into R303 to ground and R901 to J902.3. With ideal 75 Ω R302/R303 and zero
R901, a high-impedance VTX presents 150 Ω total to the output and gets 1/2
its voltage. A 75 Ω VTX in parallel with R303 presents a 37.5 Ω shunt,
112.5 Ω total and 1/3 of the output voltage. These are resistor ratios only.
Identify the VTX input and verify amplitude, sync, shared package loading and
fault response against [THS7314 SLOS513A](https://www.ti.com/lit/ds/symlink/ths7314.pdf)
pp. 3–5. Retain the existing population pending that decision.

## Reset, held lines and power transitions

- FC PB2/BOOT1 shares AI_EN with R104 only. Preserve the FC boot strap.
  AI_NRST has only U1301.C2. Eight request, rail and bridge control nets
  contain only inputs and pull-downs. AI_RESERVOIR_EN does have an output
  at U2403.4 driving U2201.3 with R2202 to ground, but AI_CHARGE_REQUEST
  at U2403.1 lacks a driver. There is no complete fitted sequencer.
  Keep AI disabled. Retention, independent hardware inhibit, reset ordering
  and controlled discharge remain open in the [rail trace](../rails015/README.md).
  Optional sequencer studies provide no fitted authority.
- When MAIN falls first, AUX can still feed PB10/PB11, PB12, PE0 and PF3
  via R312/R313, R310, R311 and R307 respectively. Open drain cannot
  guarantee zero injection. When AUX falls first, prevent internal pulls or
  driven outputs from sourcing dead devices. Check skew between AUX 1.8 V
  and 3.3 V, AON, core and I/O rails and measure residual voltages. Bound
  clamp currents in both directions or provide independent isolation.
- Two 2.2 kΩ pulls at 3.3 V into ideal low SCL and SDA take 3 mA total.
  This conditional current excludes device and converter loads. Either
  held line can prevent standby completion indefinitely. A watchdog or
  lost rail must independently inhibit the tap, clock and bus, preserve
  required reset/PDN timing and force a verified safe state. See
  [TVP5150AM1 SLES209E](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf)
  §§3.18–3.19, 3.21.4 and the [decoder study](../../../docs/NURON-DECODER-15.md).
- Decoder data D5 lands on PN9 in the AUX VDDIO3 bank alongside the flash
  interface. Check R324–326 and flash power/reset with this bank. D0–4,
  D6–7 and sync reach MAIN-supplied inputs. R314 also biases the decoder
  address strap. SCLK drives U304 on MAIN. PF5 held low overrides R308
  so undefined clock levels can reach PA6/BOOT1 despite R309. Prove both
  boot straps and clock isolation at cold start, warm reset and brownout.
  See [STM32N657 DS14791](https://www.st.com/resource/en/datasheet/stm32n657x0.pdf)
  Fig. 7, Tables 18, 20, 25 and 67, [74AUP1G125](https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf)
  Tables 3–4 and 6–9, and the [clock study](../clock015/CLOCK-POWER.md).

Remaining evidence must cover FC and receiver reset behaviour, manual
control, failsafe and continuous pilot video under AI off, stalled code,
held controls, loss of either domain and recovery. No bench data, board
approval, manufacturing or flight release is implied.
