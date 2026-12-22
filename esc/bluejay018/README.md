# Nuron Rev B0 · Issue 18 · Bluejay assembly comparison

13 December 2026. Four **reference configurations** assembled twice each on Linux x86-64 using an open-source assembler. The release files are comparison inputs only. No ESC timing has been selected or approved. No motor test, board image, current rating, or installation authority follows.

## Clean reproduction

Requires Git, curl, Python 3.10+, dpkg-deb and native KiCad 10.0.8. From the project root in a Bash shell, use a disposable workspace. Keep reference files out of the repository. No device communication is involved.

```bash
set -eu
d=esc/bluejay018
t=$(mktemp -d)
git clone -q https://github.com/bird-sanctuary/bluejay.git "$t/bj"
git -C "$t/bj" checkout --detach 0368d114b72f3939ea49c671b199bf0d13d9079d
git -C "$t/bj" fsck --full
curl -fsSL https://deb.debian.org/debian/pool/main/a/as31/as31_2.3.1-12_amd64.deb -o "$t/as31.deb"
echo "151d1e4ebe762454a1d4d243b4f4f08e5e6488076fbea7dc7836f96b85ac0131  $t/as31.deb" | sha256sum -c -
dpkg-deb --extract "$t/as31.deb" "$t"
for setting in 5_24 10_48 20_96 120_24; do
  curl -fsSL "https://github.com/bird-sanctuary/bluejay/releases/download/v0.21.1-RC1/A_X_${setting}_v0.21.1-RC1.hex" -o "$t/upstream${setting}.hex"
done
kicad-cli sch export netlist --format kicadxml -o "$t/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 -B "$d/topology.py" --bluejay "$t/bj" --netlist "$t/native.xml"
python3 -B "$d/test_hex.py" -v
python3 -B "$d/neutral.py" "$t/bj" "$t/native.xml" "$t/neutral.json"
python3 -B hardware/audit_esc_layout.py "$t/native.xml" "$t/layout.json"
python3 -B "$d/build.py" --bluejay "$t/bj" --as31 "$t/usr/bin/as31" --references "$t" --netlist "$t/native.xml"
```

The topology checker builds on the saved six-step review diagnostic. It checks four BB51 layouts and 12 half bridges, including the existing provisional neutral dividers. Native XML contains a variable export date/path. Compare the firmware hashes and address maps separately from that file digest.

