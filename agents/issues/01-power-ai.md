# [AIO:Power] STM32N6 rails, model memory and shared CVBS camera
**Role:** Power/AI agent. **Base:** `integration`. **Owner:** unassigned until connected coding agent is configured.

Deliver pin-level STM32N657 power and reset schematic (including core/SRAM/NPU supplies and manufacturer-required sequencing), qualified quad-SPI model memory, buffer+decoder that cannot disrupt analogue FPV on AI failure, power-state firmware and test evidence. Complete the electrical and package/footprint review, or leave a draft PR with explicit blockers. Update mass/power budget, verify low-voltage Li-ion inputs. No claims of production until native ERC and powered bench tests.

Read `agents/01-power-ai.md`; preserve 1S and single shared camera.
