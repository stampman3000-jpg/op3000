// Render the December 2026 noise audit with the production DSP and factory programs.
#include "../bridge/OpArcadePresets.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
using namespace oparcade;

constexpr int kSampleRate = 44100;
constexpr int kBlockSize = 128;
constexpr int kNoteOff = kSampleRate * 3 / 2;
constexpr int kLength = kSampleRate * 7 / 2;

struct Stereo
{
    explicit Stereo (int frames) : left (frames), right (frames) {}
    std::vector<float> left, right;
};

SynthParams factory (std::string_view name)
{
    int count = 0;
    const auto* presets = factoryPresets (count);
    const auto* end = presets + count;
    const auto* found = std::find_if (presets, end, [name] (const ArcadePreset& preset) {
        return preset.name == name;
    });
    if (found == end) throw std::runtime_error ("Missing factory program");
    return found->p;
}

Stereo render (const SynthParams& p, int note, int frames = kLength, int block = kBlockSize,
               int skippedSlots = 0, int secondNote = -1, int sampleRate = kSampleRate)
{
    OpArcadeEngine engine;
    engine.prepare (sampleRate);
    if (secondNote >= 0) engine.noteOn (note, 0.90f, p);

    // Consume allocation ages without audible notes. AR 1 starts at silence and key-off
    // happens before any samples are rendered, so the dummy voices go straight to Off.
    SynthParams prime = p;
    prime.macroAtt = 0.0f;
    for (auto& op : prime.op) op.ar = 1;
    for (int i = 0; i < skippedSlots; ++i)
    {
        engine.noteOn (24 + i, 0.90f, prime);
        engine.noteOff (24 + i);
    }
    engine.noteOn (secondNote >= 0 ? secondNote : note, 0.90f, p);

    Stereo sound (frames);
    for (int pos = 0; pos < frames;)
    {
        if (pos == kNoteOff)
        {
            engine.noteOff (note);
            if (secondNote >= 0) engine.noteOff (secondNote);
        }
        const int end = pos < kNoteOff ? std::min (frames, kNoteOff) : frames;
        const int n = std::min (block, end - pos);
        engine.render (sound.left.data() + pos, sound.right.data() + pos, n, p, 120.0);
        pos += n;
    }
    return sound;
}

void putLe (std::ostream& out, uint32_t value, int bytes)
{
    for (int n = 0; n < bytes; ++n)
        out.put (static_cast<char> ((value >> (8 * n)) & 0xffu));
}

void writeWav (const std::filesystem::path& path, const Stereo& sound)
{
    std::ofstream out;
    out.exceptions (std::ios::failbit | std::ios::badbit);
    out.open (path, std::ios::binary);
    const auto dataBytes = static_cast<uint32_t> (sound.left.size()) * 4;
    out.write ("RIFF", 4); putLe (out, 36 + dataBytes, 4);
    out.write ("WAVEfmt ", 8); putLe (out, 16, 4);
    putLe (out, 1, 2); putLe (out, 2, 2);       // Integer PCM, stereo
    putLe (out, kSampleRate, 4); putLe (out, kSampleRate * 4, 4);
    putLe (out, 4, 2); putLe (out, 16, 2);      // Four bytes per frame, 16 bits per sample
    out.write ("data", 4); putLe (out, dataBytes, 4);
    auto writeSample = [&out] (float x) {
        if (! std::isfinite (x)) throw std::runtime_error ("Non-finite sample");
        putLe (out, static_cast<uint16_t> (std::lround (std::clamp (x, -1.0f, 1.0f) * 32767)), 2);
    };
    for (size_t i = 0; i < sound.left.size(); ++i)
    {
        writeSample (sound.left[i]);
        writeSample (sound.right[i]);
    }
    out.close();
}

struct Stats
{
    double rms, mean, peak;
};

Stats stats (const std::vector<float>& samples, double start, double end,
             const std::vector<float>* reference = nullptr)
{
    const int first = static_cast<int> (start * kSampleRate);
    const int last = static_cast<int> (end * kSampleRate);
    double sum = 0.0, squares = 0.0, peak = 0.0;
    for (int i = first; i < last; ++i)
    {
        const double x = samples[i] - (reference ? (*reference)[i] : 0.0);
        sum += x;
        squares += x * x;
        peak = std::max (peak, std::abs (x));
    }
    return { std::sqrt (squares / (last - first)), sum / (last - first), peak };
}

