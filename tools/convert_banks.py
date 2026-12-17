#!/usr/bin/env python3
"""Convert legacy OP3000 JSON expansion packs, folders, or bank roots to portable .xpl files."""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "plugins/op_arcade"
CANONICAL_PARAM_COUNT = 86


def clean_name(raw, fallback):
    name = unicodedata.normalize("NFC", raw)
    name = re.sub(r'[-/\\:*?"<>|\x00-\x1f]', " ", name)
    name = " ".join(name.split()).encode("utf-8")[:60].decode("utf-8", "ignore")
    return name.strip(" .") or fallback


def read_banks(sources, work, sdk, registry):
    params = registry["params"]
    dump = json.loads(sdk.run_host_sim([registry["_library"], "dump"]))["params"]
    specs = []
    for param, vst in zip(params[:CANONICAL_PARAM_COUNT], dump[:CANONICAL_PARAM_COUNT], strict=True):
        if param["index"] != vst["index"] or param["name"] != vst["name"]:
            raise ValueError("the native parameter registry and VST parameter list disagree")
        specs.append(f"{param['id']} {param['min']} {param['max']} {param['default']} {int(vst['automatable'])}")

    reader = work / "read_legacy_banks"
    subprocess.run(
        ["clang++", "-std=c++17", "-O2", str(ROOT / "tools/read_legacy_banks.cpp"), "-o", str(reader)],
        check=True,
    )
    result = subprocess.run(
        [str(reader), *(str(s) for s in sources)],
        input="\n".join(specs) + "\n",
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return json.loads(result.stdout)


def expand_values(raw_vals, params):
    """Clamp/round choices and expand 86 canonical params to all 102 params (with reversed envelope views)."""
    if len(raw_vals) != CANONICAL_PARAM_COUNT:
        raise ValueError(f"expected {CANONICAL_PARAM_COUNT} canonical values, got {len(raw_vals)}")
    full = []
    for idx, val in enumerate(raw_vals):
        p = params[idx]
        v = max(float(p["min"]), min(float(p["max"]), float(val)))
        if p["kind"] in ("choice", "bool", "int"):
            v = float(int(round(v)))
        full.append(v)
    # Append 86..101 derived envelope views (max - raw) so BUILD writes consistent raw + view pairs.
    for offset in range(16):
        op, sub = divmod(offset, 4)
        raw_idx = 17 + op * 8 + 4 + sub
        max_v = float(params[raw_idx]["max"])
        full.append(max_v - full[raw_idx])
    return full


def _close(got, expected):
    got, expected = float(got), float(expected)
    return abs(got - expected) <= 1e-3 * max(1.0, abs(got), abs(expected))


def check_preset_values(path, expected, params, sdk):
    values, _ = sdk.parse_chunk(sdk.fxb_unwrap(sdk.read_xpl(path)["state"])[3])
    ids = [p["id"] for p in params]
    if list(values) != ids:
        raise ValueError(f"{path.name} does not store OP3000's parameter list")
    for pid, exp in zip(ids, expected):
        if not _close(values[pid], exp):
            raise ValueError(f"{path.name} {pid}: file has {values[pid]}, loader has {exp}")


def export_banks(sources, output, first_number, pack_override, sdk, flat_pack=None):
    if output.exists() or output.is_symlink():
        raise ValueError(f"choose a new export directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest = sdk.load_manifest(PROJECT)
    registry = sdk.describe(str(PROJECT), manifest)
    uid = sdk.plugin_uid(manifest)
    vst = registry["vst"]
    if uid != vst["uniqueID"] or registry["programs"]:
        raise ValueError("build the SDK 1.2 OP3000 native library (with no built-in programs) before converting")

    params = registry["params"]
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        sounds = read_banks(sources, work, sdk, registry)
        if not sounds:
            raise ValueError("the supplied files and bank directories contained no legacy presets")
        if first_number is None:
            first_number = 100
            while first_number + len(sounds) - 1 >= first_number * 10:
                first_number *= 10
        last_number = first_number + len(sounds) - 1
        if not 100 <= first_number <= last_number <= 99999 or len(str(first_number)) != len(str(last_number)):
            raise ValueError("choose a start number of at least 100 with room for the whole bank at the same digit width")

        entries = []
        expanded_all = []
        pack_folder = clean_name(flat_pack, "Pack") if flat_pack else ""
        if pack_folder.lower() == "factory":
            raise ValueError("pack name cannot be Factory")
        for number, sound in enumerate(sounds, first_number):
            if pack_folder:
                # One folder, the pack name: NNN-Pack-Preset.xpl. Category stays in the
                # loader order, not in the filename, so the MPC list shows the pack.
                entries.append({
                    "number": number,
                    "folder": pack_folder,
                    "name": clean_name(sound["name"], "Preset"),
                })
            else:
                group = pack_override if pack_override else sound["group"]
                entries.append({
                    "number": number,
                    "group": clean_name(group, "User"),
                    "folder": clean_name(sound["folder"], "User"),
                    "name": clean_name(sound["name"], "Preset"),
                })
            expanded_all.append(expand_values(sound["values"], params))

        resolved = sdk.resolve({"presets": entries}, registry, sdk.Report())
        commands = ["BUILD " + " ".join(str(v) for v in vals) for vals in expanded_all]
        states = sdk.run_host_sim([registry["_library"], "state"], "\n".join(commands) + "\n").splitlines()
        fingerprint = sdk.fingerprint(manifest, registry)

        stage = work / "export"
        stage.mkdir()
        for entry, line in zip(resolved, states, strict=True):
            kind, data = line.split(" ", 1)
            if kind != "CHUNK":
                raise ValueError("the SDK host did not return a preset chunk")
            chunk = base64.b64decode(data, validate=True)
            values, _ = sdk.parse_chunk(chunk)
            if list(values) != [p["id"] for p in params]:
                raise ValueError("the SDK host returned an incomplete OP3000 chunk")
            state = sdk.fxb_wrap(chunk, uid, vst["version"], vst["numPrograms"])
            path = stage / (entry["stem"] + ".xpl")
            with path.open("x", encoding="utf-8", newline="\n") as fh:
                fh.write(sdk.xpl_text(manifest, uid, fingerprint, entry["name"], state))
        if pack_folder:
            for entry, expected in zip(resolved, expanded_all, strict=True):
                check_preset_values(stage / (entry["stem"] + ".xpl"), expected, params, sdk)

        output.mkdir()
        try:
            stage.replace(output)
        except OSError:
            output.rmdir()
            raise
    return len(resolved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", type=Path, help="JSON packs, single presets, pack folders, or banks roots")
    parser.add_argument("--out", required=True, type=Path, help="new directory for the converted .xpl files")
    parser.add_argument("--start", type=int, help="first preset number (default 100, or wider for a large bank)")
    parser.add_argument("--pack", help="override the pack (group) name for all exported presets")
    args = parser.parse_args()

    sdk_root = os.environ.get("MPC_SDK")
    if not sdk_root or not (Path(sdk_root) / "tools/presets.py").is_file():
        parser.error("set MPC_SDK to the MPC Plugin Builder SDK 1.2 checkout")
    for path in args.sources:
        if not path.is_dir() and not (path.is_file() and path.suffix.lower() == ".json"):
            parser.error(f"expected a JSON preset or bank directory: {path}")

    sys.path.insert(0, str(Path(sdk_root) / "tools"))
    import presets as sdk

    sources = list(dict.fromkeys(path.resolve() for path in args.sources))
    try:
        count = export_banks(sources, args.out, args.start, args.pack, sdk)
    except (ValueError, OSError, subprocess.SubprocessError, sdk.PresetError) as error:
        parser.exit(1, f"OP3000 bank conversion failed: {error}\n")
    print(f"Exported {count} OP3000 presets to {args.out}")


if __name__ == "__main__":
    main()
