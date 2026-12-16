#!/bin/bash
# Build OP3000 (UID OPAR) shared standalone/macOS folder via Akai MPC Plugin Builder SDK 1.2.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export MPC_SDK="${MPC_SDK:-}"
export PYTHONDONTWRITEBYTECODE=1

if [ ! -f "$MPC_SDK/tools/build.py" ]; then
  echo "ERROR: Set MPC_SDK to a checkout of Akai MPC Plugin Builder SDK 1.2" >&2
  exit 1
fi

PROJECT="$ROOT/plugins/op_arcade"
TOOLS="$MPC_SDK/tools"
DESKTOP="macOS-arm64,macOS-intel64"

echo "== 1/5: Generating OP3000 artwork & MPC touch skins =="
python3 "$ROOT/tools/gen_ui_assets.py"
python3 "$ROOT/tools/gen_skins.py"

echo "== 2/5: Building native library for parameter map & desktop layouts =="
python3 "$TOOLS/build.py" "$PROJECT" --target native --no-presets --no-validate

echo "== 3/5: Generating OP3000 desktop GUI layouts =="
python3 "$ROOT/tools/desktop.py"

echo "== 4/5: Building OP3000 (native + ARM32 + ARM64 + macOS arm64/intel64 + Factory XPLs) =="
python3 "$TOOLS/build.py" "$PROJECT" --desktop --desktop-platforms "$DESKTOP" --mac-sign none --no-validate

# The builder may finish after skipping a failed desktop target; verify all four libraries explicitly.
python3 - "$PROJECT" "$DESKTOP" <<'PY'
import json
from pathlib import Path
import sys

project = Path(sys.argv[1])
source = json.loads((project / "plugin.json").read_text(encoding="utf-8"))
bundle = project / "build" / f"{source['manufacturer']} - VST - {source['name']}"
manifest = json.loads((bundle / "plugin.json").read_text(encoding="utf-8"))
for key in ("file32", "file64", *sys.argv[2].split(",")):
    if not manifest.get(key):
        raise SystemExit(f"{bundle.name}: missing {key} in built plugin.json")
    path = Path(manifest[key])
    if (path.is_absolute() or ".." in path.parts or not (bundle / path).exists()
            or any((bundle / member).is_symlink() for member in (path, *path.parents))):
        raise SystemExit(f"{bundle.name}: {key} must refer to a real plugin-relative library")
if any(path.is_symlink() for path in bundle.rglob("*")):
    raise SystemExit(f"{bundle.name}: symlink in shared plugin folder")
print(f"OK: verified {', '.join(('file32', 'file64', *sys.argv[2].split(',')))} in {bundle.name}")
PY

echo "== 5/5: Validating skins, presets & previews =="
python3 "$TOOLS/validate.py" "$PROJECT" --strict
python3 "$TOOLS/presets.py" check "$PROJECT"
python3 "$TOOLS/preview_ui.py" "$PROJECT"
