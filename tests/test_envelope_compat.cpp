// Exercise the real VST entry and the DSP snapshot against the v1.0.2 program bank.
#include "../plugins/op_arcade/src/OpArcadePlugin.cpp"

#include <cassert>
#include <cstring>
#include <iterator>
#include <string_view>

namespace {
using namespace oparcade;

// Raw AR, D1R, SL and RR for OP1 through OP4, read from the v1.0.2 native plugin.
constexpr int kShippedEnvelopes[][4][4] = {
    { { 24,  9,  3,  6 }, { 26,  4,  2,  7 }, { 22, 10,  4,  6 }, { 25,  5,  2,  7 } }, // Outrun-ish Brass
    { { 31, 14,  5,  9 }, { 31, 16,  7,  9 }, { 31, 11,  4,  8 }, { 31,  7,  3,  8 } }, // Lately FM Bass (OPN2)
    { { 31, 17,  9, 10 }, { 31,  9,  4,  9 }, { 31, 22, 12, 12 }, { 31, 10,  4,  9 } }, // Streets Slap (OPN2)
    { { 31,  9,  3,  8 }, { 31,  7,  2,  8 }, { 31,  6,  2,  7 }, { 31,  4,  1,  8 } }, // CPS-1 Arcade Lead
    { { 31, 17, 10,  9 }, { 31,  7,  4,  7 }, { 31, 12,  6,  8 }, { 31,  6,  3,  7 } }, // Crystal Rhodes (OPM)
    { { 31, 11,  7,  5 }, { 31,  8,  6,  5 }, { 31, 13,  8,  5 }, { 31,  7,  5,  5 } }, // Sonic DT2 Bell (OPM)
    { { 29,  8,  3,  6 }, { 30,  5,  2,  6 }, { 28,  6,  3,  6 }, { 30,  9,  4,  6 } }, // Cyber Hybrid Stack
    { { 15,  4,  2,  4 }, { 14,  2,  1,  4 }, { 13,  5,  2,  4 }, { 15,  2,  1,  4 } }, // X68000 Strings (OPM)
    { { 16,  5,  2,  4 }, { 15,  2,  1,  4 }, { 14,  3,  1,  4 }, { 13,  4,  2,  4 } }, // MD1 Choir Pad (OPN2)
    { { 31,  0,  0,  9 }, { 31,  0,  0,  9 }, { 31,  0,  0,  9 }, { 31,  6,  4,  9 } }, // Arcade Organ (OPM)
    { { 23,  8,  3,  7 }, { 25,  6,  2,  7 }, { 21, 10,  4,  7 }, { 26,  4,  1,  7 } }, // Capcom Brass (OPM)
    { { 31, 13,  5,  9 }, { 31, 15,  6,  9 }, { 31, 10,  4,  8 }, { 31,  6,  2,  8 } }, // Mega Sub + PSG (HYB)
    { { 31, 16,  8,  9 }, { 31, 12,  6,  8 }, { 31, 18,  9,  9 }, { 31, 13,  6,  8 } }, // Chiptune Stack (HYB)
    { { 31, 15,  8, 10 }, { 31, 11,  6,  9 }, { 31, 18, 10, 10 }, { 31, 12,  6,  9 } }, // Genesis Clav (OPN2)
    { { 31, 20, 11, 10 }, { 31, 13,  9,  8 }, { 31, 25, 13, 11 }, { 31, 14,  9,  8 } }, // Arcade Marimba (OPM)
    { { 31, 13,  8,  6 }, { 31,  9,  6,  5 }, { 31, 16, 10,  6 }, { 31, 10,  6,  5 } }, // Tokyo FM Harp (OPM)
    { { 31, 14,  9,  7 }, { 31, 15,  9,  7 }, { 31, 16, 10,  7 }, { 31, 12,  8,  6 } }, // Steel DT2 Perc (OPM)
    { { 20,  9,  5,  4 }, { 19,  5,  3,  4 }, { 18,  6,  4,  4 }, { 21,  8,  5,  4 } }, // Glass Crystal (OPM)
    { { 31, 11,  4,  8 }, { 31, 12,  5,  8 }, { 31,  9,  3,  8 }, { 31,  6,  2,  8 } }, // Dark Boss Bass (HYB)
    { { 31, 14,  7,  9 }, { 31, 16,  8,  9 }, { 31, 12,  6,  9 }, { 31,  8,  4,  9 } }, // FM Acid Squelch
    { { 31, 14,  8,  6 }, { 31, 14,  9,  6 }, { 31, 16, 10,  6 }, { 31, 15,  9,  6 } }, // SSG-EG Sci-Fi (OPN2)
    { { 31, 10,  7,  4 }, { 31,  7,  5,  4 }, { 31, 13,  9,  4 }, { 31,  6,  4,  4 } }, // Tubular Bells (OPM)
    { { 25,  8,  4,  6 }, { 27,  5,  2,  6 }, { 23, 10,  5,  6 }, { 26,  5,  2,  6 } }, // Warm MD1 Poly (OPN2)
    { { 31, 15,  9,  7 }, { 31,  8,  5,  6 }, { 31, 13,  7,  7 }, { 31,  7,  4,  6 } }, // Lo-Fi 16-Bit Keys
    { { 31, 14,  8,  8 }, { 31, 10,  6,  7 }, { 31, 16,  9,  8 }, { 31, 11,  6,  7 } }, // Harrier Pluck (HYB)
    { { 31, 24, 13, 12 }, { 31, 21, 12, 11 }, { 31, 19, 11, 10 }, { 31, 14, 10,  9 } }, // FM Kick Drum (OPN2)
    { { 31, 20, 12, 11 }, { 31, 17, 11, 10 }, { 31, 21, 13, 11 }, { 31, 18, 12, 10 } }, // Arcade Noise Perc
    { { 31, 17, 10,  9 }, { 31, 14,  9,  8 }, { 31, 19, 11,  9 }, { 31, 15,  9,  8 } }, // Electro FM Cowbell
    { { 31, 16, 10,  7 }, { 31,  7,  4,  6 }, { 31, 12,  6,  7 }, { 31,  8,  5,  6 } }, // Vaporwave EP (HYB)
    { { 31, 11,  4,  8 }, { 31,  8,  3,  8 }, { 31, 12,  5,  8 }, { 31,  6,  2,  8 } }, // MD Hero Guitar (OPN2)
    { { 12,  4,  2,  3 }, { 11,  2,  1,  3 }, { 10,  3,  2,  3 }, {  9,  4,  2,  3 } }, // Shimmer Pad (HYB)
    { { 31,  0,  0,  7 }, { 31,  0,  0,  7 }, { 31,  0,  0,  7 }, { 31,  0,  0,  7 } }, // Init Pure Sine
};

VstIntPtr host (AEffect*, VstInt32 opcode, VstInt32, VstIntPtr, void*, float)
{
    return opcode == audioMasterVersion ? kVstVersion : 0;
}

std::array<int, 4> envelope (const OpParams& op)
{
    return { op.ar, op.d1r, op.sl, op.rr };
}

bool near (float a, float b)
{
    return std::abs (a - b) < 1e-6f;
}

void testFactoryPrograms (AEffect* effect, const OpArcadePlugin& plugin)
{
    // SDK 1.2 ships the 32 Factory sounds as .xpl files, leaving 1 Default slot
    // whose startup sound matches Factory preset 0 (Outrun-ish Brass).
    assert (effect->numPrograms == 1);
    const auto startup = plugin.snapshotParams();
    for (int op = 0; op < 4; ++op)
    {
        const auto actual = envelope (startup.op[op]);
        for (int control = 0; control < 4; ++control)
        {
            const int expected = kShippedEnvelopes[0][op][control];
            const float maximum = control < 2 ? 31.0f : 15.0f;
            assert (actual[control] == expected);
            const int raw = 21 + 8 * op + control;
            const int visible = 86 + 4 * op + control;
            assert (near (effect->getParameter (effect, raw), expected / maximum));
            assert (near (effect->getParameter (effect, visible), 1.0f - expected / maximum));
        }
    }

    int count = 0;
    const ArcadePreset* presets = factoryPresets (count);
    assert (count == (int) std::size (kShippedEnvelopes));
    for (int program = 0; program < count; ++program)
    {
        for (int op = 0; op < 4; ++op)
        {
            const auto actual = envelope (presets[program].p.op[op]);
            for (int control = 0; control < 4; ++control)
                assert (actual[control] == kShippedEnvelopes[program][op][control]);
        }
    }
    std::puts ("PASS  Startup sound and all 32 factory presets retain their raw envelopes and views");
}

void testAutomation (AEffect* effect, const OpArcadePlugin& plugin)
{
    constexpr const char* ids[] = { "ar", "d1r", "sl", "rr" };
    for (int op = 0; op < 4; ++op)
    {
        for (int control = 0; control < 4; ++control)
        {
            const int raw = 21 + 8 * op + control;
            const int visible = 86 + 4 * op + control;
            const float maximum = control < 2 ? 31.0f : 15.0f;
            assert (plugin.param (raw).id == "op" + std::to_string (op + 1) + "_" + ids[control]);
            assert (effect->dispatcher (effect, effCanBeAutomated, raw, 0, nullptr, 0.0f) == 1);
            assert (effect->dispatcher (effect, effCanBeAutomated, visible, 0, nullptr, 0.0f) == 1);
            for (float value : { 0.0f, 0.25f, 0.5f, 0.875f, 1.0f })
            {
                effect->setParameter (effect, raw, value);
                assert (effect->getParameter (effect, raw) == value);
                assert (near (effect->getParameter (effect, visible), 1.0f - value));
                assert (envelope (plugin.snapshotParams().op[op])[control] == std::lround (maximum * value));

                effect->setParameter (effect, visible, value);
                assert (near (effect->getParameter (effect, visible), value));
                assert (envelope (plugin.snapshotParams().op[op])[control] == std::lround (maximum * (1.0f - value)));
            }
        }
    }
    char value[] = "20";
    assert (effect->dispatcher (effect, effString2Parameter, 86, 0, value, 0.0f) == 1);
    assert (plugin.snapshotParams().op[0].ar == 11);
    std::puts ("PASS  Legacy normalized automation and reversed control edits reach the same DSP registers");
}

struct StateParam
{
    std::string_view id;
    float plain, normalized;
};

std::vector<uint8_t> chunk (uint32_t version, std::initializer_list<StateParam> params)
{
    std::vector<uint8_t> data { 'M', 'P', 'C', 'P' };
    auto appendU32 = [&data] (uint32_t value) {
        for (int byte = 0; byte < 4; ++byte)
            data.push_back ((uint8_t) (value >> (byte * 8)));
    };
    auto appendFloat = [&] (float value) {
        uint32_t bits;
        std::memcpy (&bits, &value, sizeof bits);
        appendU32 (bits);
    };
    appendU32 (version);
    appendU32 ((uint32_t) params.size());
    for (const auto& param : params)
    {
        data.push_back ((uint8_t) param.id.size());
        data.insert (data.end(), param.id.begin(), param.id.end());
        appendFloat (param.plain);
        if (version >= 2) appendFloat (param.normalized);
    }
    appendU32 (0); // No extra state.
    return data;
}

void load (AEffect* effect, std::vector<uint8_t> data)
{
    assert (effect->dispatcher (effect, effSetChunk, 1, (VstIntPtr) data.size(), data.data(), 0.0f) == 1);
}

void testSavedState (AEffect* effect, const OpArcadePlugin& plugin)
{
    effect->setParameter (effect, 98, 1.0f);
    load (effect, chunk (1, { { "op4_ar", 27, 0 }, { "op4_rr", 9, 0 } }));
    assert (plugin.snapshotParams().op[3].ar == 27);
    assert (plugin.snapshotParams().op[3].rr == 9);
    assert (near (effect->getParameter (effect, 98), 4.0f / 31.0f));
    assert (near (effect->getParameter (effect, 101), 6.0f / 15.0f));

    load (effect, chunk (2, { { "op4_ar", 13, 13.0f / 31.0f }, { "op4_att_time", 0, 0 } }));
    assert (plugin.snapshotParams().op[3].ar == 13);
    assert (near (effect->getParameter (effect, 98), 18.0f / 31.0f));

    void* state = nullptr;
    const auto size = effect->dispatcher (effect, effGetChunk, 1, 0, &state, 0.0f);
    assert (size > 0 && state);
    const auto* begin = static_cast<const uint8_t*> (state);
    const std::vector<uint8_t> saved (begin, begin + size);
    effect->setParameter (effect, 98, 0.0f);
    load (effect, saved);
    assert (plugin.snapshotParams().op[3].ar == 13);
    assert (near (effect->getParameter (effect, 98), 18.0f / 31.0f));
    std::puts ("PASS  Legacy and current chunks restore canonical values, including over stale envelope views");
}
} // namespace

int main()
{
    auto* effect = VSTPluginMain (host);
    assert (effect && effect->numParams == 102);
    effect->dispatcher (effect, effOpen, 0, 0, nullptr, 0.0f);
    const auto& plugin = *static_cast<OpArcadePlugin*> (effect->object);
    testFactoryPrograms (effect, plugin);
    testAutomation (effect, plugin);
    testSavedState (effect, plugin);
    effect->dispatcher (effect, effClose, 0, 0, nullptr, 0.0f);
}
