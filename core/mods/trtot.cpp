// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// TR T0T's rules (trtot.h), on plain numbers. The model they're tested against: tools/docs/trtot_model.py.

#include "trtot.h"

#if MT_HAS_TRTOT

#include "modsSdram.h"

#include <cstdio>
#include <cstring>

namespace mods
{
namespace trtot
{

namespace
{

constexpr uint8_t kMicro = 48; // microsteps a step

const char* const kShortNames[kNames] = { "KD", "SN", "CP", "RS", "CH", "OH", "LT",
                                          "MT", "HT", "CY", "RD", "CB", "SH", "PC" };
const char* const kLongNames[kNames] = { "Kick",    "Snare",    "Clap",     "Rimshot", "Closed hat",
                                         "Open hat", "Low tom", "Mid tom",  "High tom", "Crash",
                                         "Ride",     "Cowbell", "Shaker",   "Perc" };
const char* const kSpeedNames[kSpeeds] = { "Normal", "Half", "Quarter", "Triplet", "Half trip" };
const char* const kLayoutNames[kLayouts] = { "Own tracks", "Fewest" };

// The gap between the beat's steps, in pattern steps, as num / den
const uint8_t kGapNum[kSpeeds] = { 1, 2, 4, 4, 8 };
const uint8_t kGapDen[kSpeeds] = { 1, 1, 1, 3, 3 };

// Each Name's defaults (docs/mt/TRTOT_PLAN.md 4.5). PERC: CE's pad pairs (isSynthPercSectionBegin), the
// accent the pair's other note; 0 for none. MIDI: General MIDI's drum map.
const uint8_t kPercSound[kNames] = { 60, 62, 70, 71, 64, 66, 48, 57, 72, 68, 69, 71, 70, 70 };
const uint8_t kPercAccent[kNames] = { 61, 63, 71, 0, 65, 67, 0, 0, 0, 69, 0, 0, 0, 71 };
const uint8_t kGmSound[kNames] = { 36, 38, 39, 37, 42, 46, 45, 47, 50, 49, 51, 56, 70, 75 };

// A new project's kit: the names the ready-made beats use most (the plan's section 6)
const uint8_t kDefaultKit[kRows] = { nameKD, nameSN, nameCP, nameRS, nameCH, nameOH, nameRD, nameSH };

// The ready-made beats: tools/docs/trtot_beats.py writes them. A lane's steps: X 100, x 70, g 40, - none.
struct Lane
{
    uint8_t name;
    const char* steps;
};
struct Beat
{
    const char* name;
    uint8_t id; // what a project keeps: never changes, whatever the list's order
    uint8_t length;
    uint8_t lanes;
    Lane lane[8];
};
struct BeatFx // a hit's FX 2: FX 1 is a Slice row's slice
{
    uint8_t beat; // Beat::id
    uint8_t name;
    uint8_t step;
    uint8_t type;
    uint8_t value;
};
#include "trtot_beats.inc"
static_assert(sizeof(kBeatTable) / sizeof(kBeatTable[0]) == kBeats, "trtot_beats.inc and kBeats");

uint8_t clampTo(int v, int lo, int hi)
{
    return static_cast<uint8_t>(v < lo ? lo : v > hi ? hi : v);
}

uint8_t bytesFor(uint8_t length)
{
    return static_cast<uint8_t>((length + 7) / 8);
}

} // namespace

const char* shortName(uint8_t name)
{
    return kShortNames[name < kNames ? name : 0];
}

const char* longName(uint8_t name)
{
    return kLongNames[name < kNames ? name : 0];
}

const char* speedName(uint8_t speed)
{
    return kSpeedNames[speed < kSpeeds ? speed : 0];
}

const char* layoutName(uint8_t layout)
{
    return kLayoutNames[layout < kLayouts ? layout : 0];
}

void setDefaults(Settings& s)
{
    memset(&s, 0, sizeof(s));
    s.speed = speedNormal;
    s.layout = layoutOwn;
    s.sampleAccent = kSampleAccentDefault;
    // No instrument yet, 16 empty steps
    for (uint8_t r = 0; r < kRows; r++)
    {
        Row& row = s.row[r];
        row.name = kDefaultKit[r];
        row.instrument = 0;
        row.sound = kOneShotNote;
        row.track = kTrackAuto;
        row.length = 16;
        row.velocity = kMaxVelocity;
    }
}

// ---- the grid ----------------------------------------------------------------------------------

void setAccent(Settings& s, uint8_t r, uint8_t i, bool on)
{
    const uint8_t bit = static_cast<uint8_t>(1u << (i % 8));
    s.accent[r][i / 8] = static_cast<uint8_t>(on ? s.accent[r][i / 8] | bit : s.accent[r][i / 8] & ~bit);
}

bool hasHits(const Settings& s, uint8_t r)
{
    for (uint8_t i = 0; i < s.row[r].length; i++)
    {
        const uint8_t c = s.step[r][i];
        if (c != 0 && (c & kMuted) == 0)
        {
            return true;
        }
    }
    return false;
}

void noteKey(Settings& s, uint8_t r, uint8_t i)
{
    uint8_t& c = s.step[r][i];
    if (c & kMuted)
    {
        c = static_cast<uint8_t>(c & ~kMuted);
    }
    else if (c == 0)
    {
        c = s.row[r].velocity ? s.row[r].velocity : kMaxVelocity;
        setAccent(s, r, i, false);
    }
    else if (!accentAt(s, r, i))
    {
        c = kMaxVelocity;
        setAccent(s, r, i, true);
    }
    else
    {
        c = 0;
        setAccent(s, r, i, false);
    }
}

void muteKey(Settings& s, uint8_t r, uint8_t i)
{
    uint8_t& c = s.step[r][i];
    if (c != 0)
    {
        c = static_cast<uint8_t>(c ^ kMuted);
    }
}

void clearStep(Settings& s, uint8_t r, uint8_t i)
{
    s.step[r][i] = 0;
    setAccent(s, r, i, false);
    memset(s.fx[r][i], 0, 4);
}

void setVelocity(Settings& s, uint8_t r, uint8_t i, uint8_t velocity)
{
    if (velocity == 0)
    {
        s.step[r][i] = 0;
        setAccent(s, r, i, false);
        return;
    }
    const bool accent = velocity >= kAccentVelocity;
    if (velocity > kMaxVelocity)
    {
        velocity = kMaxVelocity;
    }
    s.step[r][i] = static_cast<uint8_t>((s.step[r][i] & kMuted) | velocity);
    setAccent(s, r, i, accent);
    s.row[r].velocity = velocity;
}

uint8_t velocityValue(const Settings& s, uint8_t r, uint8_t i)
{
    return accentAt(s, r, i) ? kAccentVelocity : static_cast<uint8_t>(s.step[r][i] & ~kMuted);
}

uint8_t longest(const Settings& s)
{
    uint8_t n = 1;
    for (const Row& row : s.row)
    {
        n = row.length > n ? row.length : n;
    }
    return n;
}

void takeOwnLengths(const Settings& s, uint8_t (&own)[kRows])
{
    const uint8_t beat = longest(s);
    for (uint8_t r = 0; r < kRows; r++)
    {
        own[r] = s.row[r].length < beat ? s.row[r].length : 0;
    }
}

void setBeatLength(Settings& s, const uint8_t (&own)[kRows], uint8_t length)
{
    length = clampTo(length, 1, kMaxLength);
    for (uint8_t r = 0; r < kRows; r++)
    {
        s.row[r].length = own[r] != 0 && own[r] < length ? own[r] : length;
    }
}

void setRowLength(Settings& s, uint8_t (&own)[kRows], uint8_t r, uint8_t length)
{
    const uint8_t before = longest(s);
    s.row[r].length = clampTo(length, 1, kMaxLength);
    const uint8_t beat = longest(s);
    if (beat != before) // the beat's length is another: every row's is what it plays now
    {
        takeOwnLengths(s, own);
        return;
    }
    own[r] = s.row[r].length < beat ? s.row[r].length : 0;
}

bool canDuplicate(const Settings& s)
{
    return longest(s) <= kMaxLength / 2;
}

bool duplicateBeat(Settings& s, uint8_t (&own)[kRows])
{
    if (!canDuplicate(s))
    {
        return false;
    }
    const uint8_t beat = longest(s);
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (s.row[r].length != beat)
        {
            continue;
        }
        for (uint8_t i = 0; i < beat; i++)
        {
            s.step[r][beat + i] = s.step[r][i];
            setAccent(s, r, static_cast<uint8_t>(beat + i), accentAt(s, r, i));
            memcpy(s.fx[r][beat + i], s.fx[r][i], 4);
        }
        s.row[r].length = static_cast<uint8_t>(2 * beat);
    }
    takeOwnLengths(s, own);
    return true;
}

// ---- Humanize ----------------------------------------------------------------------------------

uint8_t highestHumanize(const Settings& s)
{
    uint8_t n = 0;
    for (const uint8_t percent : s.humanize)
    {
        n = percent > n ? percent : n;
    }
    return n;
}

void takeOwnHumanize(const Settings& s, uint8_t (&own)[kRows])
{
    const uint8_t all = highestHumanize(s);
    for (uint8_t r = 0; r < kRows; r++)
    {
        own[r] = s.humanize[r] < all ? s.humanize[r] : kFollows;
    }
}

namespace
{
void keepSeed(Settings& s, uint8_t seed)
{
    if (highestHumanize(s) == 0)
    {
        s.humanizeSeed = 0;
    }
    else if (s.humanizeSeed == 0)
    {
        s.humanizeSeed = seed ? seed : 1;
    }
}
} // namespace

void setAllHumanize(Settings& s, const uint8_t (&own)[kRows], uint8_t percent, uint8_t seed)
{
    percent = clampTo(percent, 0, kMaxHumanize);
    for (uint8_t r = 0; r < kRows; r++)
    {
        s.humanize[r] = own[r] < percent ? own[r] : percent; // kFollows is over every percentage
    }
    keepSeed(s, seed);
}

void setRowHumanize(Settings& s, uint8_t (&own)[kRows], uint8_t r, uint8_t percent, uint8_t seed)
{
    const uint8_t before = highestHumanize(s);
    s.humanize[r] = clampTo(percent, 0, kMaxHumanize);
    const uint8_t all = highestHumanize(s);
    keepSeed(s, seed);
    if (all != before) // All's percentage is another: every row's own is what it has now
    {
        takeOwnHumanize(s, own);
        return;
    }
    own[r] = s.humanize[r] < all ? s.humanize[r] : kFollows;
}

// ---- the kit -----------------------------------------------------------------------------------

uint8_t defaultSound(uint8_t name, uint8_t kind, uint8_t r, uint8_t slices)
{
    name = name < kNames ? name : 0;
    switch (kind)
    {
    case kindPerc: return kPercSound[name];
    case kindMidi: return kGmSound[name];
    case kindBeatSlice:
    case kindSlice: return slices ? static_cast<uint8_t>(r < slices ? r : slices - 1) : 0;
    default: return kOneShotNote;
    }
}

int16_t defaultAccent(uint8_t name, uint8_t kind)
{
    name = name < kNames ? name : 0;
    if (kind == kindPerc && kPercAccent[name])
    {
        return kPercAccent[name];
    }
    return -1;
}

namespace
{
uint8_t kindOf(uint8_t instrument, const Instrument* instruments)
{
    return instrument ? instruments[instrument - 1].kind : static_cast<uint8_t>(kindNote);
}

uint8_t keptSound(uint8_t sound, const Instrument& in)
{
    if (in.kind == kindBeatSlice || in.kind == kindSlice)
    {
        return in.slices && sound >= in.slices ? static_cast<uint8_t>(in.slices - 1) : sound;
    }
    return sound > 127 ? 127 : sound;
}
} // namespace

void setInstrument(Settings& s, uint8_t r, uint8_t instrument, const Instrument* instruments)
{
    Row& row = s.row[r];
    if (instrument > kInstruments)
    {
        instrument = 0;
    }
    const uint8_t before = row.instrument;
    row.instrument = instrument;
    if (instrument == 0)
    {
        return;
    }
    const Instrument& in = instruments[instrument - 1];
    if (before == 0 || kindOf(before, instruments) != in.kind)
    {
        row.sound = defaultSound(row.name, in.kind, r, in.slices);
        const int16_t accent = defaultAccent(row.name, in.kind);
        row.accentInstrument = accent >= 0 ? instrument : 0;
        row.accentSound = accent >= 0 ? static_cast<uint8_t>(accent) : 0;
        return;
    }
    row.sound = keptSound(row.sound, in);
    if (row.accentInstrument == before)
    {
        row.accentInstrument = instrument; // the accent was the row's other sound: it moves along
        row.accentSound = keptSound(row.accentSound, in);
    }
}

void setAccentInstrument(Settings& s, uint8_t r, uint8_t instrument, const Instrument* instruments)
{
    Row& row = s.row[r];
    if (instrument > kInstruments)
    {
        instrument = 0;
    }
    const uint8_t before = row.accentInstrument;
    row.accentInstrument = instrument;
    if (instrument == 0)
    {
        row.accentSound = 0;
        return;
    }
    const Instrument& in = instruments[instrument - 1];
    if (before == 0 || kindOf(before, instruments) != in.kind)
    {
        const int16_t accent = defaultAccent(row.name, in.kind);
        row.accentSound = accent >= 0 ? static_cast<uint8_t>(accent) : defaultSound(row.name, in.kind, r, in.slices);
        return;
    }
    row.accentSound = keptSound(row.accentSound, in);
}

void setName(Settings& s, uint8_t r, uint8_t name, const Instrument* instruments)
{
    Row& row = s.row[r];
    row.name = name < kNames ? name : 0;
    if (row.instrument)
    {
        const Instrument& in = instruments[row.instrument - 1];
        row.sound = defaultSound(row.name, in.kind, r, in.slices);
        if (row.accentInstrument == row.instrument || row.accentInstrument == 0)
        {
            const int16_t accent = defaultAccent(row.name, in.kind);
            row.accentInstrument = accent >= 0 ? row.instrument : 0;
            row.accentSound = accent >= 0 ? static_cast<uint8_t>(accent) : 0;
        }
    }
}

bool sampleRow(const Row& row, const Instrument* instruments)
{
    return (row.instrument && instruments[row.instrument - 1].sample) ||
           (row.accentInstrument && instruments[row.accentInstrument - 1].sample);
}

int16_t noteFor(const Instrument& instrument, uint8_t sound, uint8_t middleC, int16_t& slice)
{
    slice = -1;
    const uint8_t last = instrument.slices ? static_cast<uint8_t>(instrument.slices - 1) : 0;
    switch (instrument.kind)
    {
    case kindMidi:
    {
        const int note = sound + 12 * (static_cast<int>(middleC) - 2);
        return note < 0 ? 0 : note > 127 ? 127 : note;
    }
    case kindBeatSlice: return static_cast<int16_t>(kFirstBeatSliceNote + (sound < last ? sound : last));
    case kindSlice: slice = sound < last ? sound : last; return kOneShotNote;
    default: return sound > 127 ? 127 : sound;
    }
}

// ---- placing the rows and writing the steps -----------------------------------------------------

namespace
{
bool freeFrom(const bool* taken, uint8_t from, uint8_t top)
{
    for (uint8_t t = from; t < top; t++)
    {
        if (!taken[t])
        {
            return true;
        }
    }
    return false;
}
} // namespace

void place(const Settings& s, const Instrument* instruments, uint8_t firstTrack, Placement& out)
{
    bool taken[kTracks] = {};
    constexpr uint8_t kAuto = 0xFF;
    for (uint8_t r = 0; r < kRows; r++)
    {
        const Row& row = s.row[r];
        out.track[r] = -1;
        if (row.track == kTrackOff)
        {
            out.status[r] = statusOff;
        }
        else if (row.instrument == 0)
        {
            out.status[r] = statusNoInstrument;
        }
        else if (!hasHits(s, r))
        {
            out.status[r] = statusNoHits;
        }
        else if (row.track >= 2)
        {
            const uint8_t t = static_cast<uint8_t>(row.track - 2);
            if (t >= kTracks || (sampleRow(row, instruments) && t >= kSampleTracks))
            {
                out.status[r] = statusSampleHigh;
            }
            else
            {
                out.status[r] = statusOnTrack;
                out.track[r] = static_cast<int8_t>(t);
                taken[t] = true;
            }
        }
        else
        {
            out.status[r] = kAuto;
        }
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (out.status[r] != kAuto)
        {
            continue;
        }
        const uint8_t top = sampleRow(s.row[r], instruments) ? kSampleTracks : kTracks;
        const bool high = top == kSampleTracks &&
                          freeFrom(taken, firstTrack > kSampleTracks ? firstTrack : kSampleTracks, kTracks);
        if (s.layout == layoutFewest)
        {
            out.status[r] = freeFrom(taken, firstTrack, top) ? statusShared : high ? statusSampleHigh : statusNoTrack;
            continue;
        }
        out.status[r] = high ? statusSampleHigh : statusNoTrack;
        for (uint8_t t = firstTrack; t < top; t++)
        {
            if (!taken[t])
            {
                out.status[r] = statusOnTrack;
                out.track[r] = static_cast<int8_t>(t);
                taken[t] = true;
                break;
            }
        }
    }
}

int8_t micromoveFor(uint8_t want)
{
    if (want == 0)
    {
        return -1;
    }
    if (want > kMicro - 1)
    {
        want = kMicro - 1;
    }
    for (int m = 0; m <= 100; m++)
    {
        if (1 + (m + 1) * 47 / 100 >= want)
        {
            return static_cast<int8_t>(m);
        }
    }
    return 100;
}

uint8_t stepVolume(const Instrument& in, uint8_t velocity)
{
    if (in.kind == kindMidi)
    {
        constexpr int kMost = 127; // CE plays V * 127 / 100
        const int own = in.volume <= kMost ? in.volume : kMost;
        const int v = (own * velocity + kMost / 2) / kMost;
        return static_cast<uint8_t>(v >= 1 ? v : own ? 1 : 0);
    }
    if (!in.sample)
    {
        return velocity;
    }
    const int v = static_cast<int>(in.volume) - (kMaxVelocity - velocity) / 2;
    return static_cast<uint8_t>(v >= 1 ? v : in.volume ? 1 : 0);
}

uint8_t accentVolume(const Instrument& in, uint8_t sampleAccent)
{
    if (!in.sample)
    {
        return kMaxVelocity;
    }
    const int v = static_cast<int>(in.volume) + sampleAccent;
    return static_cast<uint8_t>(in.volume == 0 ? 0 : v > kMaxVelocity ? kMaxVelocity : v);
}

namespace
{
uint8_t velocityAt(const Settings& s, uint8_t r, uint16_t k)
{
    const uint8_t c = s.step[r][k % s.row[r].length];
    return (c & kMuted) ? 0 : c;
}

Written written(const Settings& s, uint8_t r, uint16_t k, const Instrument* instruments, uint8_t middleC,
                int8_t m)
{
    const Row& row = s.row[r];
    const uint8_t i = static_cast<uint8_t>(k % row.length);
    const uint8_t v = velocityAt(s, r, k);
    uint8_t instrument = row.instrument;
    uint8_t sound = row.sound;
    int8_t volume = v == kMaxVelocity ? -1 : static_cast<int8_t>(stepVolume(instruments[instrument - 1], v));
    if (accentAt(s, r, i))
    {
        if (row.accentInstrument)
        {
            instrument = row.accentInstrument;
            sound = row.accentSound;
        }
        else
        {
            volume = static_cast<int8_t>(accentVolume(instruments[instrument - 1], s.sampleAccent));
        }
    }
    Written w;
    int16_t slice = -1;
    w.note = static_cast<int8_t>(noteFor(instruments[instrument - 1], sound, middleC, slice));
    w.instrument = static_cast<int8_t>(instrument - 1);
    w.volume = volume;
    w.micromove = m;
    memcpy(w.fx, s.fx[r][i], 4);
    if (instruments[row.instrument - 1].kind == kindSlice)
    {
        w.fx[0] = kFxNone; // a Slice row's FX 1 is its slice
        w.fx[1] = 0;
    }
    if (slice >= 0)
    {
        w.fx[0] = kFxSlice;
        w.fx[1] = static_cast<uint8_t>(slice);
    }
    return w;
}
} // namespace

namespace
{
constexpr uint64_t bitsOf(const uint8_t* fx, size_t count)
{
    uint64_t bits = 0;
    for (size_t i = 0; i < count; i++)
    {
        bits |= 1ull << fx[i];
    }
    return bits;
}
constexpr uint64_t kHolds = bitsOf(kHoldingFx, sizeof(kHoldingFx));
constexpr uint64_t kHoldsOnSynth = kHolds | bitsOf(kHoldingSynthFx, sizeof(kHoldingSynthFx));

bool rolls(const Written& w)
{
    constexpr uint8_t kPeriods = 9; // CE's ROLL_PERIOD_MAX + 1: period 0 is no Roll
    return (w.fx[0] == kFxRoll && w.fx[1] % kPeriods != 0) || (w.fx[2] == kFxRoll && w.fx[3] % kPeriods != 0);
}

bool held(const Written& w, const Instrument& in)
{
    const uint64_t holds = in.sample || in.kind == kindMidi ? kHolds : kHoldsOnSynth;
    return (w.fx[0] < 64 && (holds >> w.fx[0] & 1)) || (w.fx[2] < 64 && (holds >> w.fx[2] & 1));
}

// Row r's move at the beat's step k, in microsteps from -reach to +reach, each as likely
int moveOf(uint8_t seed, uint8_t r, uint16_t k, uint8_t percent)
{
    uint32_t x = static_cast<uint32_t>(seed) << 16 | static_cast<uint32_t>(r) << 8 | k;
    x = (x ^ 0x9E3779B9u) * 0x85EBCA6Bu;
    x = (x ^ x >> 13) * 0xC2B2AE35u;
    x = (x ^ x >> 16) & 0xFFFF;
    const int reach = humanizeReach(percent);
    return static_cast<int>(x * static_cast<uint32_t>(2 * reach + 1) >> 16) - reach;
}
} // namespace

uint8_t mutedRows(const Settings& s)
{
    uint8_t bits = 0;
    for (uint8_t r = 0; r < kRows; r++)
    {
        bits = static_cast<uint8_t>(bits | (s.row[r].muted ? 1u << r : 0u));
    }
    return bits;
}

void trackNames(uint16_t tracks, char* out, size_t size)
{
    const bool one = (tracks & (tracks - 1)) == 0;
    int at = snprintf(out, size, one ? "Track" : "Tracks");
    const char* before = " ";
    for (int t = 0; t < kTracks && at >= 0 && static_cast<size_t>(at) < size; t++)
    {
        if (!(tracks >> t & 1))
        {
            continue;
        }
        int last = t;
        while (last + 1 < kTracks && (tracks >> (last + 1) & 1))
        {
            last++;
        }
        last = last - t >= 2 ? last : t; // two side by side read better as "1, 2"
        at += last > t ? snprintf(out + at, size - static_cast<size_t>(at), "%s%d-%d", before, t + 1, last + 1)
                       : snprintf(out + at, size - static_cast<size_t>(at), "%s%d", before, t + 1);
        before = ", ";
        t = last;
    }
}

uint16_t fill(const Settings& s, const Instrument* instruments, uint8_t middleC, uint8_t firstTrack,
              const uint8_t* region, ClearTrack clear, WriteStep write, void* ctx, uint16_t& leftOut,
              uint8_t silent, bool noteOffs, RowTracks* rowTracks)
{
    if (rowTracks != nullptr)
    {
        memset(rowTracks, 0, sizeof(*rowTracks));
    }
    Placement p;
    place(s, instruments, firstTrack, p);
    const uint8_t speed = s.speed < kSpeeds ? s.speed : 0;
    const uint16_t num = kGapNum[speed];
    const uint16_t den = kGapDen[speed];
    uint8_t longestRegion = 0;
    bool taken[kTracks] = {};
    uint16_t tracks = 0;
    for (uint8_t t = 0; t < kTracks; t++)
    {
        longestRegion = region[t] > longestRegion ? region[t] : longestRegion;
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (p.status[r] == statusOnTrack)
        {
            taken[p.track[r]] = true;
            tracks = static_cast<uint16_t>(tracks | 1u << p.track[r]);
        }
    }
    // Two passes: the tracks first (Fewest's come from the hits), so each is cleared before it's written
    for (int pass = 0; pass < 2; pass++)
    {
        if (pass == 1)
        {
            for (uint8_t t = 0; t < kTracks; t++)
            {
                if ((tracks >> t & 1) && clear)
                {
                    clear(ctx, t);
                }
            }
        }
        leftOut = 0;
        int16_t last[kTracks]; // the last step written on each track
        for (int16_t& step : last)
        {
            step = -1;
        }
        int8_t rolling[kRows]; // the track of the row's last hit, if it has a Roll: its next hit goes there, to end it
        memset(rolling, -1, sizeof(rolling));
        for (uint16_t k = 0; k * num / den < longestRegion; k++)
        {
            const uint8_t step = static_cast<uint8_t>(k * num / den);
            const uint16_t frac = static_cast<uint16_t>(k * num % den);
            const int at = (2 * frac * kMicro + den) / (2 * den);
            const int next = (k + 1) * num / den;
            bool used[kTracks] = {}; // a hit of this k has the track, wherever it was written
            for (uint8_t r = 0; r < kRows; r++)
            {
                if ((p.status[r] != statusOnTrack && p.status[r] != statusShared) || velocityAt(s, r, k) == 0)
                {
                    continue;
                }
                const Written w = written(s, r, k, instruments, middleC, -1);
                int to = step;
                int late = at;
                if (s.humanize[r] != 0 && !held(w, instruments[w.instrument]))
                {
                    const int lands = step * kMicro + at + moveOf(s.humanizeSeed, r, k, s.humanize[r]);
                    to = lands >= 0 ? lands / kMicro : -1;
                    late = lands >= 0 ? lands % kMicro : 0;
                    if (to < 0 || (to > step && to == next) ||
                        (late > 0 && late + instruments[w.instrument].offset >= kMicro))
                    {
                        to = step;
                        late = at;
                    }
                }
                // Its row's track, or on Fewest the first that's free where it goes, else where it belongs
                uint8_t from = firstTrack;
                uint8_t top = sampleRow(s.row[r], instruments) ? kSampleTracks : kTracks;
                const bool own = p.status[r] == statusOnTrack;
                if (own)
                {
                    from = static_cast<uint8_t>(p.track[r]);
                    top = static_cast<uint8_t>(from + 1);
                }
                int t = -1;
                const int8_t u0 = rolling[r];
                if (u0 >= 0 && !used[u0] && region[u0] > step)
                {
                    t = u0;
                    if (to != step && (last[u0] >= to || region[u0] <= to))
                    {
                        to = step;
                        late = at;
                    }
                }
                for (uint8_t u = from; to != step && t < 0 && u < top; u++)
                {
                    if ((own || !taken[u]) && !used[u] && last[u] < to && region[u] > (to > step ? to : step))
                    {
                        t = u;
                    }
                }
                if (t < 0)
                {
                    if (to != step)
                    {
                        to = step;
                        late = at;
                    }
                    for (uint8_t u = from; t < 0 && u < top; u++)
                    {
                        if ((own || !taken[u]) && !used[u] && region[u] > step)
                        {
                            t = u;
                        }
                    }
                }
                const bool quiet = silent >> r & 1;
                if (t < 0)
                {
                    leftOut = static_cast<uint16_t>(leftOut + (!quiet && (!own || used[from]) ? 1 : 0));
                    if (rowTracks != nullptr && (!own || used[from]))
                    {
                        rowTracks->leftOut = static_cast<uint8_t>(rowTracks->leftOut | 1u << r);
                    }
                    continue;
                }
                used[t] = true;
                last[t] = static_cast<int16_t>(to);
                rolling[r] = static_cast<int8_t>(!own && rolls(w) ? t : -1);
                tracks = static_cast<uint16_t>(tracks | 1u << t);
                if (rowTracks != nullptr)
                {
                    rowTracks->tracks[r] = static_cast<uint16_t>(rowTracks->tracks[r] | 1u << t);
                }
                if (pass == 1 && write && (!quiet || noteOffs))
                {
                    Written out = quiet ? Written{ kNoteOff, -1, -1, -1, {} } : w;
                    out.micromove = micromoveFor(static_cast<uint8_t>(late));
                    write(ctx, static_cast<uint8_t>(t), static_cast<uint8_t>(to), out);
                }
            }
        }
    }
    return tracks;
}

// ---- the ready-made beats ----------------------------------------------------------------------

const char* beatName(uint8_t n)
{
    return n >= 1 && n <= kBeats ? kBeatTable[n - 1].name : "Custom";
}

uint8_t beatLength(uint8_t n)
{
    return n >= 1 && n <= kBeats ? kBeatTable[n - 1].length : 16;
}

void loadBeat(Settings& s, uint8_t n)
{
    if (n < 1 || n > kBeats)
    {
        return;
    }
    const Beat& b = kBeatTable[n - 1];
    memset(s.step, 0, sizeof(s.step));
    memset(s.accent, 0, sizeof(s.accent));
    memset(s.fx, 0, sizeof(s.fx));
    for (uint8_t r = 0; r < kRows; r++)
    {
        s.row[r].length = b.length;
        for (uint8_t l = 0; l < b.lanes; l++)
        {
            if (b.lane[l].name != s.row[r].name)
            {
                continue;
            }
            for (uint8_t i = 0; i < b.length; i++)
            {
                const char c = b.lane[l].steps[i];
                s.step[r][i] = c == 'X' ? 100 : c == 'x' ? 70 : c == 'g' ? 40 : 0;
            }
        }
    }
    for (const BeatFx& f : kBeatFx)
    {
        for (uint8_t r = 0; f.beat == b.id && r < kRows; r++)
        {
            if (s.row[r].name == f.name)
            {
                s.fx[r][f.step][2] = f.type;
                s.fx[r][f.step][3] = f.value;
            }
        }
    }
    s.beat = n;
}

uint8_t beatId(uint8_t n)
{
    return n == kSavedBeat ? kSavedBeatId : n >= 1 && n <= kBeats ? kBeatTable[n - 1].id : 0;
}

uint8_t beatOfId(uint8_t id)
{
    for (uint8_t n = 1; n <= kSavedBeat; n++)
    {
        if (beatId(n) == id)
        {
            return n;
        }
    }
    return 0;
}

// ---- the record and the library files ----------------------------------------------------------

void clamp(Settings& s)
{
    s.beat = s.beat <= kSavedBeat ? s.beat : 0;
    s.speed = s.speed < kSpeeds ? s.speed : 0;
    s.layout = s.layout < kLayouts ? s.layout : 0;
    s.page = s.page < 4 ? s.page : 0;
    s.sampleAccent = s.sampleAccent < kSampleAccents ? s.sampleAccent : kSampleAccentDefault;
    s.beatName[kNameSize - 1] = 0;
    s.kitName[kNameSize - 1] = 0;
    for (uint8_t& percent : s.humanize)
    {
        percent = percent <= kMaxHumanize ? percent : kMaxHumanize;
    }
    keepSeed(s, s.humanizeSeed);
    for (uint8_t r = 0; r < kRows; r++)
    {
        Row& row = s.row[r];
        row.name = row.name < kNames ? row.name : 0;
        row.instrument = row.instrument <= kInstruments ? row.instrument : 0;
        row.sound = row.sound <= 127 ? row.sound : 127;
        row.track = row.track <= kTracks + 1 ? row.track : kTrackAuto;
        row.length = clampTo(row.length, 1, kMaxLength);
        row.accentInstrument = row.accentInstrument <= kInstruments ? row.accentInstrument : 0;
        row.accentSound = row.accentSound <= 127 ? row.accentSound : 127;
        row.velocity = clampTo(row.velocity, 1, kMaxVelocity);
        row.muted = row.muted ? 1 : 0;
        for (uint8_t i = 0; i < kMaxLength; i++)
        {
            uint8_t& c = s.step[r][i];
            if ((c & ~kMuted) > kMaxVelocity || c == kMuted)
            {
                c = 0;
            }
        }
    }
}

namespace
{
// The grid after the head, row by row to each row's length: steps, accents, FX bits, then each FX
size_t encodeGrid(const Settings& s, uint8_t* out)
{
    uint8_t* p = out;
    for (uint8_t r = 0; r < kRows; r++)
    {
        memcpy(p, s.step[r], s.row[r].length);
        p += s.row[r].length;
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        const uint8_t n = bytesFor(s.row[r].length);
        memcpy(p, s.accent[r], n);
        if (s.row[r].length % 8) // bits past the length aren't kept
        {
            p[n - 1] = static_cast<uint8_t>(p[n - 1] & ((1u << (s.row[r].length % 8)) - 1));
        }
        p += n;
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        const uint8_t n = bytesFor(s.row[r].length);
        memset(p, 0, n);
        for (uint8_t i = 0; i < s.row[r].length; i++)
        {
            if (hasFx(s, r, i))
            {
                p[i / 8] = static_cast<uint8_t>(p[i / 8] | 1u << (i % 8));
            }
        }
        p += n;
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        for (uint8_t i = 0; i < s.row[r].length; i++)
        {
            if (hasFx(s, r, i))
            {
                memcpy(p, s.fx[r][i], 4);
                p += 4;
            }
        }
    }
    return static_cast<size_t>(p - out);
}

// The grid's size for these lengths, counting the FX its bits say (0 if it runs past `length`)
size_t gridSize(const uint8_t* lengths, const uint8_t* data, size_t length)
{
    size_t steps = 0;
    size_t bitBytes = 0;
    for (uint8_t r = 0; r < kRows; r++)
    {
        steps += lengths[r];
        bitBytes += bytesFor(lengths[r]);
    }
    const size_t fixed = steps + 2 * bitBytes;
    if (length < fixed)
    {
        return 0;
    }
    const uint8_t* bits = data + steps + bitBytes;
    size_t fx = 0;
    for (uint8_t r = 0; r < kRows; r++)
    {
        for (uint8_t i = 0; i < lengths[r]; i++)
        {
            fx += (bits[i / 8] >> (i % 8)) & 1;
        }
        bits += bytesFor(lengths[r]);
    }
    return fixed + 4 * fx;
}

void decodeGrid(const uint8_t* lengths, const uint8_t* data, Settings& s, const int8_t* rowOf)
{
    // rowOf: the settings' row each of the data's rows goes to (-1: none)
    const uint8_t* p = data;
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (rowOf[r] >= 0)
        {
            memcpy(s.step[rowOf[r]], p, lengths[r]);
        }
        p += lengths[r];
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (rowOf[r] >= 0)
        {
            memcpy(s.accent[rowOf[r]], p, bytesFor(lengths[r]));
        }
        p += bytesFor(lengths[r]);
    }
    const uint8_t* bits = p;
    for (uint8_t r = 0; r < kRows; r++)
    {
        p += bytesFor(lengths[r]);
    }
    for (uint8_t r = 0; r < kRows; r++)
    {
        for (uint8_t i = 0; i < lengths[r]; i++)
        {
            if ((bits[i / 8] >> (i % 8)) & 1)
            {
                if (rowOf[r] >= 0)
                {
                    memcpy(s.fx[rowOf[r]][i], p, 4);
                }
                p += 4;
            }
        }
        bits += bytesFor(lengths[r]);
    }
}

void putRow(const Row& row, uint8_t* p)
{
    p[0] = row.name;
    p[1] = row.instrument;
    p[2] = row.sound;
    p[3] = row.track;
    p[4] = static_cast<uint8_t>(row.length - 1);
    p[5] = row.accentInstrument;
    p[6] = row.accentSound;
}

void getRow(const uint8_t* p, Row& row)
{
    row.name = p[0];
    row.instrument = p[1];
    row.sound = p[2];
    row.track = p[3];
    row.length = static_cast<uint8_t>(p[4] + 1);
    row.accentInstrument = p[5];
    row.accentSound = p[6];
}

void clearGrid(Settings& s)
{
    memset(s.step, 0, sizeof(s.step));
    memset(s.accent, 0, sizeof(s.accent));
    memset(s.fx, 0, sizeof(s.fx));
}

constexpr uint8_t kMutedRow = 0x80; // in the record's Track byte: 0-17 leaves it free

// Sample accent is in the record's Layout byte, over its bit 0: 0 the default, else 1 + the value, so a record
// from before the setting reads as the default
uint8_t layoutByte(const Settings& s)
{
    const uint8_t accent = s.sampleAccent == kSampleAccentDefault ? 0 : static_cast<uint8_t>(1 + s.sampleAccent);
    return static_cast<uint8_t>((s.layout & 1) | accent << 1);
}

const char kKitMagic[4] = { 'T', 'T', 'K', '1' };
const char kBeatMagic[4] = { 'T', 'T', 'B', '1' };
constexpr uint8_t kFileVersion = 1;
} // namespace

