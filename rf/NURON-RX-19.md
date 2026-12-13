# the1DarkJ Nuron AIO Whoop · receiver build replay

13 December 2026 · [Issue 19](https://github.com/jamesoneill/the1darkj-aio-flightcontroller/issues/19) · Rev B0 draft

This probe compiles an upstream ExpressLRS 4.1.0 receiver application against the selected AnyLeaf hardware profile. It checks source and native XML endpoints, 13 GPIO assignments, regulator and RF paths, the ELF and the complete temporary configuration. It deletes the temporary checkout and image after reporting hashes. No flashing, credentials, airframe PA calibration or RF authority. No change to components, mass or energy budget.

## What the comparison means

The upstream [build flags](https://github.com/ExpressLRS/ExpressLRS/blob/a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6/src/python/build_flags.py) choose a random flash discriminator. Two otherwise identical builds can therefore have different configured hashes. For this **offline test fixture only**, the probe checks the unmodified application's default option types and values and derives a repeatable discriminator from the pinned ELRS and profile commits. The temporary upstream [formatter](https://github.com/ExpressLRS/ExpressLRS/blob/a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6/src/python/UnifiedConfiguration.py) consumes the sorted options. The probe verifies that all application bytes survive and accounts for the four metadata slots and 23-byte legacy trailer. It leaves upstream source unchanged. Do not reuse this discriminator for a real receiver or assume it explains every historical image difference.

U1003 has only a generic ESP8285 identity. The matching PlatformIO board definition uses DOUT and a 1 MiB layout, with the [ELRS filesystem boundary](https://github.com/ExpressLRS/ExpressLRS/blob/a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6/src/elrs.flash.1m.ld) at offset 0xF3000. This does not select or qualify an exact silicon variant. Flash compatibility, sourcing, antenna impedance, coexistence, emissions, receiver calibration and pilot failsafe under real faults remain open. RF and GNSS require independent review.

## Reproduce

Use trusted local tools and repositories. The build runs third-party source and PlatformIO packages. The package version checks after compilation cannot establish dependency integrity beforehand. Use a disposable Linux environment without secrets or connected devices. The observed host used Python 3.12, KiCad 10.0.8, PlatformIO 6.1.18 and the packages in build019-requirements.txt. Initial tool and library installation needs network access. Run from a clean repository root.

```sh
set -eu
work=$(mktemp -d)
python3 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install -r rf/build019-requirements.txt
git clone --branch 4.1.0 https://github.com/ExpressLRS/ExpressLRS.git "$work/elrs"
git clone https://github.com/ExpressLRS/targets.git "$work/profiles"
git -C "$work/profiles" checkout --detach c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1
kicad-cli sch export netlist --format kicadxml -o "$work/native.xml" hardware/rev-b0/the1darkj-whoop-aio.kicad_sch
python3 -B validation/test_rf019_replay.py -v
"$py" -B rf/target019.py "$work/profiles" "$work/elrs" "$work/native.xml" > "$work/actual.json"
cmp rf/target019.lock.json "$work/actual.json"
for n in 1 2
do
    "$py" -B rf/build019.py "$work/profiles" "$work/elrs" "$work/native.xml" "$work/core" > "$work/run$n.json" 2> "$work/run$n.log"
done
cmp "$work/run1.json" "$work/run2.json"
cat "$work/run1.json"
```

A fresh XML export changes its timestamp and may include different paths. Use one XML file for both runs. Unexpected defaults, a mismatched target or an unexpected trailer must stop the comparison. Native ERC, placement, routing and RF measurements are separate checks.

The build probe uses the project licence. The external [ExpressLRS](https://github.com/ExpressLRS/ExpressLRS/blob/a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6/LICENSE) and [target profiles](https://github.com/ExpressLRS/targets/blob/c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1/LICENSE) retain their upstream GPL licences. Keep the [AnyLeaf hardware notice](LICENSE-AnyLeaf.txt).
