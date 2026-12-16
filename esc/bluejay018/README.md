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
python3 -B "$d/build.py" --bluejay "$t/bj" --as31 "$t/usr/bin/as31" --references "$t" --netlist "$t/native.xml"
```

The topology checker builds on the saved six-step review diagnostic. It checks four BB51 layouts and 12 half bridges, including the existing provisional neutral dividers. Native XML contains a variable export date/path. Compare the firmware hashes and address maps separately from that file digest.

The [upstream Keil build](https://github.com/bird-sanctuary/bluejay/blob/0368d114b72f3939ea49c671b199bf0d13d9079d/Makefile) was unavailable locally. This alternative expands the 20 pinned source files, resolves RAM, symbols and conditionals, runs as31 for addresses, relaxes generic calls and jumps, and reassembles in scratch space. The frontend only supports these tested configurations and is not a general Keil replacement. Both builds must match each other before checking any reference bytes. Each [v0.21.1-RC1 reference](https://github.com/bird-sanctuary/bluejay/releases/tag/v0.21.1-RC1) is SHA-256 pinned. The tag and pinned commit share the same src tree. Distinct HEX record ordering requires comparing every occupied address and byte, including the boot region and EEPROM. Reject bad checksums, overlaps, reserved addresses, missing termination and unexpected records. Startup checks cover the reset jump, six nominal off levels, phase skip and latch before output enable. This is static evidence only. Bluejay is GPL-3.0-or-later. Observe the Silicon Labs header terms in the upstream source and Debian package licence. No third-party images are distributed.

## Hold for electrical redesign

All four divider pairs R7x90/R7x91 sense VBAT through 33 kΩ / 10 kΩ. Each phase is scaled by the **same** 10/43 factor. At an ideal balanced crossing with one driven terminal at VBAT, one at ground and the floating terminal at half VBAT, comparator differential is −5/43 of VBAT instead of zero. Equality requires the floating terminal to reach VBAT. Check the virtual-neutral network against the actual switching and sampling sequence before selecting any timing. Include resistor tolerance, RC loading, comparator range, transient behaviour, recovery, power-on gate states, shoot-through margin, DShot levels and thermal loss. No physical component, mass or energy change. The four reference tuples are test vectors only. No approved board target or motor-disabled ESC bring-up build exists.

Sources include the [EFM8BB51 datasheet Rev 1.1 §6.1 p.44](https://www.silabs.com/documents/public/data-sheets/efm8bb51-datasheet.pdf), [reference manual Rev 0.3 pp.29, 107 and 174](https://www.silabs.com/documents/public/reference-manuals/efm8bb51-rm.pdf), [Microchip virtual neutral §8.2](https://onlinedocs.microchip.com/oxy/GUID-78E22D6C-5DFB-43DC-9878-13A171504D6B-en-US-2/GUID-013AE6B0-B028-44BF-9D66-98EE8BF68AE2.html), the upstream BB51/A and Base layouts and the native XML. Keep issue 18 open pending electrical review.
