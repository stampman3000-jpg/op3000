# OP3000 v1.0.3

## What's new

- **Noise plays consistently.** OPM Noise replaces operator 4 on every OPM voice, including the OPM layer in HYBRID mode. The random LFO and OPM noise each have their own random sequence.
- **PSG Noise fades during the note.** Low notes start with a shorter noise transient. PSG Time controls how long the noise takes to fade, and still controls the key-up tail for the square, sub and pulse waves.
- **Envelope knobs turn the usual way.** Turn Attack, Decay or Release up for a longer stage. Turn Sustain up for a louder sustain level. This applies to the touch controls and Screen Mode Q-Links on both operator pages.
- **Clearer routing.** Mint outlines mark modulators, solid coral marks carriers, and arrows lead to the output. The amber loop shows where operator 1 feeds back into itself.

## Known limitation

- **Coarse only works on the OPM chip.** The operator Coarse control (the YM2151 DT2 ratio) changes the sound in `OPM 2151` mode and in the OPM half of `HYBRID` mode. It does nothing in `OPN2 2612` mode, on the OPN2 half of a hybrid blend, or on the PSG sub-oscillator. This is unchanged from earlier versions.

## Presets and projects

The 32 factory programs keep their settings. Existing presets and automation retain the original operator envelopes. Noise patches such as Arcade Noise Perc now play the corrected noise sound. [Before and after renders](audit-2026-12.md#v103-noise-results)

## Local packages

- `op3000-1.0.3-mpc.zip` contains ARMv7 and AArch64 for MPC OS 3.10.1+.
- `OP3000-1.0.3-mpc-armv7.zip` is the 32-bit portable catalogue package.
- `OP3000-1.0.3-mpc-aarch64.zip` is the 64-bit portable catalogue package.

## Build details

The release build uses Akai's SDK at `febd2ca5bd9eb16c4a412837196e145566bc981b` and the Open MPC packaging tools at `ae79864450f820d5af8d365cce976b0a6c7fdfb6`. Place a copy of the OP3000 source tree at `op3000/` inside the SDK checkout so Docker's SDK mount includes `bridge/` and `dsp/`. Run these commands from the SDK checkout with Pillow installed. Set `OPEN_MPC` to the absolute path of the pinned Open MPC checkout.

```sh
python3 op3000/tools/gen_ui_assets.py
python3 op3000/tools/gen_skins.py
python3 tools/build.py op3000/plugins/op_arcade --target all --toolchain docker
python3 tools/package.py op3000/plugins/op_arcade --out op3000/dist
(cd op3000 && MPC_SDK=.. bash tools/run_tests.sh)
(cd op3000 && python3 tools/ci_release_check.py --repo stampman3000-jpg/op3000 --license MIT plugins/op_arcade)
```

The SDK's Docker toolchain uses `-march=armv7-a -mfpu=neon-vfpv4 -mfloat-abi=hard` for ARMv7 and `-march=armv8-a` for AArch64, with static C++ and GCC runtimes. [SDK build flags](https://github.com/inmusic-software/mpc-plugin-builder-sdk/blob/febd2ca5bd9eb16c4a412837196e145566bc981b/docs/building.md#toolchain-gnu-cross-compilers)