size_t encode(const Settings& s, uint8_t* out)
{
    uint8_t* p = out;
    *p++ = beatId(s.beat);
    *p++ = s.speed;
    *p++ = layoutByte(s);
    *p++ = s.page;
    memcpy(p, s.beatName, kNameSize);
    p[kNameSize - 1] = 0;
    p += kNameSize;
    memcpy(p, s.kitName, kNameSize);
    p[kNameSize - 1] = 0;
    p += kNameSize;
    for (const Row& row : s.row)
    {
        putRow(row, p);
        p[3] = static_cast<uint8_t>(p[3] | (row.muted ? kMutedRow : 0));
        p += 7;
    }
    for (const Row& row : s.row)
    {
        *p++ = row.velocity;
    }
    return kRecordHead + encodeGrid(s, p);
}

bool decode(const uint8_t* data, size_t length, Settings& s)
{
    if (length < kRecordHead)
    {
        return false;
    }
    uint8_t lengths[kRows];
    for (uint8_t r = 0; r < kRows; r++)
    {
        lengths[r] = static_cast<uint8_t>(data[4 + 2 * kNameSize + r * 7 + 4] + 1);
        if (lengths[r] > kMaxLength || lengths[r] == 0)
        {
            return false;
        }
    }
    const uint8_t* grid = data + kRecordHead;
    if (gridSize(lengths, grid, length - kRecordHead) != length - kRecordHead)
    {
        return false;
    }
    const uint8_t* p = data;
    s.beat = beatOfId(*p++);
    s.speed = *p++;
    s.layout = *p & 1;
    s.sampleAccent = *p >> 1 ? static_cast<uint8_t>((*p >> 1) - 1) : kSampleAccentDefault;
    p++;
    s.page = *p++;
    memcpy(s.beatName, p, kNameSize);
    p += kNameSize;
    memcpy(s.kitName, p, kNameSize);
    p += kNameSize;
    for (Row& row : s.row)
    {
        getRow(p, row);
        row.muted = row.track & kMutedRow ? 1 : 0;
        row.track = static_cast<uint8_t>(row.track & ~kMutedRow);
        p += 7;
    }
    for (Row& row : s.row)
    {
        row.velocity = *p++;
    }
    clearGrid(s);
    static const int8_t kSame[kRows] = { 0, 1, 2, 3, 4, 5, 6, 7 };
    decodeGrid(lengths, grid, s, kSame);
    clamp(s);
    return true;
}

