# Synth FX Plugin SDK (`.ptsfx`)

Real-time effects for the synth parts of the **Polyend Tracker+** and **Polyend Tracker Mini**: each synth part has two slots, FX1 and FX2, and each runs one plugin from `/System/SynthFX/` on the card.

| Path | What it is |
| :--- | :--- |
| `include/ptsfx.h` | The format, the host table and the macros a plugin uses. The firmware builds with this same file. |
| `ptsfx_builder.py` | Builds a plugin from C or C++ sources and refuses one that breaks the rules. |
| `ptsfx_support.c` | `memset`, `memcpy` and `memmove`, linked into every plugin. |
| `examples/` | Tremolo (the smallest useful plugin) and Delay (a 64 KB state that widens a mono part). |
| `pack/` | Bit Crusher, Chorus, Distortion, Flanger, Overdrive and Phaser. |

From the repository's top:

```bash
make ptsfx
```

builds the pack into `synth-fx-sdk/build/System/SynthFX/` and the examples into `synth-fx-sdk/build/examples/`. One plugin:

```bash
python synth-fx-sdk/ptsfx_builder.py synth-fx-sdk/examples/tremolo.c -o Tremolo.ptsfx --toolchain <prefix>
```

The guide is [`docs/synth_fx_sdk.md`](../docs/synth_fx_sdk.md); the user guide is [`docs/synth_fx.md`](../docs/synth_fx.md).
