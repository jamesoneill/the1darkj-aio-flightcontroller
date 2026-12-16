# Nuron Rev B0 · Camera clock, boot and rail study

13 December 2026 · Issue 15 · Analytical screen · Keep hardware unpowered

**Carry the Nexperia 74AUP1G125GW,125 and existing 10 kΩ R308 into electrical evaluation.** The earlier TI SN74LVC1G125DCKR fails the nominal enable edge calculation. The Nexperia part improves this margin and explicitly supports a floating data input when disabled. PF5 can still hold the gate on through an AUX failure. No passive pull-up can override a low-impedance sink. Block electrical acceptance until the gate, strap and cross-domain behaviour are demonstrated.

## Reproduction

Run in the folder containing these scripts. Replace the absolute checkout example with the actual review path. Python 3.10 or later has all dependencies.

```sh
checkout=/path/to/nuron-review
python3 -B test_clock_power.py -v
python3 -B clock_power.py --pinmap "$checkout/integrated/revb0/13-ai-n657-pinmap.csv" > result.json
```

The report checks 142 unique ball names, 17 specific camera assignments and six supply connections against the selected CSV. The AF numbers are requirements from the datasheet. The CSV itself names the DCMIPP role. No device registers or firmware are read. The script compares fixed component scenarios. Separately establish R307, R308, R309, U304 population, pin roles and net connections in the native XML. Conditional results never imply that the PCB meets the assumptions.

## R308 and U304

PF5 sinks OE to pass the decoder clock. When PF5 releases, R308 pulls OE up to MAIN. For a fixed sink current, let U = VMAIN − I × R and τ = R × C. Time to voltage V from zero is τ × ln(U/(U−V)). The slowest slope expressed in ns/V within the threshold band occurs at VIH and equals τ/(U−VIH). The average is the interval between the guaranteed low and high thresholds divided by the voltage span. The endpoint test is a conservative design screen within this band.

| Model | OE capacitance | Average | At VIH | Device limit | Time from zero to VIH |
|---|---:|---:|---:|---:|---:|
| TI nominal | 9 pF | 49.04 ns/V | 69.23 ns/V | 10 ns/V | 83.84 ns |
| Nexperia nominal | 5.9 pF | 32.88 ns/V | 45.38 ns/V | 200 ns/V | 54.96 ns |
| Nexperia stress with 10 pF extra | 15.9 pF | 112.96 ns/V | 170.49 ns/V | 200 ns/V | 182.89 ns |
| Nexperia stress with 15 pF extra | 20.9 pF | 148.48 ns/V | 224.10 ns/V | 200 ns/V | 240.41 ns |

Nominal uses 3.3 V, 10 kΩ, zero leakage, 5 pF typical GPIO and 4 pF typical TI or 0.9 pF typical Nexperia. Stress uses a 3.0 V rail, 10.1 kΩ, 5 µA MCU leakage plus 0.75 µA Nexperia or 5 µA TI. The 1% resistance increase, fixed sink and extra loads are sensitivity cases. No part tolerance, routed capacitance or constant current over this full swing is assured. The Nexperia stress screen allows **18.65 pF total**, leaving 12.75 pF beyond typical pin loads. The 15 pF extra case shows why the average alone is misleading. Check both actual edges, temperature, layout, crosstalk and the regulated ramp. PF5 active low draws about 0.33 mA from a 3.3 V ideal pull-up, about 1.09 mW. R309 adds about 0.54 mW at an ideal 50% duty cycle. These omit switching, DC offsets and all other loads.

### Inactive and fault states

| Supply and control state | What can be concluded |
|---|---|
| Healthy MAIN, AUX absent, OE solidly high | Nexperia explicitly allows a floating data input under input-disable. Its ≤1 µA additional-current test uses OE equal to VCC. A 10.1 kΩ pull-up and the 5.75 µA sink case give 58 mV below VCC. Logic-high margin remains, but that exact current condition is unproven. |
| MAIN active, AUX absent or decoder in reset, PF5 held low | U304 may propagate undefined input state. A commanded software release cannot ensure isolation during a stalled CPU. Require an independent inhibit or demonstrated hardware sequencing. |
| MAIN absent, AUX present | Nexperia specifies ±0.75 µA power-off leakage at VCC = 0 V in its stated input/output range. This does not cover direct D0–D7, synchronisation or status/control paths into the MCU. |
| Both supplies valid but misaligned | The independent extreme AUX 3.6 V and MAIN 3.0 V exceeds the MAIN-bank TT pin operating ceiling by 0.3 V at an AUX-high pull-up. This is a stress case. Establish actual tracking through startup and decay. |
| Partial rails, reset, watchdog or asymmetric decay | No stable-rail timing can be credited. Check protection paths, PA6 sampling, VDDIO3 state, PF5 initial state and output disable with a stalled controller. |
| Both AI rails absent | The live analogue branch still depends on U302 off-state behaviour. Verify pilot continuity and prevent backfeed. |

