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
