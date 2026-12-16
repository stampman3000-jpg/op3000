// Unit tests for OP3000 offline JSON expansion bank reader and post-chunk effSetProgram behavior.
#include "../bridge/OpArcadeBankLoader.h"
#include "../plugins/op_arcade/src/OpArcadePlugin.cpp"

#include <cassert>
#include <cstdio>
#include <fstream>
#include <sys/stat.h>
#include <unistd.h>

namespace {
using namespace oparcade;

VstIntPtr host (AEffect*, VstInt32 opcode, VstInt32, VstIntPtr, void*, float)
{
    return opcode == audioMasterVersion ? kVstVersion : 0;
}

void writeFile (const std::string& path, const std::string& content)
{
    std::ofstream f (path, std::ios::out | std::ios::binary);
    assert (f.good());
    f << content;
}

} // namespace

int main()
{
    AEffect* effect = VSTPluginMain (&host);
    assert (effect != nullptr);
    auto* plugin = static_cast<OpArcadePlugin*> (mpc::detail::self (effect));
    assert (plugin != nullptr);

    // 1. Test OpArcadeBankLoader with design.json-style pack (base + candidates + pick + operators + params)
    const std::string tmpDir = "/tmp/op3000_bank_test_" + std::to_string (::getpid());
    assert (::mkdir (tmpDir.c_str(), 0755) == 0);
    const std::string packPath = tmpDir + "/Electro.json";
    writeFile (packPath, R"({
        "title": "Electro",
        "base": {
            "volume": 72,
            "chip_mode": 0,
            "alg": 4,
            "feedback": 3,
            "filt_cut": 100
        },
        "candidates": [
            {
                "name": "Stereo Strings",
                "category": "Pad",
                "pick": true,
                "params": { "chip_mode": 2, "op1_am": 1, "fm_bite": 8, "meter_l": 7 },
                "operators": [
                    [1,  0, 0, 81, 16, 8, 4, 7],
                    [1, -2, 0, 88, 16, 7, 4, 7],
                    [2,  1, 0, 80, 15, 8, 5, 7],
                    [1,  3, 2, 87, 17, 8, 4, 7]
                ]
            },
            {
                "name": "Skipped Unpicked",
                "category": "Lead",
                "pick": false,
                "params": { "chip_mode": 1 }
            },
            {
                "name": "Very Long Preset Name That Exceeds Limit",
                "category": "Playful",
                "pick": true,
                "params": { "op1_att_time": 5, "volume": 85 }
            }
        ]
    })");

    std::vector<BankParamSpec> specs;
    for (int i = 0; i < P_OP_ENVELOPE_BASE; ++i)
    {
        const auto& p = plugin->param (i);
        specs.push_back ({ p.id, p.min, p.max, p.def, p.automatable });
    }

    OpArcadeBankLoader loader (P_OP_BASE, P_OP_AM_BASE, specs);
    loader.scanBanksDir (tmpDir);
    assert (loader.banks().size() == 1);
    const auto& bank = loader.banks()[0];
    assert (bank.name == "Electro");
    assert (bank.presets.size() == 2); // pick:false excluded

    // Verify Stereo Strings: base + operators (signed dt1 -> 0..6) + params + telemetry ignored
    const auto& p0 = bank.presets[0];
    assert (p0.name == "Stereo Strings");
    assert (p0.category == "Pad");
    assert (p0.values[P_VOLUME] == 72.0f);       // from base
    assert (p0.values[P_CHIP_MODE] == 2.0f);     // overridden by params
    assert (p0.values[P_FM_BITE] == 8.0f);       // from params
    assert (p0.values[P_OP_AM_BASE + 0] == 1.0f);
    assert (p0.values[P_METER_L] == 0.0f);       // non-automatable telemetry untouched
    // OP2: [1, -2, 0, 88, 16, 7, 4, 7] -> dt1 = -2 + 3 = 1
    assert (p0.values[P_OP_BASE + 1 * 8 + 0] == 1.0f);
    assert (p0.values[P_OP_BASE + 1 * 8 + 1] == 1.0f);
    assert (p0.values[P_OP_BASE + 1 * 8 + 3] == 88.0f);
    assert (p0.values[P_OP_BASE + 1 * 8 + 4] == 16.0f);
    // OP4: [1, 3, 2, 87, 17, 8, 4, 7] -> dt1 = 3 + 3 = 6, dt2 = 2
    assert (p0.values[P_OP_BASE + 3 * 8 + 1] == 6.0f);
    assert (p0.values[P_OP_BASE + 3 * 8 + 2] == 2.0f);

    // Verify reversed envelope alias & label truncation (<= 23 chars)
    const auto& p1 = bank.presets[1];
    assert (p1.values[P_OP_BASE + 4] == 26.0f); // op1_att_time=5 -> raw AR = 31 - 5 = 26
    assert (p1.values[P_VOLUME] == 85.0f);
    const std::string lbl0 = OpArcadeBankLoader::formatProgramLabel (p0);
    const std::string lbl1 = OpArcadeBankLoader::formatProgramLabel (p1);
    assert (lbl0 == "Pad: Stereo Strings");
    assert (lbl1.size() <= 23);

    ::unlink (packPath.c_str());
    ::rmdir (tmpDir.c_str());
    std::printf ("PASS  Expansion bank JSON loader (base, pick, operators dt1, aliases, labels)\n");

    // 2. Test post-effSetChunk effSetProgram behavior with the single Default slot
    effect->setParameter (effect, P_FM_BITE, plugin->param (P_FM_BITE).toNormalised (42.0f));
    void* chunkPtr = nullptr;
    const VstIntPtr chunkSize = effect->dispatcher (effect, effGetChunk, 0, 0, &chunkPtr, 0.0f);
    assert (chunkSize > 0 && chunkPtr != nullptr);
    std::vector<char> saved (static_cast<const char*> (chunkPtr), static_cast<const char*> (chunkPtr) + chunkSize);

    // Mutate state, simulate host selecting stored program before restoring chunk, then follow-up effSetProgram(0).
    effect->setParameter (effect, P_FM_BITE, plugin->param (P_FM_BITE).toNormalised (-15.0f));
    effect->dispatcher (effect, effSetProgram, 0, 0, nullptr, 0.0f);
    const VstIntPtr loaded = effect->dispatcher (effect, effSetChunk, 0, (VstIntPtr) saved.size(), saved.data(), 0.0f);
    assert (loaded == 1);
    effect->dispatcher (effect, effSetProgram, 0, 0, nullptr, 0.0f);
    const float biteAfter = plugin->snapshotParams().fmBite * 100.0f;
    assert (std::fabs (biteAfter - 42.0f) < 0.5f);
    std::printf ("PASS  Default slot leaves restored chunk intact across effSetProgram calls\n");

    effect->dispatcher (effect, effClose, 0, 0, nullptr, 0.0f);
    return 0;
}
