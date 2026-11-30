# Master FX Plugin SDK (`.ptmfx`)

Effects for the three master slots of the **Polyend Tracker**, **Polyend Tracker+** and **Polyend Tracker Mini**: the reverb, the delay and the limiter (the dynamics slot). Each slot plays CE's own effect (Stock) or one plugin made for it, from `/System/MasterFX/` on the card.

| Path | What it is |
| :--- | :--- |
| `include/ptmfx.h` | The format, the host table, CE's knobs per slot and the macros a plugin uses. The firmware builds with this same file. |
| `ptmfx_builder.py` | Builds a plugin from C or C++ sources and refuses one that breaks the rules. |
| `ptmfx_support.c` | `memset`, `memcpy` and `memmove`, linked into every plugin. |
| `examples/` | Room (a small float reverb using both of the reverb slot's memory areas) and Ducker (a sidechain ducker for the dynamics slot that can duck chosen tracks). |
| `pack/` | Freeverb, Plate, Spring, Shimmer, "Gated", Reverse, Tape, BBD, Glue and Compressor. `pack.cpp` builds the eight reverbs and delays, one `-DFX_*` each. |

From the repository's top:

```bash
make ptmfx
```

builds the pack into `master-fx-sdk/build/System/MasterFX/` and the examples into `master-fx-sdk/build/examples/`. One plugin:

```bash
python master-fx-sdk/ptmfx_builder.py master-fx-sdk/examples/room.c -o Room.ptmfx --toolchain <prefix>
```

The guide is [`docs/master_fx_sdk.md`](../docs/master_fx_sdk.md); the user guide is [`docs/master_fx.md`](../docs/master_fx.md).