void printClip (const std::filesystem::path& dir, const char* name, int note,
                const SynthParams& p, const SynthParams& reference)
{
    const auto sound = render (p, note);
    const auto control = render (reference, note);
    writeWav (dir / name, sound);
    const auto held = stats (sound.left, 1.0, 1.5);
    std::printf ("%s: peak %.5f, attack %.5f, held %.5f, release %.5f, held mean %+.6f, delta %.5f\n",
                 name, std::max (stats (sound.left, 0.0, 3.5).peak, stats (sound.right, 0.0, 3.5).peak),
                 stats (sound.left, 0.0, 0.12).rms, held.rms, stats (sound.left, 1.5, 1.75).rms,
                 held.mean, stats (sound.left, 0.0, 1.5, &control.left).rms);
}

void probeOpm()
{
    auto p = factory ("Init Pure Sine");
    p.opmNoise = 22;
    auto off = p;
    off.opmNoise = 0;
    constexpr int frames = kSampleRate / 4;
    for (int slot = 0; slot < 8; ++slot)
    {
        const auto on = render (p, 60, frames, kBlockSize, slot);
        const auto tone = render (off, 60, frames, kBlockSize, slot);
        const auto delta = stats (on.left, 0.0, 0.25, &tone.left).rms;
        std::printf ("OPM slot %d: noise on/off RMS delta %.6f\n", slot, delta);
        if (delta < 0.10) throw std::runtime_error ("An OPM slot is missing OP4 noise");
    }

    for (int sampleRate : { 44100, 48000 })
    {
        for (int chipMode : { 0, 2 })
        {
            auto filtered = p;
            filtered.chipMode = chipMode;
            filtered.filtCut = 0.8f;
            auto clean = filtered;
            clean.opmNoise = 0;
            const int slots = chipMode == 0 ? 8 : 6;
            for (int slot = 0; slot < slots; ++slot)
            {
                const auto on = render (filtered, 60, frames, kBlockSize, slot, -1, sampleRate);
                const auto tone = render (clean, 60, frames, kBlockSize, slot, -1, sampleRate);
                if (stats (on.left, 0.0, 0.25, &tone.left).rms < 0.10)
                    throw std::runtime_error ("A filtered OPM or HYBRID slot is missing OP4 noise");
            }
        }
    }
    std::puts ("Filtered OPM and HYBRID noise was audible in every slot at 44.1 and 48 kHz.");

    auto opn2 = p;
    opn2.chipMode = 1;
    auto cleanOpn2 = opn2;
    cleanOpn2.opmNoise = 0;
    if (render (opn2, 60, frames).left != render (cleanOpn2, 60, frames).left)
        throw std::runtime_error ("OPM Noise affected OPN2-only output");

    const auto twoAt128 = render (p, 60, frames, 128, 6, 67);
    const auto twoAt64 = render (p, 60, frames, 64, 6, 67);
    std::printf ("OPM slots 0 + 7: 128 vs 64 frame RMS delta %.6f\n",
                 stats (twoAt128.left, 0.0, 0.25, &twoAt64.left).rms);
    if (twoAt128.left != twoAt64.left || twoAt128.right != twoAt64.right)
        throw std::runtime_error ("OPM polyphonic noise depends on render block size");

    auto fast = p;
    fast.lfoSpeed = 1.0f;
    const auto a = render (p, 60, frames);
    const auto b = render (fast, 60, frames);
    std::printf ("OPM with zero LFO depths: speed-only RMS delta %.6f before wrap, %.6f after\n",
                 stats (a.left, 0.0, 0.05, &b.left).rms, stats (a.left, 0.10, 0.25, &b.left).rms);
    if (a.left != b.left || a.right != b.right)
        throw std::runtime_error ("LFO changed the OPM noise sequence");

    auto merge = factory ("Capcom Brass (OPM)");
    merge.opmNoise = 22;
    auto edited = merge;
    edited.feedback = 0;
    edited.op[0].mul = 11;
    edited.op[1].mul = 9;
    edited.op[2].mul = 7;
    const auto original = render (merge, 60);
    const auto rerouted = render (edited, 60);
    std::printf ("ALG 3 with OPM noise: OP1–3 ratio and feedback edits RMS delta %.6f\n",
                 stats (original.left, 0.0, 1.5, &rerouted.left).rms);
}