R309 biases U304's output only. It cannot set the unpowered decoder's SCLK node. Do not assume any extra resistor was fitted. If AUX can disappear during an enabled interval, independently resolve that failure state before relying on the candidate. On U302, R307 at 100 kΩ supplies only 8.5 µA at a 1.45 V OE threshold with a 2.3 V local rail. Compare 18.5 µA at 3.3 V. A 5 µA switch input plus 5 µA possible MCU load could exceed the first budget, depending on actual bias. TI specifies its high leakage at certain logic voltages and an internal pull-down. Avoid adding that pull-down twice. These numbers expose a margin question without establishing an actual fault.

## PA6 and reception timing

After release, PA6 must discharge through R309. With VMAIN = 3 V, the ST low threshold used here is 0.4 × VMAIN − 0.27 = 0.93 V. With 10.1 kΩ to ground, estimated 5.75 µA total sourcing leakage, 15 pF load and no internal pull, discharge takes 184.24 ns from 3.0 V. Combining the 182.89 ns OE estimate with the vendor's 7.4 ns disable example gives **374.54 ns** to a conditional low. This is neither a guaranteed worst case nor a proposed reset delay. The model also tests 5 pF and 30 pF. Actual boot sampling time, waveform and the state of internal pulls remain unknown.

TVP data changes around falling SCLK. The 13.4 ns minimum high and low plateaus are conservative lower bounds on the corresponding half-amplitude crossing intervals. Using the TVP's 8 ns maximum output delay and 2 ns minimum hold with the 2 ns setup and 3 ns hold reference from ST gives these screening margins. Subtract the magnitude of relative clock/data skew from each entry.

| Nexperia Y load | Propagation range | Falling-edge old-data hold | Opposite-edge setup | Opposite-edge hold |
|---|---:|---:|---:|---:|
| 5 pF | 1.2–4.4 ns | −5.4 ns | 4.6 ns | 8.0 ns |
| 15 pF | 1.8–6.1 ns | −7.1 ns | 5.2 ns | 6.3 ns |
| 30 pF | 2.5–8.3 ns | −9.3 ns | 5.9 ns | 4.1 ns |

For example, opposite-edge setup uses 13.4 + minimum buffer delay − 8 − 2. Hold uses 13.4 + 2 − maximum delay − 3. A negative margin means the bounds cannot prove capture. **Evaluate rising-edge capture first.** Actual TVP timing assumes a 15 pF load. Its maximum edge time is 5 ns. Nexperia's delay test uses ≤3 ns input transitions. OE release is slower again. Nexperia's delay and disable numbers therefore serve as reference scenarios. ST characterises falling-edge, 16-bit, primary advanced GPIO, 30 pF conditions. The draft uses eight bits and mixed pins. Check the actual data/clock phase, duty, edge limits and receiver timing before enabling the target. The decoder SCLK DC ratio screen across 3.0–3.6 V leaves minimum 0.108 V low and 0.400 V high input margin on AUP before noise and ground shift. Verify the decoder DC conditions at actual voltage and load.

### Pin ownership

PA6 is PIXCLK AF9 and the default BOOT1 pad. PA9, PA10, PC8, PC9, PB0, PB6 and PB7 carry D0–D4 and D6–D7 on AF9. PN9 carries D5 on **AF10**. PC8 and PC9 use VDDIO4 on MAIN. PN9 uses VDDIO3 on AUX. The other reviewed pins use VDD on MAIN. Of the selected bus pins, PB6 and PB7 appear on ST's primary DCMIPP list. Keep the TT_a analogue switches open. The ROM's serial NOR mapping uses PN6/1/2/3. HyperFlash also uses PN9 as AF9 IO5. Avoid the latter conflict and verify the genuine boot configuration, including watchdog entry and flash supply reset. The present study grants no fuse programming or live test approval.

## Primary sources

- [Nexperia 74AUP1G125 Rev 11](https://assets.nexperia.com/documents/data-sheet/74AUP1G125.pdf), pp. 1, 3–11. Sections 1 and 2, Tables 3–4 and 6–9 cover pin roles, input disable, voltage, leakage and load-dependent timing.
- [TI SN74LVC1G125 SCES223U](https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf), pp. 5–6 and 10. Sections 5.3, 5.5, 5.6 and 7.3.3 cover input slew, capacitance, timing and inactive inputs.
- [TI TVP5150AM1 SLES209E](https://www.ti.com/lit/ds/symlink/tvp5150am1.pdf), pp. 24–26, 33, 74–76. Sections 3.18–3.19, 3.21.4, 4.2, 4.5, 4.7 and Figure 4-1 cover reset uncertainty, high impedance, IO levels, data timing and clock polarity.
- [ST DS14791 Rev 11](https://www.st.com/resource/en/datasheet/stm32n657x0.pdf), pp. 89–134, 139–142, 171–172 and 218. Tables 18–22, 25, 66, 67 and 109 cover supply banks, alternate functions and timing. [ST UM3234 Rev 6](https://www.st.com/resource/en/user_manual/um3234-how-to-proceed-with-boot-rom-on-stm32n6-mcus-stmicroelectronics.pdf), pp. 10–11 and 29, distinguishes BOOT1 and XSPI configurations.
- [TI TMUX1072 SCDS382C](https://www.ti.com/lit/ds/symlink/tmux1072.pdf), p. 6, §6.5. High-state OE leakage is specified at 1.8 V and VCC.