bool decodeHumanize(const uint8_t* data, size_t length, Settings& s)
{
    if (length != kHumanizeSize)
    {
        return false;
    }
    uint8_t any = 0;
    for (uint8_t r = 0; r < kRows; r++)
    {
        if (data[r] > kMaxHumanize)
        {
            return false;
        }
        any = static_cast<uint8_t>(any | data[r]);
    }
    if (any == 0 || data[kRows] == 0) // never written
    {
        return false;
    }
    memcpy(s.humanize, data, kRows);
    s.humanizeSeed = data[kRows];
    return true;
}

size_t encodeKit(const Settings& s, uint8_t* out)
{
    memcpy(out, kKitMagic, 4);
    out[4] = kFileVersion;
    out[5] = 0;
    for (uint8_t r = 0; r < kRows; r++)
    {
        putRow(s.row[r], out + 6 + r * 7);
    }
    return kKitFileSize;
}

bool decodeKit(const uint8_t* data, size_t length, Settings& s)
{
    if (length != kKitFileSize || memcmp(data, kKitMagic, 4) != 0 || data[4] != kFileVersion)
    {
        return false;
    }
    // A kit is the rows' sounds and tracks: the beat's lengths and velocities stay
    for (uint8_t r = 0; r < kRows; r++)
    {
        Row row = s.row[r];
        getRow(data + 6 + r * 7, row);
        row.length = s.row[r].length;
        row.velocity = s.row[r].velocity;
        s.row[r] = row;
    }
    clamp(s);
    return true;
}

