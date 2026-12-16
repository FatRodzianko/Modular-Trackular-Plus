# Planted bugs

Throwaway builds with one known bug each, to show the rigs' power-on checks catch what they are for. None of
this goes into a firmware: `build_plants.sh` copies `mtPlant.cpp` into a fresh tree outside the worktree and
builds there.

| Plant | The bug | The check that must fail |
|---|---|---|
| `sdram_ctor` | A global in SDRAM with a default member value that isn't a constant, so the compiler gives it a static constructor. Arp Fill 1.0's first image had one and showed a white screen on the unit | `test_power_on.py`: SDRAM written before `main` set it up |
| `sdram_data` | An initialised global in SDRAM (`__DATA(EXTERNAL_RAM)`): `ResetISR`'s data copy writes it | the same |
| `sdram_bss` | A zeroed global in SDRAM (`__BSS(EXTERNAL_RAM)`): `ResetISR`'s bss zeroing writes it | the same |
| `junk_count` | An SDRAM table's count used as a loop bound before its owner sets it | `boot_rig.py`: with junk in RAM the loop writes far past the table; with zeros (`MT_JUNK_SEED=none`) it passes |
| `junk_flag` | A word in DTCM's `.noinit` read once before it is written. Only one main loop's length changes | `test_junk_diff.py`: two seeds give different main-loop instruction counts |
| `stack` | 48 nested calls with 256-byte frames in the main loop | `boot_rig.py`: the stack's high mark is over the 12,288-byte ceiling |

Each plant's code runs once, from `TrackerImpl::update` right after `mods::update()`. The SDRAM ones are
caught before that, during the start.

## Running them

1. In WSL, build the images. They go to `build/emu/plant_<name>.axf`:

   ```
   sed 's/\r$//' tools/emu/plants/build_plants.sh > /tmp/build_plants.sh
   MT_WT=<this worktree, as /mnt/c/...> bash /tmp/build_plants.sh --jobs 2
   ```

   The CR strip is needed because a Windows checkout has CRLF `.sh` files.

2. On Windows, with the Python that has Unicorn:

   ```
   python tools/emu/plants/run_plants.py --project <source project> --controls
   ```

   `--project` is the source project that `run_tests.py --project` takes. `junk_flag` needs it, and the held
   project is made from it. `--controls` also runs `junk_count` with zeros and `junk_flag` with the same seed
   twice. Both must pass, which shows it's the junk that fails them.

A plant that passes its check fails the script: the check no longer catches what it is for. Run them after
changing `machine.py`'s power-on mode, the junk, the stack reading or `test_junk_diff.py`.
