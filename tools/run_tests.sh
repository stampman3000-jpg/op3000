#!/bin/bash
# Full validation suite for OP-ARCADE: silicon tuning, 32 presets, CPU benchmark, and official host_sim.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MPC_SDK="${MPC_SDK:-}"
TMP="$ROOT/build_tests"
mkdir -p "$TMP"

echo "== Q-Link map validation =="
python3 "$ROOT/tests/test_qlinks.py"

echo "== Noise regression probes and WAV renders =="
clang++ -std=c++17 -O2 -Wall -Wextra "$ROOT/tests/render_noise_audit.cpp" -o "$TMP/render_noise_audit"
"$TMP/render_noise_audit" "$TMP/noise-audit/after"

if [ -f "$MPC_SDK/framework/mpc_plugin.h" ]; then
  echo "== Shipped envelope values, preset recall and automation =="
  clang++ -std=c++17 -O2 -Wall -Wextra -pthread -I "$MPC_SDK/framework" \
    "$ROOT/tests/test_envelope_compat.cpp" -o "$TMP/test_envelope_compat"
  "$TMP/test_envelope_compat"

  echo "== Expansion bank loader and post-chunk guard =="
  clang++ -std=c++17 -O2 -Wall -Wextra -pthread -I "$MPC_SDK/framework" \
    "$ROOT/tests/test_bank_loader.cpp" -o "$TMP/test_bank_loader"
  "$TMP/test_bank_loader"
fi

echo "== 1/3: Dual-Chip Silicon Tuning, FM Bite, PSG & 32-Preset Suite =="
clang++ -std=c++17 -O3 -Wall -Wextra "$ROOT/tests/test_op_arcade.cpp" -o "$TMP/test_op_arcade"
"$TMP/test_op_arcade"

echo ""
echo "== 2/3: Desktop CPU Benchmark =="
clang++ -std=c++17 -O3 -Wall -Wextra "$ROOT/tests/bench_op_arcade.cpp" -o "$TMP/bench_op_arcade"
"$TMP/bench_op_arcade"

if [ -x "$MPC_SDK/.sdk-tools/host_sim" ]; then
  echo ""
  echo "== 3/4: Official Akai SDK host_sim Verification =="
  "$MPC_SDK/.sdk-tools/host_sim" "$ROOT/plugins/op_arcade/build/native/op3000.dylib" test \
    --wav "$TMP/op_arcade_test.wav"

  echo ""
  echo "== 4/4: SDK 1.2 Migration, Offline Converter & Legacy Verification =="
  python3 "$ROOT/tests/test_sdk12_migration.py"
  python3 "$ROOT/tests/test_bank_to_xpl.py"
fi