size_t encodeBeat(const Settings& s, uint8_t* out)
{
    memcpy(out, kBeatMagic, 4);
    out[4] = kFileVersion;
    out[5] = 0;
    out[6] = s.speed;
    uint8_t* p = out + 7;
    for (const Row& row : s.row)
    {
        *p++ = row.name;
        *p++ = static_cast<uint8_t>(row.length - 1);
        *p++ = row.velocity;
    }
    return kBeatFileHead + encodeGrid(s, p);
}

bool decodeBeat(const uint8_t* data, size_t length, Settings& s)
{
    if (length < kBeatFileHead || memcmp(data, kBeatMagic, 4) != 0 || data[4] != kFileVersion)
    {
        return false;
    }
    uint8_t names[kRows];
    uint8_t lengths[kRows];
    uint8_t velocities[kRows];
    for (uint8_t r = 0; r < kRows; r++)
    {
        names[r] = data[7 + r * 3];
        lengths[r] = static_cast<uint8_t>(data[7 + r * 3 + 1] + 1);
        velocities[r] = data[7 + r * 3 + 2];
        if (lengths[r] > kMaxLength || lengths[r] == 0)
        {
            return false;
        }
    }
    const uint8_t* grid = data + kBeatFileHead;
    if (gridSize(lengths, grid, length - kBeatFileHead) != length - kBeatFileHead)
    {
        return false;
    }
    // Into the rows by Name, as a ready-made beat: each of the file's rows to the first row with its Name not
    // taken yet; rows the file has no Name for are emptied, at the longest length
    uint8_t longestLength = 1;
    for (uint8_t len : lengths)
    {
        longestLength = len > longestLength ? len : longestLength;
    }
    int8_t rowOf[kRows];
    bool taken[kRows] = {};
    for (uint8_t f = 0; f < kRows; f++)
    {
        rowOf[f] = -1;
        for (uint8_t r = 0; r < kRows; r++)
        {
            if (!taken[r] && s.row[r].name == names[f])
            {
                rowOf[f] = static_cast<int8_t>(r);
                taken[r] = true;
                break;
            }
        }
    }
    clearGrid(s);
    for (uint8_t r = 0; r < kRows; r++)
    {
        s.row[r].length = longestLength;
    }
    for (uint8_t f = 0; f < kRows; f++)
    {
        if (rowOf[f] >= 0)
        {
            s.row[rowOf[f]].length = lengths[f];
            s.row[rowOf[f]].velocity = velocities[f];
        }
    }
    decodeGrid(lengths, grid, s, rowOf);
    s.speed = data[6];
    clamp(s);
    return true;
}

