#!/usr/bin/env python3
"""SDK 1.2 migration verification: offline bank converter (all pack-naming cases),
desktop Mac host_sim tests (arm64 + intel64 under Rosetta), and 1.0.4 legacy comparison."""

import base64
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "plugins/op_arcade"
BUNDLE = PROJECT / "build/Stampman3000 - VST - OP3000"
MPC_SDK = Path(os.environ.get("MPC_SDK", ""))
BASELINE = ROOT / "dist/sdk12-audit/baseline-1.0.4"


def parse_xpl_chunk(xpl_path, sdk):
    root = ET.fromstring(xpl_path.read_text(encoding="utf-8"))
    plugin_el = root.find("PLUGIN")
    state_el = root.find("state64")
    assert plugin_el is not None and state_el is not None
    fxb = base64.b64decode(state_el.text.strip())
    assert fxb[:4] == b"CcnK" and fxb[8:12] == b"FBCh"
    chunk_len = struct.unpack(">I", fxb[156:160])[0]
    chunk = fxb[160:160 + chunk_len]
    values, extra = sdk.parse_chunk(chunk)
    return plugin_el.attrib, chunk, values, extra


def wav_stats(wav_path):
    with wave.open(str(wav_path), "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    duration = n / float(sr)
    if sw == 2:
        samples = struct.unpack(f"<{n * ch}h", raw)
        scale = 32768.0
    elif sw == 3:
        samples = []
        for i in range(0, len(raw), 3):
            b = raw[i:i + 3]
            val = int.from_bytes(b + (b"\xff" if b[2] & 0x80 else b"\x00"), "little", signed=True)
            samples.append(val)
        scale = 8388608.0
    else:
        raise ValueError(f"unsupported sample width {sw}")
    floats = [s / scale for s in samples]
    assert all(math.isfinite(x) for x in floats)
    peak = max(abs(x) for x in floats) if floats else 0.0
    rms = math.sqrt(sum(x * x for x in floats) / max(1, len(floats)))
    peak_db = 20.0 * math.log10(peak) if peak > 0 else -120.0
    rms_db = 20.0 * math.log10(rms) if rms > 0 else -120.0
    return duration, peak_db, rms_db, floats


class Sdk12MigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (MPC_SDK / "tools/presets.py").is_file():
            raise unittest.SkipTest("MPC_SDK not set to SDK 1.2 checkout")
        sys.path.insert(0, str(MPC_SDK / "tools"))
        import presets as sdk
        cls.sdk = sdk
        cls.host_sim = MPC_SDK / ".sdk-tools/host_sim"

    def run_converter(self, sources, out_dir, extra_args=()):
        cmd = [sys.executable, str(ROOT / "tools/convert_banks.py"),
               *(str(s) for s in sources), "--out", str(out_dir), *extra_args]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(res.returncode, 0, msg=f"converter failed:\n{res.stdout}\n{res.stderr}")
        return sorted(p.name for p in out_dir.glob("*.xpl"))

    def test_converter_all_pack_naming_cases(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)

            # Build a realistic banks root with:
            # 1) A pack JSON file (Electro.json with base, candidates, pick, operators, params, reversed alias)
            # 2) A pack subfolder with category subfolders (Synthwave/Bass/Deep.json, Synthwave/Lead/Neon.json)
            # 3) A flat pack subfolder (ArcadeKeys/Tine.json)
            banks_root = tmp / "OP3000 Banks"
            banks_root.mkdir()
            electro_json = banks_root / "Electro.json"
            electro_json.write_text(json.dumps({
                "title": "Electro",
                "base": {"volume": 72, "chip_mode": 0, "alg": 4, "feedback": 3},
                "candidates": [
                    {
                        "name": "Stereo Strings",
                        "category": "Pad",
                        "pick": True,
                        "params": {"chip_mode": 2, "op1_am": 1, "fm_bite": 8},
                        "operators": [
                            [1,  0, 0, 81, 16, 8, 4, 7],
                            [1, -2, 0, 88, 16, 7, 4, 7],
                            [2,  1, 0, 80, 15, 8, 5, 7],
                            [1,  3, 2, 87, 17, 8, 4, 7],
                        ],
                    },
                    {"name": "Unpicked Skip", "category": "Lead", "pick": False, "params": {"chip_mode": 1}},
                    {"name": "Alias Check", "category": "Bass", "pick": True, "params": {"op1_att_time": 5, "volume": 85}},
                ],
            }), encoding="utf-8")

            synthwave = banks_root / "Synthwave"
            (synthwave / "Bass").mkdir(parents=True)
            (synthwave / "Lead").mkdir(parents=True)
            (synthwave / "Bass/Deep.json").write_text(json.dumps({
                "name": "Deep Sub", "params": {"chip_mode": 1, "alg": 2, "psg_mix": 45},
            }), encoding="utf-8")
            (synthwave / "Lead/Neon.json").write_text(json.dumps({
                "name": "Neon Saw", "params": {"chip_mode": 0, "alg": 5, "chorus_mix": 60},
            }), encoding="utf-8")

            arcade_keys = banks_root / "ArcadeKeys"
            arcade_keys.mkdir()
            (arcade_keys / "Tine.json").write_text(json.dumps({
                "name": "FM Tine", "category": "Keys", "params": {"chip_mode": 0, "alg": 4},
            }), encoding="utf-8")

            # Also test presets array with pick:false skipping
            single_preset = tmp / "SoloLead.json"
            single_preset.write_text(json.dumps({
                "name": "Solo Lead", "category": "Lead", "params": {"chip_mode": 2, "fm_bite": 25},
            }), encoding="utf-8")

            # Case 1: Pointed at banks root -> each pack keeps its own name!
            out_root = tmp / "out_root"
            files_root = self.run_converter([banks_root], out_root)
            self.assertEqual(files_root, [
                "100-ArcadeKeys-Keys-FM Tine.xpl",
                "101-Electro-Bass-Alias Check.xpl",
                "102-Electro-Pad-Stereo Strings.xpl",
                "103-Synthwave-Bass-Deep Sub.xpl",
                "104-Synthwave-Lead-Neon Saw.xpl",
            ])

            # Verify Stereo Strings chunk has exact operators dt1 (-2 -> 1, +3 -> 6), dt2=2, and consistent reversed env views!
            attrib, _, vals, _ = parse_xpl_chunk(out_root / "102-Electro-Pad-Stereo Strings.xpl", self.sdk)
            self.assertEqual(attrib["file"], "VST:OP3000")
            self.assertEqual(attrib["uid"], "4f504152")
            self.assertEqual(len(vals), 102)
            self.assertAlmostEqual(vals["volume"], 72.0, places=3)
            self.assertAlmostEqual(vals["chip_mode"], 2.0, places=3)
            self.assertAlmostEqual(vals["op2_dt1"], 1.0, places=3)
            self.assertAlmostEqual(vals["op4_dt1"], 6.0, places=3)
            self.assertAlmostEqual(vals["op4_dt2"], 2.0, places=3)
            self.assertAlmostEqual(vals["op1_ar"], 16.0, places=3)
            self.assertAlmostEqual(vals["op1_att_time"], 15.0, places=3)  # 31 - 16 = 15

            # Verify reversed alias (op1_att_time=5 -> raw op1_ar=26, view op1_att_time=5)
            _, _, vals_alias, _ = parse_xpl_chunk(out_root / "101-Electro-Bass-Alias Check.xpl", self.sdk)
            self.assertAlmostEqual(vals_alias["op1_ar"], 26.0, places=3)
            self.assertAlmostEqual(vals_alias["op1_att_time"], 5.0, places=3)

            # Case 2: Pointed at single flat pack folder -> folder name is the pack, NOT "User"!
            out_flat = tmp / "out_flat"
            files_flat = self.run_converter([arcade_keys], out_flat)
            self.assertEqual(files_flat, ["100-ArcadeKeys-Keys-FM Tine.xpl"])

            # Case 3: Pointed at single pack folder with category subfolders -> folder name is the pack!
            out_cat = tmp / "out_cat"
            files_cat = self.run_converter([synthwave], out_cat)
            self.assertEqual(files_cat, [
                "100-Synthwave-Bass-Deep Sub.xpl",
                "101-Synthwave-Lead-Neon Saw.xpl",
            ])

            # Case 4: Pointed at single pack JSON file -> title is the pack!
            out_pack = tmp / "out_pack"
            files_pack = self.run_converter([electro_json], out_pack)
            self.assertEqual(files_pack, [
                "100-Electro-Bass-Alias Check.xpl",
                "101-Electro-Pad-Stereo Strings.xpl",
            ])

            # Case 5: Pointed at single-preset JSON file -> converts cleanly!
            out_single = tmp / "out_single"
            files_single = self.run_converter([single_preset], out_single)
            self.assertEqual(files_single, ["100-User-Lead-Solo Lead.xpl"])

    def test_host_sim_native_and_desktop_mac_binaries(self):
        if not self.host_sim.is_file():
            self.skipTest("host_sim missing")
        # Build an x86_64 host_sim to test macOS-intel64 under Rosetta on Apple Silicon
        host_sim_x64 = ROOT / "build_tests/host_sim_x86_64"
        host_sim_src = MPC_SDK / "tools/host-sim/host_sim.cpp"
        if not host_sim_x64.is_file() and host_sim_src.is_file():
            host_sim_x64.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([
                "clang++", "-std=c++17", "-O2", "-arch", "x86_64",
                f"-I{MPC_SDK / 'framework'}", str(host_sim_src), "-o", str(host_sim_x64),
            ], check=True)
        targets = [
            ("native", [str(self.host_sim)], PROJECT / "build/native/op3000.dylib"),
            ("macOS-arm64", [str(self.host_sim)], BUNDLE / "VST/macOS-arm64/OP3000.vst/Contents/MacOS/op3000"),
            ("macOS-intel64", [str(host_sim_x64)], BUNDLE / "VST/macOS-intel64/OP3000.vst/Contents/MacOS/op3000"),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, prefix, lib in targets:
                if not lib.is_file():
                    self.fail(f"missing built library for {label}: {lib}")
                wav = Path(td) / f"{label}.wav"
                res = subprocess.run([*prefix, str(lib), "test", "--wav", str(wav)],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                self.assertEqual(res.returncode, 0, msg=f"{label} host_sim test failed:\n{res.stdout}")
                dur, peak_db, rms_db, _ = wav_stats(wav)
                self.assertGreater(dur, 1.0, msg=f"{label} short render")
                self.assertGreater(peak_db, -40.0, msg=f"{label} silent render")
                self.assertLessEqual(peak_db, 0.1, msg=f"{label} clipped render")
                print(f"PASS  host_sim {label}: dur={dur:.2f}s peak={peak_db:.2f} dBFS rms={rms_db:.2f} dBFS")

    def test_legacy_104_registry_chunks_and_renders(self):
        if not BASELINE.is_dir():
            self.skipTest("1.0.4 baseline directory not present")
        old_reg = json.loads((BASELINE / "describe_104_sdk12.json").read_text(encoding="utf-8"))
        manifest = self.sdk.load_manifest(PROJECT)
        new_reg = self.sdk.describe(str(PROJECT), manifest)

        # 1. Parameter registry identical (102 params: IDs, order, ranges, defaults, choices)
        self.assertEqual(len(new_reg["params"]), 102)
        self.assertEqual(new_reg["params"], old_reg["params"])
        self.assertEqual(new_reg["programs"], [])  # No built-in programs alongside .xpl bank

        # 2. All 32 Factory XPLs match 1.0.4 chunks for all 102 parameters
        old_chunks = json.loads((BASELINE / "factory_chunks_104.json").read_text(encoding="utf-8"))["programs"]
        xpls = sorted((BUNDLE / "Presets").glob("*.xpl"))
        self.assertEqual(len(xpls), 32)
        for old_p, xpl in zip(old_chunks, xpls, strict=True):
            old_vals, _ = self.sdk.parse_chunk(base64.b64decode(old_p["chunk64"]))
            _, _, new_vals, _ = parse_xpl_chunk(xpl, self.sdk)
            self.assertEqual(list(new_vals.keys()), list(old_vals.keys()))
            for pid in old_vals:
                self.assertAlmostEqual(new_vals[pid], old_vals[pid], places=3,
                                       msg=f"{xpl.name} param {pid} mismatch")
        print("PASS  All 32 Factory XPLs match 1.0.4 chunks across all 102 parameters")

        # 3. Restore all 32 1.0.4 chunks into 1.1.0 via host_sim state READ and verify all 102 values
        read_cmds = [f"READ {old_p['chunk64']}" for old_p in old_chunks]
        out_lines = self.sdk.run_host_sim([str(PROJECT / "build/native/op3000.dylib"), "state"],
                                          "\n".join(read_cmds) + "\n").splitlines()
        self.assertEqual(len(out_lines), 32)
        for old_p, line in zip(old_chunks, out_lines, strict=True):
            parts = line.split()
            self.assertEqual(parts[0], "VALUES")
            restored = [float(x) for x in parts[1:]]
            self.assertEqual(len(restored), 102)
            orig_vals, _ = self.sdk.parse_chunk(base64.b64decode(old_p["chunk64"]))
            for idx, p in enumerate(new_reg["params"]):
                self.assertAlmostEqual(restored[idx], orig_vals[p["id"]], places=3,
                                       msg=f"1.0.4 chunk restore mismatch on {old_p['name']} param {p['id']}")
        print("PASS  All 32 1.0.4 chunks restore cleanly into 1.1.0 (including reversed envelope views 86..101)")

        # 4. Compare 4 Factory XPL renders against 1.0.4 renders (using host_sim render --set from XPL plain values)
        checks = [
            (0, "001_outrun_brass"),
            (1, "002_lately_bass"),
            (4, "005_crystal_rhodes"),
            (6, "007_cyber_hybrid"),
        ]
        with tempfile.TemporaryDirectory() as td:
            for idx, stem in checks:
                old_wav = BASELINE / "renders" / f"{stem}.wav"
                xpl = xpls[idx]
                _, _, vals, _ = parse_xpl_chunk(xpl, self.sdk)
                cmd = [str(self.host_sim), str(PROJECT / "build/native/op3000.dylib"), "render"]
                for p in new_reg["params"]:
                    if p["index"] in (68, 69, 70, 71, 85):
                        continue
                    v = vals[p["id"]]
                    if p["kind"] == "choice":
                        v_str = p["choices"][int(round(v))]
                    elif p["kind"] == "bool":
                        v_str = "On" if round(v) else "Off"
                    else:
                        v_str = f"{v:.6g}"
                    cmd += ["--set", f"{p['name']}={v_str}"]
                new_wav = Path(td) / f"{stem}.wav"
                cmd += ["--wav", str(new_wav)]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                self.assertEqual(res.returncode, 0, msg=f"render {xpl.name} failed:\n{res.stdout}")
                d1, pk1, rms1, s1 = wav_stats(old_wav)
                d2, pk2, rms2, s2 = wav_stats(new_wav)
                self.assertEqual(len(s1), len(s2))
                max_diff = max(abs(a - b) for a, b in zip(s1, s2))
                self.assertLess(max_diff, 1e-4, msg=f"{xpl.name} render differed from 1.0.4: max_diff={max_diff}")
                print(f"PASS  Render {xpl.name}: dur={d2:.2f}s peak={pk2:.2f} dBFS rms={rms2:.2f} dBFS max_diff={max_diff:.6f}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
