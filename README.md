# OP3000 — Dual-Chip FM Arcade Synthesizer for Akai MPC

[![MPC Plugins](https://mpcplugins.github.io/badge/op3000.svg)](https://thediskking.com/plugins/op3000/)
[![CI](https://github.com/stampman3000-jpg/op3000/actions/workflows/ci.yml/badge.svg)](https://github.com/stampman3000-jpg/op3000/actions/workflows/ci.yml)

![OP3000](screenshots/op3000.png)

**OP3000** (`UID: OPAR`, vendor `Stampman3000`) is a standalone dual-chip 4-operator FM arcade synthesizer for Akai MPC OS 3.10.1+ (32-bit ARM32 Cortex-A17 & 64-bit ARM64), pairing **Yamaha YM2151 (OPM)** and **Yamaha YM2612 (OPN2)** style FM synthesis cores with an **SN76489-style PSG sub-chip**, per-voice hybrid analog filter, Mega Drive Model 1 warm filter stage, 1980s stereo BBD chorus, and tempo-synced ping-pong stereo delay.

Licensed under the **MIT License** — see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).

## What's new in 1.1.0

- **MPC Plugin Builder SDK 1.2 & MPC Desktop (macOS):** Built with Akai MPC Plugin Builder SDK 1.2 for standalone ARMv7 (`file32`), standalone AArch64 (`file64`), Apple Silicon (`macOS-arm64`), and Intel Mac (`macOS-intel64`). Adds dedicated desktop layouts (`GUI-Popout.json` with 5 tabbed pages covering all 81 playable parameters and `GUI-ProgramEdit.json` with 14 front-panel controls).
- **MPC Factory `.xpl` Preset Bank:** Replaces the 32 built-in VST programs and runtime JSON scans with 32 portable `.xpl` Factory presets (`001-Factory-...` through `032-Factory-...`) built from `plugins/op_arcade/presets/presets.json`. Startup sound remains *Outrun-ish Brass*.
- **Offline JSON-to-XPL Bank Converter (`tools/convert_banks.py`):** Converts legacy JSON expansion packs, pack folders, or `OP3000 Banks/` roots into portable `.xpl` files numbered from `100` so Factory presets stay first.
- **Track Edit Icon & Touch UI Cleanup:** Adds the round 64 × 64 `Plugin Skins/browser_images/trackedit.png` icon alongside the 270 × 110 `soundsmode.png` tile, enlarges status labels to 22 px, and widens vertical faders to 48 px for reliable touch targeting while preserving the 1986 arcade CRT look and all Q-Link maps.

**Compatibility:** UID (`OPAR`), all 102 parameter IDs, indices, ranges, defaults, reversed operator envelope views (`86..101`), and the DSP core are unchanged from `1.0.4`. Projects saved with a full state chunk still recall their sound identically; a project that saved only an old VST program number cannot recall the removed built-in program list. See [CHANGELOG.md](CHANGELOG.md).

## Converting JSON Expansion Banks

OP3000 1.1.0 uses MPC's native `.xpl` preset files in `<plugin folder>/Presets/` instead of scanning JSON folders at load time. If you used JSON expansion packs with 1.0.4:

1. **Keep a backup** of your original `.json` packs (for example in `MPC Documents/OP3000 Banks/`).
2. **Convert them offline** with `tools/convert_banks.py` (with `MPC_SDK` set to MPC Plugin Builder SDK 1.2 and a native OP3000 build ready):
   ```bash
   # Point at your whole banks root (each subfolder or pack JSON keeps its own pack name):
   MPC_SDK=/path/to/mpc-plugin-builder-sdk-1.2 python3 tools/convert_banks.py \
     "/path/to/MPC Documents/OP3000 Banks" --out /tmp/op3000-converted-xpl

   # Or point at a single pack folder or pack JSON file (the folder/pack keeps its own name):
   MPC_SDK=/path/to/mpc-plugin-builder-sdk-1.2 python3 tools/convert_banks.py \
     "/path/to/MyPack" --out /tmp/op3000-mypack-xpl
   ```
   Converted files are numbered starting at `100` (use `--start` if merging multiple conversions) so the 32 Factory presets (`001`–`032`) always remain first.
3. **Copy the generated `.xpl` files** into `<plugin folder>/Presets/` (`Stampman3000 - VST - OP3000/Presets/`), keeping the `001`–`032` Factory files in place.

Projects saved with a full plugin state chunk continue to recall their sound. Projects that saved only an old VST program index cannot recall the removed VST program list.

## Mac desktop (advanced)

OP3000 1.1.0 includes **unsigned** macOS desktop builds (`macOS-arm64` and `macOS-intel64`) for **MPC desktop software 3.10.2 or later**. Copy `Stampman3000 - VST - OP3000` into `<your Documents folder>/MPC 3/VST2 Plugins`. Because the Mac binaries are not Apple-notarized, macOS Gatekeeper may block them after download. Only for plugins you trust, open Terminal and run once:

```bash
xattr -dr com.apple.quarantine "<your Documents folder>/MPC 3/VST2 Plugins/Stampman3000 - VST - OP3000"
```

Then choose **Tools > Rescan 'External' Plugins** (or restart MPC desktop).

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
The combined archive is `dist/op3000-1.1.0-mpc.zip`. Per-architecture catalogue zips (`OP3000-1.1.0-mpc-armv7.zip` and `OP3000-1.1.0-mpc-aarch64.zip`) are built and validated by `tools/ci_release_check.py`. See [CHANGELOG.md](CHANGELOG.md) for release history.

☕ If this saves you time, you can [buy me a coffee](https://paypal.me/johnnybarter1).
