# Issue 16 · U1701 on the 40 mm engineering board

**CAD decision.** U1701 uses the active TI LP5907MFX-1.8/NOPB in DBV0005A. The former LD39020ADTPU18R land has 0.119515 mm between different nets and its central ground land is mandatory. ST's current ordering table lists the 1.8 V device in DFN4 and only the 3.0 V part in SOT-23. JLCPCB publishes 0.15 mm for different-net SMD lands. The selected stack candidate is JLCH06081HN1-1078. Fabricator acceptance of the complete board and P1-001 measurements remain open. [ST DS9956 revision 6, tables 1 and 10 and figure 29](https://www.st.com/resource/en/datasheet/ld39020.pdf) · [JLCPCB manufacturing limits](https://jlcpcb.com/capabilities/pcb-capabilities) · [HDI stack review](../hdi016/PROCESS.md)

The five 1.10 × 0.60 mm lands use a 0.95 mm pitch, 2.60 mm between columns and 0.05 mm corner radii. The minimum copper gap is 0.35 mm. The 0.07 mm mask expansion leaves a nominal 0.21 mm web. These dimensions clear JLC's quoted 0.25 × 0.25 mm minimum standard SMD pad and 0.13 mm black-mask pad spacing at 1 oz. The footprint uses TI's full-size example paste apertures. The courtyard is a design allowance of 4.20 × 3.60 mm. The maximum package height is 1.45 mm. The partial front-side placement accommodates the four-component AON circuit. Full frame clearance, stencil, assembled mass and energy per flight require review. [TI drawing DBV0005A, 4214839/K](https://www.ti.com/lit/ds/symlink/lp5907.pdf#page=38) · [TI orderable device](https://www.ti.com/product/LP5907/part-details/LP5907MFX-1.8%2FNOPB)

## Electrical review

| Design check | Result and remaining measurement |
| --- | --- |
| Pin mapping | Pin 1 receives AI_PRIMARY_VIN, 2 is GND, 3 is AI_AON_EN, 4 is deliberately unconnected and 5 supplies U1301 E4/A1. R1701 (100 kΩ) and the IC's internal 1 MΩ hold EN low. Guaranteed logic levels are ≤0.4 V and ≥1.2 V. Physical sequencing authority remains open. |
| Supply and load | Recommended VIN is 2.2–5.5 V. The ±2% DC bound (1.764–1.836 V) applies at 2.8–5.5 V and 1–250 mA. For comparison the existing 2.8 V battery / 475 mA / 365 mΩ illustration yields 2.627 V at the reservoir. Record low-line, light-load and switching transients. DBV dropout is at most 250 mV at 250 mA under TI's test definition. The 10 mA N6 OTP example would dissipate 24 mW at 4.2 V plus regulator bias. |
| Bias and sequence | Typical enabled no-load IQ is 12 µA (25 µA maximum), disabled 0.2 µA (1 µA maximum). At 25 °C TI specifies 80 µs typical, 150 µs maximum from EN high to 95% output. With 230 Ω typical discharge and 1.2 µF nominal, the unloaded RC estimate from 1.8 to 0.6 V is 303 µs. Verify N6 POR/PDR crossing order, 250 µs relative timing and the 50 mV AON-over-VDD ceiling through startup, shutdown and brownout. VIN collapse must keep VOUT below min(VIN + 0.3 V, 6 V). Reverse isolation is unqualified. |
| Capacitors | C1701/C1702 are nominal 1 µF X7R. Check effective input and output above 0.7 µF over bias, ageing and temperature, ≤10 µF total output and 5–500 mΩ ESR. Verify layout inductance, load step, noise and voltage at the BGA. |

Electrical values come from TI tables 4-2 and §§5.1–5.6. ST gives the load-step and noise limits separately from its primary rail crossing requirements. [TI LP5907](https://www.ti.com/lit/ds/symlink/lp5907.pdf#page=3) · [ST AN6000, table 8](https://www.st.com/content/st_com/en/technical-documents/an6000-how-to-build-the-discrete-power-supply-for-stm32n6-mcus-stmicroelectronics_asset/chunk-004-topic-an6000-vrmspecificationforvdaa1v8aonpowerdomain.html) · [ST AN5967 revision 7, §3.5](https://www.st.com/resource/en/application_note/an5967-getting-started-with-hardware-development-for-stm32n6-mcus-stmicroelectronics.pdf#page=8) · [Murata part model](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM188R71A105KA61%22%5D)

## CAD verification

The clock and four-microvia HDI studies have zero native copper errors under their existing rules. The 0.20 mm default remains in force at U1701. Moving its VIN land 0.20 mm toward GND in a temporary copy makes native DRC report that pair. The HDI board remains an incomplete routing study with 404 opens and 217 schematic-parity findings at this revision. Run the local rule regression in an empty output directory.

```sh
python3 integrated/revb0/aon013/generate_aon.py
python3 hardware/assemble_rev_b0.py
python3 hardware/route_rev_b0_clock.py
python3 hardware/route_rev_b0_hdi.py
python3 integrated/revb0/aon013/test_aon.py
python3 validation/test_aon_integration.py
python3 integrated/revb0/hdi016/compare_rules.py /tmp/aon016-drc
```