bool validName(const char* name)
{
    size_t n = 0;
    bool any = false;
    for (; name[n] != 0; n++)
    {
        const char c = name[n];
        const bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == ' ' ||
                        c == '-' || c == '+' || c == '@' || c == '.' || c == '_';
        if (!ok || n >= kNameSize - 1)
        {
            return false;
        }
        any = any || c != ' ';
    }
    return any;
}

// ---- the project's settings --------------------------------------------------------------------

namespace
{
MT_SDRAM(Settings) projectSettings;
MT_SDRAM(uint8_t) scratch[kRecordMax]; // storeIfEdited's encoding
} // namespace

uint8_t sampleAccentMenu = kSampleAccentDefault;

// V on a sample at 0 dB, and CE's dB for it (ampLogValues), as the sample's Volume shows it
const char* const kSampleAccentTexts[kSampleAccents] = {
    "50 (0.00 dB)", "51 (0.48 dB)", "52 (0.96 dB)", "53 (1.44 dB)", "54 (1.92 dB)",
    "55 (2.40 dB)", "56 (2.88 dB)", "57 (3.36 dB)", "58 (3.84 dB)", "59 (4.32 dB)",
    "60 (4.80 dB)", "61 (5.28 dB)", "62 (5.76 dB)", "63 (6.24 dB)", "64 (6.72 dB)",
    "65 (7.20 dB)", "66 (7.68 dB)", "67 (8.16 dB)", "68 (8.64 dB)", "69 (9.12 dB)",
    "70 (9.60 dB)", "71 (10.08 dB)", "72 (10.56 dB)", "73 (11.04 dB)", "74 (11.52 dB)",
    "75 (12.00 dB)", "76 (12.48 dB)", "77 (12.96 dB)", "78 (13.44 dB)", "79 (13.92 dB)",
    "80 (14.40 dB)", "81 (14.88 dB)", "82 (15.36 dB)", "83 (15.84 dB)", "84 (16.32 dB)",
    "85 (16.80 dB)", "86 (17.28 dB)", "87 (17.76 dB)", "88 (18.24 dB)", "89 (18.72 dB)",
    "90 (19.20 dB)", "91 (19.68 dB)", "92 (20.16 dB)", "93 (20.64 dB)", "94 (21.12 dB)",
    "95 (21.60 dB)", "96 (22.08 dB)", "97 (22.56 dB)", "98 (23.04 dB)", "99 (23.52 dB)",
    "100 (24.00 dB)"
};

