// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// TR T0T ("Tracker T0T"): a drum machine on CE's Fill popup. A kit of up to 8 rows, each an instrument and a
// sound (and an accent sound), a grid of up to 128 steps a row with velocity, accents, mutes and both step
// FX, a speed and a layout; Fill writes it into the pattern's tracks. Plan: docs/mt/TRTOT_PLAN.md; user page:
// docs/mods/trtot.md.
//
// This header is the rules on plain numbers (no CE types), host-tested against the plan's Python model
// (tools/docs/trtot_model.py): which track each row plays on, what each hit writes, the settings record in
// mods.bin and the library files on the card. The screens are in trtotCe.cpp. Everything runs in the main
// loop.
//
// Off: the button isn't there.

#ifndef MODS_TRTOT_H_
#define MODS_TRTOT_H_

#include "mods.h"

#if MT_HAS_TRTOT

#include "modsStore.h"

#include <cstddef>
#include <cstdint>

namespace mods
{
namespace trtot
{

constexpr uint8_t kRecord = static_cast<uint8_t>(Mod::trtot) + 1;
constexpr uint8_t kRecordVersion = 1;
// Humanize's own record, so firmware from before it still reads the one above and keeps this one (modsStore.h).
// 0-20 are the switches' and the mods', 240 the importers'.
constexpr uint8_t kHumanizeRecord = 241;
constexpr uint8_t kHumanizeVersion = 1;

constexpr uint8_t kRows = 8;
constexpr uint8_t kMaxLength = 128;      // a row's steps: CE's longest pattern
constexpr uint8_t kTracks = 16;
constexpr uint8_t kSampleTracks = 8;     // samples play on tracks 1-8 only
constexpr uint8_t kInstruments = 67;     // CE's: samples 0-47, MIDI 48-63, synths 64-66
constexpr uint8_t kNameSize = 33;        // a library name, 32 characters and the 0
constexpr uint8_t kMuted = 0x80;         // a step: 0 none, 1-100 a hit's velocity, | kMuted
constexpr uint8_t kMaxVelocity = 100;

// The Name list: KD Kick .. PC Perc
constexpr uint8_t kNames = 14;
enum Name : uint8_t
{
    nameKD,
    nameSN,
    nameCP,
    nameRS,
    nameCH,
    nameOH,
    nameLT,
    nameMT,
    nameHT,
    nameCY,
    nameRD,
    nameCB,
    nameSH,
    namePC
};
const char* shortName(uint8_t name); // "KD"
const char* longName(uint8_t name);  // "Kick"

enum Speed : uint8_t
{
    speedNormal,
    speedHalf,
    speedQuarter,
    speedTriplet,
    speedHalfTriplet,
    kSpeeds
};
const char* speedName(uint8_t speed);

enum Layout : uint8_t
{
    layoutOwn,
    layoutFewest,
    kLayouts
};
const char* layoutName(uint8_t layout);

// A row's Track: 0 Off, 1 Auto, 2-17 track 1-16
constexpr uint8_t kTrackOff = 0;
constexpr uint8_t kTrackAuto = 1;

// How CE's instrument plays a note, as the screens find it set up (trtotCe.cpp)
enum Kind : uint8_t
{
    kindNote,      // a sample, or a synth with another engine: the note's pitch
    kindPerc,      // a synth with the PERC engine: the note picks the drum
    kindMidi,      // the note, sent shifted by Config's Middle C
    kindBeatSlice, // a sample in Beat Slice mode: the slice is the note - C2
    kindSlice      // a sample in Slice mode: C5 and the Slice FX in FX 1
};
struct Instrument
{
    uint8_t kind;
    uint8_t slices; // kindBeatSlice, kindSlice: how many
    bool sample;    // tracks 1-8 only
    uint8_t volume; // a sample's Volume (CE's strInstrument::volume: 0-100, 50 = 0 dB, 0.48 dB a step), or a MIDI
                    // instrument's own velocity (0-127)
    uint8_t offset; // the microsteps a MIDI instrument's Offset starts its notes late (midiOffset)
};

// CE's Offset (0-100) in microsteps, as Sequencer::play_microStep maps it
constexpr uint8_t midiOffset(uint8_t offset)
{
    return static_cast<uint8_t>(offset == 0 ? 0 : 1 + (offset + 1) * 45 / 100);
}

// The V a hit below velocity 100 writes (100 writes none). A sample's V is in its Volume's steps, so each
// velocity point below 100 is half a step (0.24 dB) under the sample's own Volume, never under 1 (-24 dB);
// at the default 0 dB that is half the velocity. On MIDI a hit at 100 plays the instrument's own velocity, so one
// below gets its share of it, never under 1 but for an own velocity of 0. Synths get the velocity.
uint8_t stepVolume(const Instrument& in, uint8_t velocity);

// The V an accent with no accent sound writes. A sample's is its Volume and the project's Sample accent more
// (Settings::sampleAccent, in Volume's steps), 100 at most: V 100 would be +24 dB whatever the sample's Volume.
// None from a silent sample. Synths and MIDI get 100.
constexpr uint8_t kSampleAccents = 51;       // 0-50
constexpr uint8_t kSampleAccentDefault = 10; // V 60 at the default 0 dB: +4.8 dB
uint8_t accentVolume(const Instrument& in, uint8_t sampleAccent);

// CE's numbers the rules write (checked against Sequencer::strFxConsts in trtotCe.cpp)
constexpr uint8_t kFxNone = 0;
constexpr uint8_t kFxRoll = 3;            // FX_TYPE_ROLL
constexpr uint8_t kFxSlice = 25;          // FX_TYPE_SAMPLE_SLICE
constexpr uint8_t kFirstBeatSliceNote = 24; // FIRST_BEAT_SLICE_NOTE, C2
constexpr uint8_t kMaxSlices = 48;          // MAX_SLICE_NUMBER
constexpr uint8_t kOneShotNote = 60;        // C5: a sample's own pitch

struct Row
{
    uint8_t name;             // Name
    uint8_t instrument;       // 0 none, else CE's + 1
    uint8_t sound;            // a note (0-127) or a slice (0-47), by the instrument's Kind
    uint8_t track;            // kTrackOff, kTrackAuto, 2-17
    uint8_t length;           // 1 .. kMaxLength
    uint8_t accentInstrument; // 0 none: an accent is the row's own sound at accentVolume()
    uint8_t accentSound;
    uint8_t velocity;         // the last one set, a new hit's (1-100)
    uint8_t muted;            // 1: Fill leaves the row out; its track is kept and cleared. Not in a kit or beat file
};

// What a project holds: the kit, the beat and where TR T0T was. No constructor and no default values, so it
// can live in SDRAM (modsSdram.h): setDefaults() sets them.
struct Settings
{
    uint8_t beat;   // 0 Custom, 1 .. kBeats, kSavedBeat
    uint8_t speed;
    uint8_t layout;
    uint8_t page;   // the page TR T0T opens on
    uint8_t sampleAccent; // Project Settings > TR T0T: 0-50 (accentVolume)
    char beatName[kNameSize]; // the saved beat's, with beat kSavedBeat
    char kitName[kNameSize];  // the kit's, once loaded or saved
    Row row[kRows];
    uint8_t step[kRows][kMaxLength];
    uint8_t accent[kRows][kMaxLength / 8]; // a bit a step
    uint8_t fx[kRows][kMaxLength][4];      // FX 1 type and value, FX 2 type and value (CE's numbers)
    uint8_t humanize[kRows]; // 0-100 % of a pattern step: how far the row's hits may land from their place
    uint8_t humanizeSeed;    // which moves; 0 with every row at 0 %
};

void setDefaults(Settings& s);

// ---- the grid ----------------------------------------------------------------------------------

inline bool accentAt(const Settings& s, uint8_t r, uint8_t i)
{
    return (s.accent[r][i / 8] >> (i % 8)) & 1;
}
void setAccent(Settings& s, uint8_t r, uint8_t i, bool on);
inline bool hasFx(const Settings& s, uint8_t r, uint8_t i)
{
    return s.fx[r][i][0] != kFxNone || s.fx[r][i][2] != kFxNone;
}
bool hasHits(const Settings& s, uint8_t r); // an unmuted hit within the row's length

// The Steps page's keys on step i of row r. Note goes round: nothing, a hit (at the row's velocity), an
// accent, nothing; on a muted hit it unmutes. Shift + Note mutes or unmutes a hit. Delete clears the step:
// hit, accent, mute and FX. The Velocity column's values: 0 takes the hit off (its FX stay), 1-100 sets a hit,
// adding one, and kAccentVelocity, the one after 100, an accent. An accent's velocity is always 100.
constexpr uint8_t kAccentVelocity = 101;
uint8_t velocityValue(const Settings& s, uint8_t r, uint8_t i); // a muted hit's too
void noteKey(Settings& s, uint8_t r, uint8_t i);
void muteKey(Settings& s, uint8_t r, uint8_t i);
void clearStep(Settings& s, uint8_t r, uint8_t i);
void setVelocity(Settings& s, uint8_t r, uint8_t i, uint8_t velocity);

// The longest row's length: the Steps page's pages
uint8_t longest(const Settings& s);

// The beat's Length is the longest row's, as a pattern's is with Track Length on: the rows as long as the beat
// follow it, a shorter one keeps its own and repeats, and none is longer than the beat. `own` is what each row
// keeps (0: it follows), so a row the beat was cut below comes back with it. It isn't stored: takeOwnLengths()
// reads it off the rows.
void takeOwnLengths(const Settings& s, uint8_t (&own)[kRows]);
void setBeatLength(Settings& s, const uint8_t (&own)[kRows], uint8_t length); // new steps: as they were, or empty
void setRowLength(Settings& s, uint8_t (&own)[kRows], uint8_t r, uint8_t length);
// CE's Duplicate Pattern for the beat: twice as long, the rows as long as it copied after themselves. False, and
// nothing changes, past half of kMaxLength.
bool canDuplicate(const Settings& s);
bool duplicateBeat(Settings& s, uint8_t (&own)[kRows]);

// ---- Humanize (the plan's 4.9) ------------------------------------------------------------------

// Each hit lands up to its row's percentage of a pattern step early or late, by a hash of the seed, the row and the
// beat's step. An early one is written in the step before, with a high m. Not part of the beat or the kit.
constexpr uint8_t kMaxHumanize = 100;
// CE takes these at the start of their step, not with a delayed note (Sequencer::play_microStep), so a hit with one
// stays at its place: Off, Micro-move, Roll, CC A-E, Break pattern, Tempo, Swing, Micro-tune and CC F; on a synth
// Delay Send, Panning and Reverb Send too (audioEngine::isSynthFx). Checked against CE's numbers in trtotCe.cpp
constexpr uint8_t kHoldingFx[13] = { 1, 2, 3, 8, 9, 10, 11, 12, 13, 15, 17, 34, 37 };
constexpr uint8_t kHoldingSynthFx[3] = { 30, 31, 32 };
constexpr uint8_t humanizeReach(uint8_t percent) // in microsteps: 47 at 100 %, at least 1 over 0 %
{
    return static_cast<uint8_t>((percent * 47 + 99) / 100);
}
uint8_t highestHumanize(const Settings& s); // All's: 0 when no row is humanized
// Set by All as Length is (setBeatLength): the rows at the highest percentage follow it, a lower one keeps its own,
// and none is over it. `own` is what each row keeps, or kFollows. `seed` (not 0) is taken when a row first goes over 0 %.
constexpr uint8_t kFollows = 255;
void takeOwnHumanize(const Settings& s, uint8_t (&own)[kRows]);
void setAllHumanize(Settings& s, const uint8_t (&own)[kRows], uint8_t percent, uint8_t seed);
void setRowHumanize(Settings& s, uint8_t (&own)[kRows], uint8_t r, uint8_t percent, uint8_t seed);

// ---- the kit -----------------------------------------------------------------------------------

// A Name's default sound on an instrument of `kind`, for row r (slices: row n gets slice n). The PERC sound's
// accent is the other note of its pair; -1 for none.
uint8_t defaultSound(uint8_t name, uint8_t kind, uint8_t r, uint8_t slices);
int16_t defaultAccent(uint8_t name, uint8_t kind);

// A new instrument (0 none, else CE's + 1) for row r: its sound and accent go to the Name's defaults when the
// kind changes, and stay (a slice past the last slice to the last) when it doesn't. The Kit page's Row All
// does it for every row.
void setInstrument(Settings& s, uint8_t r, uint8_t instrument, const Instrument* instruments);
void setAccentInstrument(Settings& s, uint8_t r, uint8_t instrument, const Instrument* instruments);
void setName(Settings& s, uint8_t r, uint8_t name, const Instrument* instruments);

// Sample rows, or rows with a sample accent, play on tracks 1-8 only
bool sampleRow(const Row& row, const Instrument* instruments);

// What a sound writes: the step's note, and the Slice FX's value (-1 for none)
int16_t noteFor(const Instrument& instrument, uint8_t sound, uint8_t middleC, int16_t& slice);

// ---- placing the rows and writing the steps -----------------------------------------------------

// Plays on
enum Status : uint8_t
{
    statusOff,
    statusNoInstrument,
    statusNoHits,
    statusOnTrack,    // track[r]
    statusShared,     // Fewest: on RowTracks' tracks
    statusSampleHigh, // a sample row with only tracks 9-16 left
    statusNoTrack
};
struct Placement
{
    uint8_t status[kRows];
    int8_t track[kRows]; // statusOnTrack's, else -1
};
void place(const Settings& s, const Instrument* instruments, uint8_t firstTrack, Placement& out);

// Where the last fill() put each row's hits, silent rows' too
struct RowTracks
{
    uint16_t tracks[kRows]; // bit t
    uint8_t leftOut;        // bit r: a hit of the row had no track at its step
};
// "Track 2", "Tracks 1, 2", "Tracks 1-3, 5" for the tracks of bits t; 39 characters at most
void trackNames(uint16_t tracks, char* out, size_t size);

// What one hit writes. -1: nothing (an empty V, m or instrument).
constexpr int8_t kNoteEmpty = -1;
constexpr int8_t kNoteOff = -4; // CE's STEP_NOTE_OFF_DEFAULT
struct Written
{
    int8_t note;
    int8_t instrument;
    int8_t volume;
    int8_t micromove;
    uint8_t fx[4]; // FX 1 type and value, FX 2 type and value
};

// The m that starts a note `want` microsteps late (1-47): Arp Fill's micromoveFor. -1 for 0.
int8_t micromoveFor(uint8_t want);

// The fill. region[t]: the steps of track t that may be written, from the region's first (0: none). For each
// track it writes, clear(ctx, t) comes first, then write(ctx, t, step, w) for each hit, in time order; the
// other steps of the region on that track are to be cleared whole. Returns the tracks written (bit t), and
// the hits left out (no track at their step) in leftOut. Either callback may be null. silent: rows (bit r)
// that keep their tracks but write no hit; with noteOffs each of their hits is a note-off instead, as CE's Roll
// goes on until its track's next note or note-off. rowTracks: each row's tracks, if not null.
//
// A humanized hit stays at its place when its step or the one it would go to has a hit on its track, when it would leave
// the region or, late, reach the beat's next step, and when one of its FX or its MIDI instrument's Offset wouldn't go
// with it. On Fewest it keeps its own step on its track too: the next row's hit there would cut it.
using ClearTrack = void (*)(void* ctx, uint8_t track);
using WriteStep = void (*)(void* ctx, uint8_t track, uint8_t step, const Written& w);
uint16_t fill(const Settings& s, const Instrument* instruments, uint8_t middleC, uint8_t firstTrack,
              const uint8_t* region, ClearTrack clear, WriteStep write, void* ctx, uint16_t& leftOut,
              uint8_t silent = 0, bool noteOffs = false, RowTracks* rowTracks = nullptr);
uint8_t mutedRows(const Settings& s); // bit r

// ---- the ready-made beats ----------------------------------------------------------------------

constexpr uint8_t kBeats = 59;
constexpr uint8_t kSavedBeat = kBeats + 1;
// The number the record keeps for Settings::beat, so a new beat can go anywhere in the list. 35 has been a saved
// beat's since 1.0, which had 34; 1.0 and 1.1 read a later beat's as Custom.
constexpr uint8_t kSavedBeatId = 35;
uint8_t beatId(uint8_t n);
uint8_t beatOfId(uint8_t id); // Custom for one this version doesn't have
const char* beatName(uint8_t n); // 0 is "Custom"
uint8_t beatLength(uint8_t n);
// Beat n's lanes into the rows with their Names (every row with that Name); other rows are emptied. All rows
// take the beat's length; accents are cleared, and the FX are the beat's (Rolls, late hits and note lengths, in FX 2). Speed and the
// kit stay.
void loadBeat(Settings& s, uint8_t n);

// ---- the record and the library files ----------------------------------------------------------

constexpr size_t kRecordHead = 4 + 2 * kNameSize + kRows * 7 + kRows;
constexpr size_t kRecordMax = kRecordHead + kRows * kMaxLength + 2 * kRows * (kMaxLength / 8) +
                              kRows * kMaxLength * 4;
size_t encode(const Settings& s, uint8_t* out);                // out: kRecordMax bytes; returns how many
bool decode(const uint8_t* data, size_t length, Settings& s); // s unchanged when false

// Humanize's: the 8 percentages and the seed. Written only while a row is over 0 %
constexpr size_t kHumanizeSize = kRows + 1;
bool decodeHumanize(const uint8_t* data, size_t length, Settings& s); // s unchanged when false

// A kit: magic TTK1, version, spare, the 8 rows (name, instrument, sound, track, length, accent instrument,
// accent sound). A beat: magic TTB1, version, spare, Speed, the 8 rows' names, lengths and velocities, then
// the steps, accents, FX bits and FX as in the record. A beat loads into the rows by Name, as a ready-made one.
constexpr size_t kKitFileSize = 6 + kRows * 7;
constexpr size_t kBeatFileHead = 7 + kRows * 3;
constexpr size_t kBeatFileMax = kBeatFileHead + kRecordMax - kRecordHead;
size_t encodeKit(const Settings& s, uint8_t* out);
bool decodeKit(const uint8_t* data, size_t length, Settings& s);
size_t encodeBeat(const Settings& s, uint8_t* out);
bool decodeBeat(const uint8_t* data, size_t length, Settings& s);

// A name the card can take as a file name (Arp Fill's rule)
bool validName(const char* name);

// Every value back in its range
void clamp(Settings& s);

// ---- the project's settings --------------------------------------------------------------------

Settings& settings(); // the open project's, in SDRAM

// Project Settings > TR T0T > Sample accent. Config's menu item writes its value in a static constructor, before
// main has set SDRAM up (cMenuItem, configMenu.h), so it has this byte in RAM, not settings()'s own: load() sets
// it and sampleAccentChanged() takes it.
extern uint8_t sampleAccentMenu;
extern const char* const kSampleAccentTexts[kSampleAccents]; // "50 (0.00 dB)" .. "100 (24.00 dB)"
void sampleAccentChanged();
void init();          // at boot, before any project is loaded
void load(const Store& store);
bool storeIfEdited(Store& store);

#ifndef MT_HOST_TEST
// ---- the Pattern screen (trtotCe.cpp): main loop only ------------------------------------------

bool isOpen();
void open();
void createControl();
void redraw();
void jog(int16_t value);
void arrow(int8_t x, int8_t y, bool shift);
void deleteKey();
void noteKey(bool shift);
void pad(uint8_t pad, uint8_t state); // buttonPress or buttonRelease
void close();
void beforePatternLoad();
void cardChanged();
void instrumentKey(uint8_t state);
void fxKey(uint8_t which, uint8_t state);
void update(bool cardLent);
#endif

} // namespace trtot
} // namespace mods

#endif // MT_HAS_TRTOT

#endif /* MODS_TRTOT_H_ */