void probePsg (int note)
{
    constexpr float invRate = 1.0f / kSampleRate;
    constexpr float decay = 0.16f; // Arcade Noise Perc
    const float tau = PsgVoice::envelopeSeconds (decay);
    const float coefficient = std::exp (-invRate / tau);
    const float attack = PsgVoice::noiseAttackCoefficient (invRate);
    constexpr int wave = PsgVoice::kNoiseWave;
    PsgVoice psg;
    psg.hz = 440.0f * std::exp2 ((note - 69) / 12.0f);
    psg.keyOn (true);
    std::vector<float> samples (kSampleRate);
    for (float& sample : samples) sample = psg.tick (invRate, wave, coefficient, attack);
    const auto firstLow = std::find_if (samples.begin(), samples.end(), [] (float x) { return x < 0.0f; });
    const auto firstHigh = std::find_if (firstLow, samples.end(), [] (float x) { return x > 0.0f; });
    const double earlyRms = stats (samples, 0.02, 0.08).rms;
    const double lateRms = stats (samples, 0.75, 1.0).rms;
    std::printf ("Raw PSG note %d: clock %.1f Hz, first low %.2f ms, next high %.2f ms, "
                 "held RMS %.5f / %.5f\n", note, psg.hz * 12.0f,
                 (firstLow - samples.begin()) * 1000.0 / kSampleRate,
                 (firstHigh - samples.begin()) * 1000.0 / kSampleRate,
                 earlyRms, lateRms);
    if (firstHigh - firstLow > kSampleRate / 500 || std::abs (samples.front()) > 0.02f
        || earlyRms < 0.10 || lateRms != 0.0 || ! psg.isSilent (wave))
        throw std::runtime_error ("PSG noise onset or held decay regressed");

    psg.keyOn (true);
    for (int i = 0; i < kSampleRate / 1000; ++i) psg.tick (invRate, wave, coefficient, attack);
    const float level = psg.noiseEnv;
    psg.keyOff();
    const float released = psg.tick (invRate, wave, coefficient, attack);
    if (level < 0.5f || std::abs (released) >= 0.65f * level)
        throw std::runtime_error ("PSG noise failed to retrigger or respond to an early key-up");
}
} // namespace

int main (int argc, char** argv)
{
    if (argc != 2)
    {
        std::fprintf (stderr, "Usage: %s output-directory\n", argv[0]);
        return 1;
    }

    try
    {
        const std::filesystem::path dir (argv[1]);
        std::filesystem::create_directories (dir);

        const auto arcade = factory ("Arcade Noise Perc");
        auto clean = arcade;
        clean.opmNoise = 0;
        clean.psgMix = 0.0f;
        printClip (dir, "arcade-noise-perc.wav", 48, arcade, clean);

        const auto brass = factory ("Capcom Brass (OPM)");
        auto opm = brass;
        opm.opmNoise = 22;
        printClip (dir, "capcom-brass-opm-noise.wav", 60, opm, brass);

        const auto chiptune = factory ("Chiptune Stack (HYB)");
        auto psg = chiptune;
        psg.psgWave = 4;
        printClip (dir, "chiptune-stack-psg-noise.wav", 48, psg, chiptune);

        const auto shimmer = factory ("Shimmer Pad (HYB)");
        auto lfo = shimmer;
        lfo.lfoWave = 3;
        printClip (dir, "shimmer-pad-lfo-noise.wav", 60, lfo, shimmer);

        probeOpm();
        probePsg (36);
        probePsg (60);
    }
    catch (const std::exception& error)
    {
        std::fprintf (stderr, "Noise audit: %s\n", error.what());
        return 1;
    }
}