void sampleAccentChanged()
{
    projectSettings.sampleAccent = sampleAccentMenu;
}

Settings& settings()
{
    return projectSettings;
}

void init()
{
    setDefaults(projectSettings);
    sampleAccentMenu = projectSettings.sampleAccent;
}

void load(const Store& store)
{
    uint16_t length = 0;
    uint8_t version = 0;
    const uint8_t* data = store.find(kRecord, &version, &length);
    if (data == nullptr || version != kRecordVersion || !decode(data, length, projectSettings))
    {
        setDefaults(projectSettings);
    }
    memset(projectSettings.humanize, 0, kRows); // decode() leaves them: they're another record's
    projectSettings.humanizeSeed = 0;
    data = store.find(kHumanizeRecord, &version, &length);
    if (data != nullptr && version == kHumanizeVersion)
    {
        decodeHumanize(data, length, projectSettings);
    }
    sampleAccentMenu = projectSettings.sampleAccent;
}

namespace
{
bool storeKitAndBeat(Store& store)
{
    const size_t n = encode(projectSettings, scratch);
    uint16_t length = 0;
    uint8_t version = 0;
    const uint8_t* held = store.find(kRecord, &version, &length);
    if (held != nullptr && version == kRecordVersion)
    {
        if (length == n && memcmp(held, scratch, n) == 0)
        {
            return false;
        }
    }
    else
    {
        // No record: nothing to write while the settings are the defaults
        uint8_t blank[kRecordHead + kRows * 16 + 2 * kRows * 2];
        static_assert(sizeof(blank) < 512, "a small stack buffer");
        Settings& s = projectSettings;
        bool plain = true;
        for (const Row& row : s.row)
        {
            plain = plain && row.length == 16;
        }
        if (plain)
        {
            // encode the defaults into blank without a second Settings: the defaults' grid is all zeros
            uint8_t* p = blank;
            *p++ = 0;
            *p++ = speedNormal;
            *p++ = layoutOwn;
            *p++ = 0;
            memset(p, 0, 2 * kNameSize);
            p += 2 * kNameSize;
            for (uint8_t r = 0; r < kRows; r++)
            {
                const Row row = { kDefaultKit[r], 0, kOneShotNote, kTrackAuto, 16, 0, 0, kMaxVelocity, 0 };
                putRow(row, p);
                p += 7;
            }
            memset(p, kMaxVelocity, kRows);
            p += kRows;
            memset(p, 0, kRows * 16 + 2 * kRows * 2);
            p += kRows * 16 + 2 * kRows * 2;
            if (static_cast<size_t>(p - blank) == n && memcmp(blank, scratch, n) == 0)
            {
                return false;
            }
        }
    }
    return store.put(kRecord, kRecordVersion, scratch, static_cast<uint16_t>(n));
}

// Its record is there only while a row is over 0 %. One this build can't read stays until the project uses Humanize
bool storeHumanize(Store& store)
{
    const Settings& s = projectSettings;
    uint8_t now[kHumanizeSize];
    memcpy(now, s.humanize, kRows);
    now[kRows] = s.humanizeSeed;
    uint16_t length = 0;
    uint8_t version = 0;
    const uint8_t* was = store.find(kHumanizeRecord, &version, &length);
    const bool ours = was != nullptr && version == kHumanizeVersion && length == kHumanizeSize;
    if (highestHumanize(s) == 0)
    {
        if (!ours)
        {
            return false;
        }
        store.remove(kHumanizeRecord);
        return true;
    }
    return !(ours && memcmp(was, now, kHumanizeSize) == 0) &&
           store.put(kHumanizeRecord, kHumanizeVersion, now, kHumanizeSize);
}
} // namespace

bool storeIfEdited(Store& store)
{
    const bool kitOrBeat = storeKitAndBeat(store);
    return storeHumanize(store) || kitOrBeat;
}

} // namespace trtot
} // namespace mods

#endif // MT_HAS_TRTOT
