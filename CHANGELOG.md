# Changelog

All notable changes to OP3000 are documented here.

## 1.0.4

- **Expansion preset bank loader (`bridge/OpArcadeBankLoader.h`):** Scans `<drive>/MPC Documents/OP3000 Banks/` (persists across plugin updates) and `<plugin folder>/Content/banks/` on plugin load, appending `.json` expansion packs after the 32 factory presets grouped by category (`Cat: Name`).
- **Post-chunk `effSetProgram` guard:** Prevents MPC's Sounds browser from overwriting loaded user or expansion presets immediately after `effSetChunk`.
- **Bit-exact CPU optimizations:** Precomputed 32-entry Yamaha EG rate tables, 7-entry `DT1` fine-detune ratio table, hoisted `opn2PitchScale`, and block-rate `HybridVoiceFilter` envelope/HPF coefficients with 16-sample sub-block cutoff caching.
- **Finer low-bite FM Bite curve:** Symmetric S-curve around `0%` (`sign(x) * (0.35*|x| + 0.65*x²) * 34 TL`) for smoother low-bite resolution while keeping `0%` and `±100%` endpoints unchanged.
- **Sounds-tab tile:** Ships `Plugin Skins/browser_images/soundsmode.png` for the MPC Sounds browser.
- **Compatibility:** Existing `1.0.0`–`1.0.3` saved projects, automation, UID (`OPAR`), parameter order, and factory preset indices remain compatible. Patches with `FM Bite` at `0%` or `±100%` are unchanged; patches with intermediate non-zero `FM Bite` sound slightly gentler under the new curve.

## 1.0.3

- OPM noise plays on every OPM voice; PSG noise starts smoothly and fades while held.
- Reversed operator Attack, Decay, Release (time) and Sustain (level) controls on the UI while keeping legacy saved chunks and automation compatible.
- Improved algorithm display with arrows, filled output operators, and marked feedback loop.

## 1.0.1

- Added per-voice hybrid analog filter (`LP12 / LP24 / BP12 / HP12`, pre-HPF, OTA drive, ADSR, keytracking, LFO) on Tab 4 with wide-open dry bypass.

## 1.0.0

- Initial public release: dual-chip YM2151 (OPM) + YM2612 (OPN2) FM synthesizer, SN76489 PSG sub-chip, PCB Tone, 80s stereo chorus, tempo-synced ping-pong delay, and 32 factory presets.