The [upstream Keil build](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/Makefile) was unavailable locally. This alternative expands the 20 pinned source files, resolves RAM, symbols and conditionals, runs as31 for addresses, relaxes generic calls and jumps, and reassembles in scratch space. The frontend only supports these tested configurations and is not a general Keil replacement. Both builds must match each other before checking any reference bytes. Each [v0.21.1-RC1 reference](https://github.com/bird-sanctuary/bluejay/releases/tag/v0.21.1-RC1) is SHA-256 pinned. The tag and pinned commit share the same src tree. Distinct HEX record ordering requires comparing every occupied address and byte, including the boot region and EEPROM. Reject bad checksums, overlaps, reserved addresses, missing termination and unexpected records. Startup checks cover the reset jump, six nominal off levels, phase skip and latch before output enable. This is static evidence only. Bluejay is GPL-3.0-or-later. Observe the Silicon Labs header terms in the upstream source and Debian package licence. No third-party images are distributed.

## Hold for electrical redesign

All four divider pairs R7x90/R7x91 sense VBAT through 33 kΩ / 10 kΩ. Each phase is scaled by the **same** 10/43 factor. At an ideal balanced crossing with one driven terminal at VBAT, one at ground and the floating terminal at half VBAT, comparator differential is −5/43 of VBAT instead of zero. Equality requires the floating terminal to reach VBAT. Check the virtual-neutral network against the actual switching and sampling sequence before selecting any timing. Include resistor tolerance, RC loading, comparator range, transient behaviour, recovery, power-on gate states, shoot-through margin, DShot levels and thermal loss. No physical component, mass or energy change. The four reference tuples are test vectors only. No approved board target or motor-disabled ESC bring-up build exists.

Sources include the [EFM8BB51 datasheet Rev 1.1 §6.1 p.44](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf), [reference manual Rev 0.3 pp.29, 107 and 174](https://www.silabs.com/documents/public/reference-manuals/efm8bb51-rm.pdf), [Microchip virtual neutral §8.2](https://onlinedocs.microchip.com/oxy/GUID-78E22D6C-5DFB-43DC-9878-13A171504D6B-en-US-2/GUID-013AE6B0-B028-44BF-9D66-98EE8BF68AE2.html), the upstream BB51/A and Base layouts and the native XML. Keep issue 18 open pending electrical review.


## DC comparison for B0.3 · issues 6 and 17

Run the commands above to check the pinned comparator mapping and the net names, pins and values of all twelve phase dividers and four battery dividers before analysing the six drive states on each ESC. The output is normalised to VBAT. A root above 1 is algebraic and would lie outside an ideal rail-bounded drive. Clamp levels are terminal voltages. This model omits blanking, PWM phase, inductance, diode conduction, ringing, comparator offset, pin capacitance and leakage.

For a separate [virtual-neutral study](https://onlinedocs.microchip.com/oxy/GUID-78E22D6C-5DFB-43DC-9878-13A171504D6B-en-US-2/GUID-013AE6B0-B028-44BF-9D66-98EE8BF68AE2.html), replace just the reference's 33 kΩ battery arm **in the equations** with three 99 kΩ arms, one from each motor terminal. Retain the 10 kΩ ground arm. The three inputs in parallel give 33 kΩ. Under ideal voltage drive the reference and the divided phase each see a source resistance of (33 × 10) / 43 kΩ. This choice gives the scaled mean of the three phase voltages. With driven levels H and L, the floating terminal x must satisfy 3x = H + L + x. Therefore x = (H + L) / 2 even if the clamps move. The 0.90, 0.05 witness yields 0.475. This witness is illustrative.

The DC screen solves the conductance equation including the floating terminal's contribution to its own reference. It enumerates all 64 independent ±1% corners of the two sense and four model reference resistors. The native circuit uses only four of these variables, so its 16 corners repeat. These tolerances are examples pending MPN selection. The circuit model would add two resistor sites per ESC, eight total. Mass and energy effects remain unknown. No hardware or parts list changed.

The independent gate for a real board target still needs the switching/sampling sequence from the pinned code, transient and comparator margin under actual loading, validated MOSFET gate drive, DShot power-domain limits, a safe dead time and PWM setting, and independent review. Do not select an A/X tuple from the static comparison.

## Layout holds · issues 16 and 17

[The audit](../../hardware/audit_esc_layout.py) compares the root schematic's KiCad XML to the inventory, checks native pin numbers against local library files and compares each numbered HDI study pad to its native net. The report records each discrepancy separately including the reference, pad, schematic net and study net for a mismatch. A blank or value-identical candidate MPN is a screening flag only. A matching pin number cannot establish land dimensions or functional pin identity.

For U701–U704 see [Silicon Labs EFM8BB51 Rev 1.1 §§6.1 and 7.2, pp.44 and 56–57](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf). Verify the distinct corner lands and pin-one orientation against the drawing. Table 7.2 calls for 0.50 mm pitch, X1/Y1 of 0.30/0.90 mm and X3/Y3 of 1.80/1.80 mm. Adjacent 0.30 mm lands have only 0.20 mm nominal copper gap. With 0.06 mm minimum NSMD expansion per edge the nominal web is at most 0.08 mm before tolerances. Require supplier registration and mask approval for the actual finish. Confirm the 0.125 mm stencil, perimeter apertures and the central 2 × 2 array of 0.75 mm apertures on 0.95 mm pitch against the assembly process. Do not substitute a generic QFN20.

The [existing HDI process screen](../../integrated/revb0/hdi016/PROCESS.md) still lacks a supplier cross-section with finished copper, pressed dielectric, registration, fill, impedance and mask data. The four laser vias in the separate study cannot establish return continuity or motor-current capability. Resolve U101/U102/U1701 land clearances, missing geometries and fitted parts before committing placement. The authoritative electrical PCB remains absent.


### ESC MOSFET lands for the B0 layout

Each of the four ESCs uses three AO3401A high-side switches and three IRLML6244TRPBF low-side switches. The project library now includes both manufacturer patterns. In the board top view, gate (1) is lower left, source (2) lower right and drain (3) upper centre. The P-channel source goes to VBAT, the N-channel source goes to ground and the two drains share the motor phase. The schematic keeps the existing device types, gate connections and population. [Alpha & Omega pin drawing](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf#page=1) · [Infineon pin and package drawings](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlml6244-datasheet-en.pdf)

| Manufacturer drawing | Copper size per pad | Gate–source pitch | Row centre spacing |
|---|---|---|---|
| Alpha & Omega PO-00001 Rev N | 0.800 × 0.800 mm | 1.900 mm | 2.400 mm |
| Infineon Micro3, p. 8 | 0.802 × 0.972 mm | 1.900 mm | 1.770 mm |

The 2.742 mm Micro3 dimension spans the outer edges of its lands, giving 1.770 mm between row centres after subtracting 0.972 mm. Both candidates use a 0.05 mm mask expansion per edge and copper-sized paste openings for assembly review. The 24 packages are still unplaced. Gate drive at the low battery corner, switching overlap, phase copper and thermal performance remain open. The package assignments change neither the fitted part count nor nominal device power. Actual mass and battery energy per flight remain unmeasured. [Alpha & Omega land drawing](https://www.aosmd.com/sites/default/files/res/package/SOT23.pdf) · [Infineon Micro3 recommended footprint](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlml6244-datasheet-en.pdf#page=8)

## BB51 machine instructions and interface review · 16 December 2026

[The ROM audit](bb51_paths.py) runs twice for each of the four A/X fixtures before checking the release address map. It looks for unique instruction sequences within occupied code space, checks the six adjacent pairs of forward/reverse routines, tests selected branch destinations and rejects one mutated operand or opcode per sequence. This is static matching in a known image. It cannot prove interrupt latency, all execution paths or physical switching. See the pinned [A definition](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Layouts/BB51/A.inc), [Base macros](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Layouts/Base.inc), [commutation code](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Modules/Commutation.asm), [timer ISRs](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Modules/Isrs.asm), [timing code](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Modules/Timing.asm) and [main loop](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Bluejay.asm).

[EFM8BB51 RM Rev 0.3](https://www.silabs.com/documents/public/reference-manuals/efm8bb51-rm.pdf) tables 15.1–2 and §15.4.3 resolve the non-linear comparator mux. CMP0MX codes 0x12, 0x10 and 0x11 select A, B and C on the positive input via QFN pins 19, 1 and 20. All three select P0.4 on pin 18 for the negative reference. The non-inverted output is read via CMP0CN0 bit 6. The main loop alternates high and low waits, with the requested level reversed during direction-change braking. The demagnetisation, startup and timeout logic can delay or suppress an otherwise expected crossing. No phase inversion fixes the reference voltage.

PCA0POL is zero. For the PWM leg, P1SKIP masks FC, F3, CF (hex) route CEX0 and CEX1 to P1.0/1, P1.2/3 and P1.4/5 respectively. The low-side NMOS is active high and the PMOS active low. For each step below, the first letter is the high-side phase, the second the low-side PWM phase and the third the sensed phase. Step 1 here starts with the transition labelled comm1_comm2 upstream.

| Sequence | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Forward | ACB | ABC | CBA | CAB | BAC | BCA |
| Reverse | CAB | CBA | ABC | ACB | BCA | BAC |

Timer 0 handles pulse measurement and telemetry. Timer 1 detects frame boundaries and updates the two PCA compare channels. Timer 2 tracks periods, and Timer 3 controls timeouts. [RM §18, p.212](https://www.silabs.com/documents/public/reference-manuals/efm8bb51-rm.pdf#page=212) gives the centred PWM period of 2^(N+1) clock ticks. The run clock uses the [49 MHz oscillator with ±2% allowance](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=12). The timer ISR subtracts counts from the inverted compare value, clamps underflow and applies a braking limit. Reported skew is the unclipped count interval only.

| Fixture | Bits | Nominal PWM (kHz) | Nominal compare skew (ns) |
|---|---:|---:|---:|
| 5_24 | 10 | 23.926 | 102.04 |
| 10_48 | 9 | 47.852 | 204.08 |
| 20_96 | 8 | 95.703 | 408.16 |
| 120_24 | 10 | 23.926 | 2448.98 |

### Electrical holds

* [Silicon Labs Tables 4.17 and 4.18](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf#page=31) specify 171 ns **typical** response at 100 mV differential in mode 0. The 100 ns upstream source comment cannot set a settling limit. Check input range 0 to VDD including transients. With nominal 33 kΩ and 10 kΩ and just the typical 2.8 pF comparator capacitance, the illustrative time constant is 21.5 ns. All sixteen 100 pF filters are checked DNP. Include board, package, motor and probe loading before selecting any blanking window.
* At 25 °C an illustrative sensitivity screen combines 10 mV input offset with opposing 2 µA pin leakage through each nominal 7.674 kΩ source. This gives 40.7 mV differential, or 175 mV referred to the terminal on the present divider, 262.5 mV with the moving reference. These are separate from resistor corners. They omit temperature drift and switching effects.
* Native DShot 1–4 use U101 pins 42, 43, 13, 19 through R7161–R7461 (one per channel) to pin 17. INT0/1 select P0.5 with opposite polarity choices. Inverted DShot enables push-pull telemetry and the timer switches the line back to a released open-drain state. The [earlier Artery V2.12 loaded CMOS table, p.70](https://atkap.arterytek.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf#page=70) gives VDD−0.4 V at 4 mA normal drive. At nominal FC 3.3 V and ESC 4.2 V this gives 2.90 V against a required 2.94 V, a −40 mV example before series drop. The actual load is different. Confirm the [current V2.30 source](../../rev-a5-source/flight/source-register.md), GPIO mode, tolerances, board loading, unpowered injection, reverse-drive tolerance and turnaround before selecting bidirectional operation.
* Confirm non-overlap with the actual FETs, gate charge, board parasitics, battery range, drive strength, startup, brownouts, demagnetisation and faults. C2CK and C2D are checked to their test pads. No motor-disable guarantee exists. No board timing tuple, current rating or energising authority follows.

### Local output and provenance

By default both assembly directories are disposable. To inspect both sets of actual comparison outputs privately, use the clean recipe above and append `--comparison-output "$t/unpublished"` to build.py with a new directory. Both sets must pass complete equality checks before any copy is written. These files are unqualified fixtures, never board firmware. The public CI archive includes address ranges, per-range and complete hashes, both run digests and the instruction-check results. The eight fixtures remain only on the temporary runner. Consult the [upstream licence and source](https://github.com/bird-sanctuary/bluejay/tree/0368d114b72f3939ea49c671b199bf0d13d9079d) and the [Silicon Labs header notice](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/src/Silabs/SI_EFM8BB51_Defs.inc) before considering any redistribution.
