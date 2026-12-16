# Work on the1DarkJ Nuron AIO Whoop

The [public repository](https://github.com/jamesoneill/the1darkj-aio-flightcontroller) contains the engineering draft. Use the existing repository and retain Git history for regression tests.

```bash
git clone --recurse-submodules --branch integration https://github.com/jamesoneill/the1darkj-aio-flightcontroller.git
cd the1darkj-aio-flightcontroller
git fsck --full
python3 rf/verify_reference.py
```

If you already have a shallow checkout, run `git fetch --unshallow` first. To populate an empty RF reference directory, run `git submodule update --init`.

Read [AGENTS.md](../AGENTS.md), [the workstreams](WORKSTREAMS.md) and the relevant [role](../agents/). Create a scoped branch from the current `integration` head and submit the change back to `integration`. Include reproducible test evidence and obtain independent review. Keep main changes owner-controlled. No merge authorises fabrication.

The [root guide](../README.md) lists dependencies. See the [import verification](../validation/import-038/) for native KiCad commands and open errors. The old bootstrap script targets an empty private repository and is unnecessary here.
