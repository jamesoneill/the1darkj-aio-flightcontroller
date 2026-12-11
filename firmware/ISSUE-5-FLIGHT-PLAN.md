# Issue 5: flight and sensing completion plan

Date: 11 December 2026. Issue: [#5](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/5). Baseline: `integration` at `532f879f7d58da1a831ba4c8ba548c7789764eaf`.

**Rev B0 remains unfinished engineering prototype source. No Betaflight target binary, motor-free target image, sensor acquisition firmware or flight qualification is delivered by this change. Fabrication and production remain blocked.**

## Implemented in this workstream

The new stateful advisory receiver combines the previously separate CRC/decode, safety and replay checks. Its polling API expires advice during UART silence and revokes it immediately when any safety predicate fails. Rejected advice is zeroed. Invalid frames, timeout and safety recovery cannot erase replay history or reactivate cached advice. These are host-tested software properties; no motor-control path has been added.

The resource checker compares a fresh native Rev B0 schematic netlist against the existing provisional FC pin allocation and resource fragment. It detects changed MCU pins, UART direction swaps, motor resource drift, missing/duplicate assignments, wrong timer occurrences and DMA collisions. Its JSON explicitly reports that target firmware is not built and fabrication is not released. Sixteen mutation tests exercise these failure cases under normal validation discovery.

Coordinated scope exception: `validation/test_fc_resources.py` belongs to this issue's feature tests; the independent validation lane was notified before creation. No schematic, PCB, release gate, supplier rating or manufacturing permission was changed.

## Current resource evidence

A fresh KiCad 10.0.8 XML export loaded the current consolidated root. The check passed for **49 MCU package pins, 33 resource definitions, four motor timer entries and distinct allocated DMA options 0–9 and 11**. This is consistency evidence, not a native ERC pass or a firmware compile.

The original resource fragment remains a fragment. It deliberately omits registered board/manufacturer identity, physical gyro alignment, calibration and acquisition drivers. The AT32 backend was re-read at the existing pinned Betaflight revision `f788303e009a5d3b5f151345db622bd756b0b7e0`:

| Function | Existing allocation | Primary source rechecked |
|---|---|---|
| Motor 1 / Motor 2 | PB6 TMR4_CH1 / PB7 TMR4_CH2; first pin occurrence | [AT32 timer table](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/timer_at32f43x.c) |
| Motor 3 / Motor 4 | PA3 TMR2_CH4 first occurrence / PB1 TMR3_CH4 second occurrence | Same timer table |
| ELRS FC TX/RX | USART1 PA9 / PA10 | [AT32 UART table](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/serial_uart_at32f43x.c) |
| GNSS FC TX/RX | USART2 PA2 MUX7 / PB0 MUX6 | Same UART table |
| AI FC TX/RX | USART3 PB10 / PB11 MUX7 | Same UART table |
| VTX control | UART7 TX PB4 MUX8, IRQ-driven proposal | Same UART table |
| DMA selection | DMAMUX; options 0–6 DMA1 CH1–7, 7–13 DMA2 CH1–7 | [AT32 DMA request map](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/dma_reqmap_mcu.c) |
| DShot burst mode | Not supported by this pinned target; no burst-mode claim | [AT32F435G target](https://github.com/betaflight/betaflight/blob/f788303e009a5d3b5f151345db622bd756b0b7e0/src/platform/AT32/target/AT32F435G/target.h) |

Manufacturer pin/package evidence remains [Artery AT32F435/437 datasheet V2.30](https://www.arterychip.com/download/DS/DS_AT32F435_437_V2.30_EN.pdf), recorded with the original allocation in [source register](../rev-a5-source/flight/source-register.md). This change makes no new electrical rating or package qualification claim. The [upstream config guide](https://github.com/betaflight/config/blob/master/README.md) requires MCU, board and manufacturer identification for a real config; it does not convert this fragment into a supported target.

PB0 was also checked independently against the manufacturer [reference manual V2.09](https://www.arterychip.com/download/RM/RM_AT32F435_437_V2.09_EN.pdf), Table 6-2, page 131: its MUX6 entry is USART2_RX. The directly inspectable older [datasheet V2.12](https://atkap.arterytek.com/download/DS/DS_AT32F435_437_V2.12_EN.pdf), Table 8, page 37, identifies PB0 as QFN48 pin 18 and lists USART2_RX. These independent primary sources agree with the pinned upstream driver; this check does not require a schematic remap.

## Validation performed

| Check | Result and limit |
|---|---|
| MSVC 19.44 C11, `/W4 /WX /O2`, `ai_link.c` + `test_ai_link.c` | Passed original protocol checks and new stateful receive/poll cases, including all seven safety-loss transitions, sequence/timestamp wrap, expiry, rejection clearing and no revival |
| Same compiler, `ai_link.c` + `test_ai_link_fuzz.c` | Passed 100,000 deterministic wire-frame mutations and seven safety predicates |
| Python 3.11.5 `unittest` resource mutations | 16 passed |
| Native KiCad 10.0.8 netlist export + resource checker | Passed consistency checks; no electrical acceptance implied |
| GCC sanitizer regression | Not executed locally: GCC/WSL unavailable; existing Linux CI compiles the expanded `test_ai_link.c` and fuzz test through `validation/run_a7.py` |
| Real target compilation, flashing and physical validation | Not performed |

Reproduce the platform-independent checks from the repository root:

```bash
kicad-cli sch export netlist --format kicadxml -o /tmp/b0-flight-netlist.xml hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 firmware/check_fc_resources.py --netlist /tmp/b0-flight-netlist.xml
python3 -m unittest discover -s validation -p test_fc_resources.py -v
gcc -std=c11 -O1 -Wall -Wextra -Werror -pedantic -fsanitize=undefined firmware/ai_link.c firmware/test_ai_link.c -o /tmp/aio-ai-link-test
/tmp/aio-ai-link-test
gcc -std=c11 -O1 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined firmware/ai_link.c firmware/test_ai_link_fuzz.c -o /tmp/aio-ai-link-fuzz
/tmp/aio-ai-link-fuzz
```

The exact successful Windows host C commands, after entering a Visual Studio developer command prompt and the repository root, were:

```bat
cl /nologo /std:c11 /W4 /WX /O2 firmware\ai_link.c firmware\test_ai_link.c /Fe:C:\Users\ginge\AppData\Local\Temp\aio-ai-link-test.exe /Fo:C:\Users\ginge\AppData\Local\Temp\
C:\Users\ginge\AppData\Local\Temp\aio-ai-link-test.exe
cl /nologo /std:c11 /W4 /WX /O2 firmware\ai_link.c firmware\test_ai_link_fuzz.c /Fe:C:\Users\ginge\AppData\Local\Temp\aio-ai-link-fuzz.exe /Fo:C:\Users\ginge\AppData\Local\Temp\
C:\Users\ginge\AppData\Local\Temp\aio-ai-link-fuzz.exe
```

These MSVC runs used no sanitizers and are not replacements for the GCC sanitizer CI checks. The helper's hard bounds remain unvalidated proposals, not demonstrated flight-control limits.

Independent software review found no high safety blocker in the receiver under its documented clock/poll contract. The reviewer identified a resource-parser bypass through legal `# define` whitespace; this was corrected along with C backslash-newline normalization before comment stripping. Three added mutations cover spaced and split duplicate overrides and continued line comments. Review did not qualify hardware or a target build.

## Remaining milestones and acceptance evidence

| Milestone | Concrete work | Acceptance evidence / dependency |
|---|---|---|
| Freeze FC electrical allocation | Resolve whole-board power/IO faults, qualify HSE crystal and voltage thresholds, confirm USB detect policy, SWD/JTAG reuse and sensor bus levels | Fresh whole-board ERC; manufacturer-backed pin/rail review; independent review |
| Real motor-free Betaflight build | Add a complete board config against a pinned upstream revision; set physically verified gyro orientation and calibrated ADC defaults; preserve manual receiver/failsafe path | Reproducible Arm toolchain and upstream hashes, successful `.elf`/`.hex` build log and binary SHA256; do not flash this fragment |
| PMW3901 acquisition | Implement bounded SPI transactions, reset/startup handling, motion/quality sampling, timestamps and recovery without starving gyro/DShot/CRSF | Driver tests against documented transactions and later logic-analyzer timing on first article |
| VL53L1X acquisition | Implement external-2.8V-pull-up I2C, XSHUT startup/address assignment, range validity and timestamps; optional front head stays optional | Manufacturer API/driver provenance; mocked error cases; later first-article sensor measurements |
| Flight estimator integration | Integrate synchronized range, flow and gyro in the actual target; qualify axes, optics, height, surface and lighting limits | Recorded samples, synthetic estimator tests, measured timing/quality; no automatic-hover claim from math alone |
| AI advisory integration | Add nonblocking UART framing, FC clock-domain conversion, explicit pilot session management, authority limits and an immediate manual handover path | Target-level reject/timeout/failsafe tests; bounded scheduling; AI on/off/hang physical tests. Host receiver alone is insufficient |
| Propeller-free first article | On P1-001 verify receiver, power, gyro, ADC, USB/SWD, four motor signal paths, pilot video and failsafe before control experiments | Linked physical measurements and independent review; no manufacturing or flight permission is granted here |

Unresolved risks include absent target code, shared SPI2 deadlines, IRQ-driven GPS/AI/VTX CPU budget, actual runtime DMA allocation, sensor calibration, and companion/FC clock synchronization. Nominal timestamp rollover is tested; an unserviced receiver across a whole 32-bit wrap period is outside its contract. The future FC integration must poll each control loop and revoke the session on clock reset or such a scheduling gap.

## Mass, energy and release status

No component, schematic or layout change was made. Physical mass impact is zero for this source-only change; added MCU RAM/CPU usage has not been measured on the target. No endurance or power-saving claim is made. Purchasing hold, pre-fabrication gate and production gate remain closed. Issue #5 must remain open for target builds, acquisition integration and hardware evidence; the scoped software PR remains draft until independent review and Linux CI evidence are complete.