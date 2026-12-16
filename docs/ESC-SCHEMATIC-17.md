# Four ESC schematic geometry • Rev B0

13 December 2026 • [Issue 17](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/17) • Electrical review required

At integration 89fda76, the wire stubs beside each channel's two bypass capacitors overlap in projection. KiCad exports the correct distinct VDD and ground nets. The drawing is ambiguous. Move C7161, C7261, C7361 and C7461 down 13 mm in schematic coordinates before aligning symbol origins to a 1.27 mm grid. Move their terminals, wire stubs, labels and no-connect markers together. Retain every original part, footprint, pin and net. No PCB geometry, BOM, mass or power change follows.

The revised static audit includes wire endpoints touching another segment, overlapping stubs, and contradictory no-connect markers. A crossing without a junction or endpoint remains separate. The historical fixture migrates expected bytes for this sheet only. The negative tests cover the previous four ambiguities, crossings, junctions and detached stubs.

## Verification

Export the root XML before and after in the same path. Compare every element after clearing only the export date. The two KiCad 10.0.8 exports matched across all 1,695 nodes. Full-severity ERC returned 5 on both revisions. Warnings went from 1,083 to 607. Off-grid findings went from 1,003 to 527. All 16 errors and four ignored checks remain. The unchanged PCB still requires placement and routing. These results grant no export, purchasing or hardware authority.

Run in a disposable checkout. Keep the initial native report before regenerating.

```sh
python3 esc/generate_esc4.py
python3 integrated/build_project.py
python3 integrated/build_a7.py
python3 hardware/assemble_rev_b0.py
python3 esc/test_grid017.py
python3 validation/test_schematic_geometry.py
python3 validation/test_power_review003.py
kicad-cli sch export netlist --format kicadxml -o /tmp/esc-grid.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
kicad-cli sch erc --severity-all --format json --exit-code-violations -o /tmp/esc-grid-erc.json hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
```
