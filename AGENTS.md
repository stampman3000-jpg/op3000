Global rules: also follow ~/agents/AGENTS.md (Johnny's shared rules for all agents).

# AGENTS.md

OP3000 is a public MPC instrument. UID `OPAR`, vendor Stampman3000, MIT. It is a dual-chip FM arcade synth: a YM2151-style core and a YM2612-style core, an SN76489-style PSG, a per-voice filter, chorus, and delay. `README.md` is the page for people. This file is the map and the rules.

## Layout

- `dsp/YamahaSiliconFm.h` — FM core (logsin and exp tables, envelopes, the eight algorithms).
- `dsp/OpArcadeEngine.h` — PSG, PCB tone, chorus, delay, and the per-voice filter.
- `bridge/OpArcadePresets.h` — the 32 factory presets (source of startup sound and `presets/presets.json`).
- `bridge/OpArcadeBankLoader.h` — legacy JSON expansion bank parser used by the offline converter (`tools/read_legacy_banks.cpp` / `tools/convert_banks.py`). No longer scanned at plugin load time.
- `plugins/op_arcade/` — the SDK 1.2 project. `plugin.json` is the identity: UID `OPAR`, version `1.1.0`, `sdk-version` `1.2`, and the arm32/arm64 filenames (`build.py` adds `macOS-arm64`/`macOS-intel64` to the built manifest). `presets/presets.json` defines the 32 Factory `.xpl` presets.
- `tools/gen_ui_assets.py`, `gen_skins.py`, `desktop.py`, `render_preview.py` — touch/desktop artwork and skins (`TUI.json`, `Q-Links.json`, `GUI-Popout.json`, `GUI-ProgramEdit.json`, `browser_images/soundsmode.png`, `browser_images/trackedit.png`). `tools/build_all.sh`, `tools/run_tests.sh`, `tools/convert_banks.py`, and `tools/ci_release_check.py` are the build/test/conversion/release scripts.
- `tests/test_op_arcade.cpp`, `tests/bench_op_arcade.cpp`, `tests/test_envelope_compat.cpp`, `tests/test_bank_loader.cpp`, `tests/test_qlinks.py`, `tests/render_noise_audit.cpp`, `tests/test_sdk12_migration.py` — DSP, CPU bench, envelope/chunk compat, bank reader/converter, Q-Link, noise, and SDK 1.2 migration checks.
- `screenshots/`, `docs/previews/`, `tested.json`, `CHANGELOG.md`, `LICENSE`, `NOTICE.md`.

## Build and test

Set `MPC_SDK` to a checkout of the official Akai MPC Plugin Builder SDK (`inmusic-software/mpc-plugin-builder-sdk`). Both scripts stop if `$MPC_SDK/tools/build.py` is missing.

```bash
bash tools/build_all.sh
bash tools/run_tests.sh
```

`build_all.sh` draws the touch skins and browser images (`soundsmode.png`, `trackedit.png`), builds native first, generates `GUI-Popout.json` and `GUI-ProgramEdit.json` via `tools/desktop.py`, builds ARM32 + ARM64 + `macOS-arm64` + `macOS-intel64` + 32 Factory `.xpl` presets via `build.py --desktop --desktop-platforms macOS-arm64,macOS-intel64 --mac-sign none`, and runs `validate.py --strict`, `presets.py check`, and `preview_ui.py`. The folder the MPC wants is `Stampman3000 - VST - OP3000`.

`run_tests.sh` compiles the DSP test and the bench with `clang++` into `build_tests/`. If `$MPC_SDK/.sdk-tools/host_sim` is there, it also runs host_sim on `plugins/op_arcade/build/native/op3000.dylib`. When that simulator is missing, the script still exits after the two clang tests. A green run then does not mean the plugin was packaged.

## Gotchas

- Leave UID `OPAR` and the `.so` names in `plugin.json` alone. The MPC finds a saved plugin by that uid.
- Do not allocate, lock, or print on the audio path inside the engine headers.
- A wide-open filter is bypassed on purpose, so existing presets stay dry and the dry FM path stays cheap. Leave that bypass.
- `.gitignore` ignores `*.png` except `screenshots/*.png`. Skin PNGs under `plugins/` are build output.

## MPC deployment

- Get Johnny's approval before accessing the MPC or deploying a build.
- After an authorized plugin deploy, run `systemctl restart acvs` to rescan plugins and return to the new-project screen. Reserve a full device reboot for an explicit request to reboot the whole MPC.

## Release

Tags `v1.0.0`, `v1.0.1`, `v1.0.3`, and `v1.0.4` are already published. `plugin.json` says `1.1.0` (`sdk-version: "1.2"`).

- Build both arm32 and arm64 with `tools/build_all.sh`, plus per-arch catalogue zips via `tools/ci_release_check.py`. Do not commit `dist/`, `build/`, `build_tests/`, `*.zip`, `*.so`, or `*.dylib`.
- Never ship paid expansion packs inside the free release zips or commit them to the repo. Only free factory content ships.
- Never delete, replace, or re-upload a published release zip. A fix is a new version beside the old one, tagged on the commit that built it.
- A catalogue listing also follows the shared rules: full public source, documented build flags, and Gen2 registered in `pluginList-arm-64bit`.
- This repo is public. No home address, no personal email, no private files. Commits are `Stampman3000 <stampman3000@gmail.com>`. Do not rewrite history.
