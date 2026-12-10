<div align="center">

# the1darkj // WHOOP AIO

**Compact FPV flight controller • 1S Li-ion • Rev B0**

![Status](https://img.shields.io/badge/status-engineering%20prototype-orange)
![CAD](https://img.shields.io/badge/CAD-KiCad-blue)
![Target](https://img.shields.io/badge/target-40×40%20mm-555)

</div>

> [!WARNING]
> Engineering development only. Not fabrication-ready, flight-tested or approved for assembly. Source migration is pending.

## Design objectives

An integrated lightweight flight controller for indoor FPV, with independent pilot control and video, efficient power delivery and optional companion processing.

| Subsystem | Design target |
|---|---|
| Flight controller | AT32F435 / Betaflight |
| Motor control | Four 1S ESC channels; Bluejay candidates |
| Receiver | UART ExpressLRS |
| GNSS | MIA-M10Q |
| Companion | STM32N657 |
| Vision | Shared analogue camera with independent pilot video |
| Downward sensing | PMW3901 and ToF |

## Architecture

```mermaid
flowchart LR
 B[1S battery] --> F[Flight controller]
 B --> E[ESCs]
 B --> R[ELRS]
 B --> V[Pilot video]
 B --> P[Protected AI power]
 R --> F
 F --> E
 P --> A[AI companion]
 V -. camera signal .-> A
 A -. isolated interface .-> F
```

## Rev B0 release gates

- [ ] Complete electrical integration and verified component footprints
- [ ] Full PCB placement and routing
- [ ] Native KiCad ERC and DRC
- [ ] Reproducible target firmware builds
- [ ] Validated BOM, assembly and manufacturing files
- [ ] Independent pre-fabrication review
- [ ] Four-board engineering prototype batch and physical testing

The 40 × 40 mm envelope, assembled mass and endurance are design targets, not demonstrated results.

## Development

The intended workflow is scoped feature branches, reviewed integration changes and owner-approved main releases. Historical engineering branches must be audited before public import. No manufacturing outputs are approved.

Third-party firmware and reference designs retain their respective licences and attribution. The repository's existing licence does not override those terms.
