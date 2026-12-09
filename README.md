# OP3000 — Dual-Chip FM Arcade Synthesizer for Akai MPC

[![MPC Plugins](https://mpcplugins.github.io/badge/op3000.svg)](https://thediskking.com/plugins/op3000/)
[![CI](https://github.com/stampman3000-jpg/op3000/actions/workflows/ci.yml/badge.svg)](https://github.com/stampman3000-jpg/op3000/actions/workflows/ci.yml)

![OP3000](screenshots/op3000.png)

**OP3000** (`UID: OPAR`, vendor `Stampman3000`) is a standalone dual-chip 4-operator FM arcade synthesizer for Akai MPC OS 3.10.1+ (32-bit ARM32 Cortex-A17 & 64-bit ARM64), pairing **Yamaha YM2151 (OPM)** and **Yamaha YM2612 (OPN2)** style FM synthesis cores with an **SN76489-style PSG sub-chip**, per-voice hybrid analog filter, Mega Drive Model 1 warm filter stage, 1980s stereo BBD chorus, and tempo-synced ping-pong stereo delay.

Licensed under the **MIT License** — see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).

## What's new in 1.0.4

- **Expansion preset banks (`bridge/OpArcadeBankLoader.h`):** Drop `.json` expansion packs into `<drive>/MPC Documents/OP3000 Banks/` (persists across plugin updates) or `<plugin folder>/Content/banks/` to append extra presets after the 32 factory presets, grouped by category (`Bass:`, `Lead:`, `Pad:`, `Misc:`, etc.). Includes a post-chunk `effSetProgram` guard so MPC's Sounds browser does not overwrite loaded user or expansion patches.
- **Bit-exact CPU wins:** Precomputed 32-entry Yamaha EG rate tables, 7-entry `DT1` fine-detune ratio table, hoisted `opn2PitchScale`, and block-rate `HybridVoiceFilter` envelope/HPF coefficients with sub-block cutoff caching (zero sound change on the FM/filter core, ~12–52% faster on desktop benchmarks).
- **Finer low-bite FM Bite curve:** `FM Bite` now uses a symmetric S-curve around `0%` (`sign(x) * (0.35*|x| + 0.65*x²) * 34 TL`), giving smoother control in the low-bite zone while keeping `0%` and `±100%` endpoints unchanged.
- **Sounds-tab tile:** Includes `Plugin Skins/browser_images/soundsmode.png` for the MPC Sounds browser.

**Compatibility:** All `1.0.0`–`1.0.3` saved projects, automation lanes, UID (`OPAR`), parameter order, and the 32 factory preset slots remain compatible. Patches and projects with `FM Bite` at `0%` or `±100%` sound identical; patches using intermediate non-zero `FM Bite` values (such as `+5%..+28%`) sound slightly gentler under the new low-bite curve. See [CHANGELOG.md](CHANGELOG.md).

## Expansion Packs

To install an OP3000 expansion pack (`.json`):

1. Copy the pack `.json` file (or a folder of `.json` files) to **`MPC Documents/OP3000 Banks/`** on your MPC storage drive (SD card, internal drive, or NVMe). This folder sits outside the plugin directory so packs survive plugin upgrades. You can also place packs inside `<plugin folder>/Content/banks/`.
2. **Reload the plugin** (load a fresh OP3000 instance, reload the project, or restart `acvs`) after adding or editing pack files — OP3000 scans expansion folders once when an instance is created, never on the audio thread.
3. Expansion presets appear directly after the 32 factory presets, grouped by category (`Cat: Name`). Only free factory presets ship in the release zips.

## Highlights
- **Dual-Chip Yamaha FM Core (`dsp/YamahaSiliconFm.h`)**:
  - Uses Yamaha's exact 256-entry `logsinrom` and `exprom` lookup tables, 10-bit exponential envelope generator (`AR / D1R / D2R / SL / RR` + `SSG-EG` Loop/Alt/Inv), `(fb0 + fb1) >> (9 - fb)` feedback, all 8 FM algorithms (`0..7`), YM2151 `DT2` inharmonic coarse ratios + 17-bit LFSR noise, and YM2612 9-bit ladder DAC crossover grit.
  - **Three Hardware Modes**: `OPM 2151` (8 voices), `OPN2 2612` (6 voices), and **`HYBRID`** (dual-chip stacked 6 voices with `Chip Blend`, `OPN2 Oct`, and `OPN2 Detune`).
- **SN76489 PSG Sub-Chip + PCB Tone + 80s FX (`dsp/OpArcadeEngine.h`)**:
  - Selectable `Square / Sub -1 / Sub -2 / Pulse / LFSR Noise` sub-oscillator with dedicated decay envelope.
  - `PCB Tone` (`Crisp / MD1 Warm 3.4 kHz LP / Lo-Fi Grit`), 80s dual-BBD stereo chorus, and tempo-synced stereo ping-pong delay (`1/16 .. 1/2`).
- **Per-Voice Hybrid Analog Filter (`dsp/OpArcadeEngine.h` — Tab 4 `FILTER`)**:
  - Zero-delay-feedback TPT State-Variable Filter (`LP12 / LP24 / BP12 / HP12`) with warm OTA saturation in the resonance loop + pre-filter 12 dB/oct Butterworth **HPF Cutoff** (`20 Hz – 4.5 kHz`) + **OTA Drive**.
  - Dedicated per-voice **ADSR Filter Envelope** (`+/-5` octaves), Velocity sensitivity, Keytracking around C4, and LFO -> Cutoff modulation. Bypassed cleanly when wide open (`LP24 / 19 kHz / HPF Off`) so existing presets stay identical and dry FM paths run zero filter overhead.
- **32 Factory Arcade & Mega Drive Presets (`bridge/OpArcadePresets.h`)**:
  - *Outrun-ish Brass*, *Lately FM Bass*, *Streets Slap*, *CPS-1 Lead*, *Crystal Rhodes*, *Sonic DT2 Bell*, *Cyber Hybrid Stack*, *X68000 Strings*, *MD1 Choir Pad*, *SSG-EG Sci-Fi*, *FM Kick*, *Arcade Noise Perc*, and more.
- **1986 Arcade Cabinet & Curved-Glass VFD/CRT UI (`tools/gen_ui_assets.py`)**:
  - Four bottom tab keys (`OP3000`, `OP 1-2 / OP 3-4`, `HYBRID / MOD/AM`, `FILTER`) with hardware Q-Link coverage of the synth controls, curved-glass FM and filter diagrams, stereo peak meters, coloured-cap knobs, and vertical faders.

## Real On-Device MPC One (Cortex-A17, 44.1 kHz / 128-frame) CPU Benchmarks
| Scenario | Avg (µs) | p99 (µs) | Avg % CPU |
| :--- | ---: | ---: | ---: |
| YM2612 OPN2 Only (6 voices, dry) | 185.7 µs | 425.2 µs | **6.40%** |
| YM2151 OPM + Chorus + Delay | 196.0 µs | 568.4 µs | **6.75%** |
| YM2612 OPN2 + Chorus + Delay | 198.0 µs | 404.2 µs | **6.82%** |
| HYBRID Dual-Chip (dry, 12 FM voices) | 357.9 µs | 732.0 µs | **12.33%** |
| HYBRID Dual-Chip + PSG + FX | 402.0 µs | 996.0 µs | **13.85%** |
| HYBRID + PSG + Per-Voice VCF (LP24 + HPF + Env) + FX | 477.9 µs | 859.8 µs | **16.47%** |

*(17.9× faster than gate-level Nuked-OPM on Gen1 MPC One while preserving Yamaha's exact ROM tables, EG, algorithms, feedback shift, `DT2`, `SSG-EG`, and 9-bit ladder DAC.)*

## Q-Links

On the MPC One, the Q-Link button cycles four columns. In Program Mode, the four knobs follow the listed order within each bank.

1. **Engine** — Chip Mode, Algorithm, Feedback, FM Bite
2. **Envelope** — Attack, Decay, Release, Detune
3. **Colour / FX** — PSG Sub, PCB Tone, Chorus, Delay Send
4. **Mod** — LFO Speed, Vib / PM, Chip Blend, Volume

Screen Mode follows the active tab or sub-tab. Operator pages use the time and level controls introduced in 1.0.3. Existing projects retain their original automation indices.

**Coarse only works on the OPM chip.** The per-operator Coarse control (the YM2151 DT2 ratio: 1.00, 1.41, 1.57 or 1.73) only changes the sound in `OPM 2151` mode, and in `HYBRID` mode while Chip Blend leaves some of the OPM chip audible. It does nothing in `OPN2 2612` mode, on the OPN2 side of a hybrid blend, or on the PSG sub-oscillator. This is how the real chips work, and it is left as it is.

## Build & Verify
```bash
bash tools/build_all.sh
bash tools/run_tests.sh
```
The combined archive is `dist/op3000-1.0.4-mpc.zip`. Per-architecture catalogue zips (`OP3000-1.0.4-mpc-armv7.zip` and `OP3000-1.0.4-mpc-aarch64.zip`) are built and validated by `tools/ci_release_check.py`. See [CHANGELOG.md](CHANGELOG.md) for release history.

☕ If this saves you time, you can [buy me a coffee](https://paypal.me/johnnybarter1).
