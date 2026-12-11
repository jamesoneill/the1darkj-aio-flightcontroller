# ELRS single-radio reference imported as a pinned Git submodule — not integrated

> Historical reference-import snapshot. Current Rev B0 schematic integration and outstanding qualification work are recorded in [issue #4 RF/GNSS status and plan](elrs-and-gps-integration.md). The actual adapted radio is SX1281; supply007 and RF006 are present in the consolidated B0 hierarchy. This original import-only note is not current release status.

This is a real, MIT-licensed full open-source KiCad RF schematic/PCB source, pinned to the last known AnyLeaf revision. Its presence **does not** qualify the proposed the1darkj 40×40 mm board for manufacture. The upstream complete standalone receiver is physically larger and the component values, RF front-end, available telemetry and antenna options need review for our 1S battery and local GPS/AI/VTX emissions.

To inspect after cloning: `git submodule update --init third_party/anyleaf-elrs`. Review `third_party/anyleaf-elrs/kicad files/single radio schematic.kicad_sch` and its matching layout; update only in a dedicated, separately checked integration copy. Do **not** connect the AIO's regulated 3.3V to the upstream input regulator without validating headroom and transient load.

## Required electrical transfer

- AIO radio is **always-on** and must NOT share the switchable AI power rail.
- Flight controller USART1 uses `FC_ELRS_RX` for receiver TX and `FC_ELRS_TX` for receiver RX, CRSF protocol; exact direction must be independently verified after transfer.
- Radio-to-flight serial 3.3V signal levels, power startup and ground return need direct KiCad netlist/board verification.
- Rework the reference PCB antenna feed for the selected AIO stack-up with 50-ohm controlled impedance; RF matching and filtering must **not** be invented from arbitrary L/C values. RF keepout must account for 5.8 GHz video, motor phase copper and the GPS feed.
- The reference uses an ESP8285 + SX1280 + SE2431L. Evaluate whether its front-end is appropriate for the requested efficiency before selecting a final layout. Do not trade away minimum manual-control link reliability for estimated microamp savings.
- A tested ExpressLRS target and exact pin definitions must exist before first-article energisation.

## Status / source attribution

- Repository: https://github.com/AnyLeaf/elrs-hardware
- Pinned source commit: `7302cdf9603394e0e5582ab852437479b31553e1` (12 March 2023).
- MIT License, copyright 2023 AnyLeaf LLC. Preserve the upstream LICENSE in the submodule, and retain this attribution for any downstream design adaptation.
- Transceiver datasheet/reference network: Semtech SX1280 rev 3.2, section 15.1: https://media.digikey.com/pdf/Data%20Sheets/Semtech%20PDFs/SX1280-81_Rev3.2_Mar2020.pdf
- This branch: source import and machine-readable connection/validation contract **only**. The top-level `integrated/10-elrs-rf.kicad_sch` remains unimplemented, and this PR must not be described as finished RF work.
