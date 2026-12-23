// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// TR T0T on the Pattern screen (trtot.h): its button opens it on CE's Fill popup with fillState 3; CE's
// handlers hand the jog, arrows, pads and the step keys here. Every change rewrites the tracks from the copy
// taken at open, so the pattern holds the beat for the current settings (the preview). Fill keeps it with one
// Undo revision; Cancel, leaving the screen or a pattern load puts the copy back. Plan: docs/mt/TRTOT_PLAN.md,
// sections 3, 4, 7, 8 and 9.
//
// This is a copy of Arp Fill's popup code (arpfillCe.cpp) with TR T0T's pages (the plan's D1): Arp Fill's
// files are untouched, and a module shared by both comes later.
//
// Main loop only: CE's button, jog and pad callbacks, the display's control update and mods::update. Nothing
// here runs in the audio interrupt.

#include "trtot.h"

#if MT_HAS_TRTOT && !defined(MT_HOST_TEST)

#include "modsCardGuard.h"
#include "modsFileIo.h"
#if MT_HAS_TRACKLEN
#include "tracklen.h"
#endif

#include "FT812.h"
#include "core/interfaceDefs.h"
#include "core/interfacePopups.h"
#include "core/songTimer.h"
#include "core/titleBar.h"
#include "display.h"
#include "displayControls.h"
#include "fileManager.h"
#include "mtPadBoard.h"
#include "mtPadsBacklight.h"
#include "mtSequencer.h"
#include "mtStructs.h"
#include "patternEditor/patternEditor.h"
#include "Tracker.h"
#include "util_math.h"

#ifdef FEATURE_SYNTH
#include "Synth.h"
#endif

#include <cr_section_macros.h>
#include "modsSdram.h"
#include <cstdio>
#include <cstring>

namespace mods
{
FileIo& trtotFiles(); // mods.cpp: the mods' card access

namespace trtot
{

namespace
{

using Pattern = Sequencer::strPattern;
using Step = Sequencer::strPattern::strTrack::strStep;

static_assert(kInstruments == kTotalInstrumentsCount, "trtot.h's instruments are CE's");
static_assert(kTracks == kAllTracks && kSampleTracks == ::kSampleTracks, "trtot.h's tracks are CE's");
static_assert(kFirstBeatSliceNote == FIRST_BEAT_SLICE_NOTE && kMaxSlices == MAX_SLICE_NUMBER,
              "trtot.h's slice numbers are CE's");

cPatternEditor& editor()
{
    return patternEditor;
}

// ---- pages and their columns --------------------------------------------------------------------

enum Page : uint8_t
{
    pageBeat,
    pageSteps,
    pageKit,
    pageLibrary,
    kPages
};

const char* const kPageTitles[kPages] = { " TR T0T: Beat", " TR T0T: Steps", " TR T0T: Kit", " TR T0T: Library" };
constexpr char kKitAccentTitle[] = " TR T0T: Kit, Accent";

enum Item : uint8_t
{
    itNone,
    itBeat,
    itSpeed,
    itLayout,
    itBeatLength, // the Beat page's: the whole beat's Length, and which 16 steps the preview shows
    itPreview,
    itRow, // the Steps page's
    itLength,
    itVelocity,
    itFx1,
    itFx2,
    itKitRow, // the Kit page's: All, 1-8
    itName,
    itInstr,
    itSound,
    itTrack,
    itShow,
    itLibName,
    itLoad,
    itSave,
    itLibDelete,
};

constexpr uint8_t kColumns = 5;
constexpr uint8_t kPads = 48;
constexpr Item kItems[kPages][kColumns] = {
    { itBeat, itSpeed, itLayout, itBeatLength, itPreview },
    { itRow, itLength, itVelocity, itFx1, itFx2 },
    { itKitRow, itName, itInstr, itSound, itTrack },
    { itShow, itLibName, itLoad, itSave, itLibDelete },
};

// A column that's a button, not a setting: pressing it acts at once, and the red frame never goes on it.
bool isButton(Item item)
{
    return item == itLoad || item == itSave || item == itLibDelete;
}

bool isSetting(Item item)
{
    return item != itNone && !isButton(item);
}

// What a column shows: its label's two lines, and a list above it (Beat and Library pages).
struct Column
{
    const char* title = "";
    const char* value = "";
    const char* const* rows = nullptr; // a list
    uint16_t count = 0;
    int16_t at = 0;
    const char* button = nullptr; // a button: "", or its label's second line
    bool enabled = true;
    bool grey = false;            // shown but fixed (a Slice row's FX 1)
    uint8_t width = 1;            // columns
};

// ---- the layout (gPatternEdit.cpp's popup) ------------------------------------------------------

constexpr int16_t kColumnWidth = 800 / 8;
constexpr int16_t kListY = 58;
constexpr int16_t kListH = 364;
constexpr int16_t kLabelY = 423;
constexpr int16_t kLabelH = 55;

int16_t columnX(uint8_t c)
{
    return kColumnWidth * c + 1;
}

MT_SDRAM(uint16_t) framePlaces[kColumns][4];
MT_SDRAM(const uint16_t*) savedPlaces[12];
uint16_t savedPlacesCount = 0;
uint8_t savedDots = 0; // CE's pages of buttons, under its More

// ---- the open state (DTCM, small) ---------------------------------------------------------------

bool opened = false;         // and CE's fillState is 3: update() closes TR T0T if they ever differ
Pattern* openedOn = nullptr; // the RAM pattern it opened on: the audio interrupt can swap the two
uint8_t openedNumber = 0;    // and its number
uint8_t page = pageBeat;
uint8_t column = 0;          // the one with the red frame: always a setting
uint8_t pickedColumn = 0;    // the one the user picked, kept past a page where it's a button
uint8_t rowAt = 0;           // the Steps page's cursor: row and step
uint8_t stepAt = 0;
bool allRows = false;        // the cursor on All, above row 1 (rowAt is 0 then): Length is the whole beat's
uint8_t previewPage = 0;     // the Beat page's preview: its 16 steps
uint8_t ownLengths[kRows];   // each row's own Length while TR T0T is open (setBeatLength)
uint8_t firstRow = 0;        // the first of the four rows shown
uint8_t kitAt = 1;           // the Kit page's row: 0 All, 1-8
bool accentView = false;     // the Kit page's Instrument and Sound set the accent sound
uint8_t soloRows = 0;        // the rows heard alone (bit r), none: every row. Only for listening: Fill writes them all
bool shiftShown = false;     // the Steps and Beat pages show Shift's buttons: Solo, Mute, Duplicate
bool playShown = false;      // the Kit page's hint is the playing one
uint32_t heardSound = 0;     // the Kit page's sound as update() last saw it (soundNow)
uint32_t hearSince = 0;
enum Hear : uint8_t
{
    hearNone,
    hearSoon, // once the jog rests
    hearing,
    hearHeld // a pad's: until it's let go, as CE's pads play
};
uint8_t hear = hearNone;
uint8_t hearPage = 0; // the page then: coming to the Kit page plays nothing
bool libraryBeats = false;   // the Library shows the beats
uint8_t libraryKit = 0;      // the Library page's picks
uint8_t libraryBeat = 0;
bool rewritePending = false;
bool redrawPending = false;
bool wroteAny = false;
uint8_t firstTrack = 0;      // T0: the cursor's track or the selection's first
uint8_t regionFirst = 0;     // the region's first step
uint16_t writtenTracks = 0;  // the tracks the preview has written (bit t)
uint16_t leftOutHits = 0;    // Fewest: hits with no track at their step
hControl viewControl = -1;

MT_SDRAM(uint8_t) region[kTracks];              // each track's steps from regionFirst, 0 none
MT_SDRAM(uint8_t) hitBits[kTracks][kMaxLength / 8]; // the steps the last write() put a hit on
MT_SDRAM(Instrument) instruments[kInstruments];   // how each of CE's instruments plays, at open
MT_SDRAM(Placement) placement;                   // Plays on, from the last rewrite

// A list while a button is held: CE's instruments for the Kit page's Instrument column or the Instrument key,
// the row's sounds for its Sound column, CE's FX for the Steps page's FX columns or an FX key. It opens after
// CE's delay for a step popup.
constexpr uint8_t kNotHeld = 255;
constexpr uint8_t kInstrumentKey = 8; // heldBy: 0-7 the screen's buttons
constexpr uint8_t kFx1Key = 9;
constexpr uint8_t kFx2Key = 10;
constexpr uint8_t kRowColumn = 0; // the Steps page's: Solo with Shift
constexpr uint8_t kLengthColumn = 1; // and Mute; Duplicate on All
constexpr uint8_t kBeatLengthColumn = 3; // the Beat page's: Duplicate with Shift
constexpr uint8_t kFx1Column = 3;
constexpr uint8_t kFx2Column = 4;
constexpr uint8_t kInstrColumn = 2;
constexpr uint8_t kSoundColumn = 3;
uint8_t heldBy = kNotHeld;
bool heldOpen = false;
uint8_t heldPad = 255; // the pad held down, as CE lights it
bool heldWasOn = false; // the frame was there already: a tap is one value on
uint32_t heldSince = 0;

// ---- SDRAM: the copy, the lists' rows ------------------------------------------------------------

MT_SDRAM(Pattern) copy;

// The library's names, read when TR T0T opens
constexpr uint8_t kLibraryMax = 64;
MT_SDRAM(char) savedKits[kLibraryMax][kNameSize + 4];
MT_SDRAM(char) savedBeats[kLibraryMax][kNameSize + 4];
uint8_t savedKitsCount = 0;
uint8_t savedBeatsCount = 0;
bool listed = false;
int16_t pendingKit = -1;  // a saved kit to read: its place in savedKits
int16_t pendingBeat = -1; // a saved beat
bool loadAsked = false;   // by the Library's Load, which shows nothing else once it's read
bool lentNow = false;     // the card is lent as USB storage: the Library page's buttons are greyed

enum Dialog : uint8_t
{
    dialogNone,
    dialogName,      // CE's name keyboard
    dialogOverwrite, // "This name already exists."
    dialogDelete,    // "Do you want to delete file:"
};
uint8_t dialog = dialogNone;
bool nameEntered = false; // the keyboard's Save was pressed: update() looks for the name on the card
bool dialogKits = true;   // the kit's or the beat's
enum Job : uint8_t
{
    jobNone,
    jobSave,
    jobDelete,
};
uint8_t job = jobNone;
bool jobKits = true;
MT_SDRAM(char) jobName[kNameSize];
MT_SDRAM(char) questionText[kNameSize + 3]; // the delete question's name, in quotes: the popup keeps the pointer
// What a save writes, taken when it's asked for: the card may be busy for a while
constexpr size_t kJobDataSize = kBeatFileMax > kKitFileSize ? kBeatFileMax : kKitFileSize;
MT_SDRAM(uint8_t) jobData[kJobDataSize];
uint16_t jobDataSize = 0;
// Edits counted, so a finished Save names the project's kit or beat only if it's still what was saved
uint32_t edits = 0;
uint32_t jobEdits = 0;

// List rows (pointers into flash, CE's tables or the texts below)
MT_SDRAM(const char*) beatRows[1 + kBeats + kLibraryMax];
MT_SDRAM(const char*) instrumentRows[1 + kTotalInstrumentsCount]; // --, then CE's Instrument popup's order
MT_SDRAM(const char*) soundRows[128];
MT_SDRAM(char) soundTexts[128][20];
MT_SDRAM(const char*) kitRows[1 + kRows]; // Row's held list: All, then the rows
MT_SDRAM(char) kitTexts[kRows][24];
MT_SDRAM(const char*) libraryKitRows[kLibraryMax];
MT_SDRAM(const char*) libraryBeatRows[kLibraryMax];
uint8_t soundKind = 255; // what soundRows hold now
uint8_t soundSlices = 0;
uint8_t soundMiddleC = 255;

const char* const kShowRows[2] = { "Kits", "Beats" };
const char* const kOnOff[2] = { "Off", "On" };
const char* const kLayoutRows[kLayouts] = { "Own tracks", "Fewest" };
const char* const kLayoutShort[kLayouts] = { "Own", "Fewest" };
MT_SDRAM(const char*) speedRows[kSpeeds];

MT_SDRAM(char) valueTexts[kColumns][24];

// Fill's lists: strList has default values, so an array of it would get a static constructor, which writes
// SDRAM before main has set SDRAM up and hangs the unit at boot: raw bytes, zeroed in createControl().
MT_SDRAM_ALIGNED(strList, uint8_t) listsBytes[sizeof(strList) * 5];
strList* const lists = reinterpret_cast<strList*>(listsBytes);
MT_SDRAM_ALIGNED(strList, uint8_t) heldListBytes[sizeof(strList)];
strList* const heldList = reinterpret_cast<strList*>(heldListBytes);

// The pages with Fill's lists; the Steps and Kit pages are the mod's control, with the frame on the labels
bool listsPage()
{
    return page == pageBeat || page == pageLibrary;
}

// ---- small helpers ------------------------------------------------------------------------------

Settings& s()
{
    return settings();
}

uint32_t nowMs()
{
    return Tracker::getInstance()->getPlatform()->getTimer()->millis();
}

// Lengths and steps are always decimal, steps from 1: they're counts and places in a beat, not pattern rows.
// CE's Numbering mode covers only pattern numbers, rows, the pattern's Length and the song position; Fill's
// own values and Step jump are decimal in every mode.
const char* lengthText(char* out, size_t size, int length)
{
    snprintf(out, size, "%d", length);
    return out;
}

const char* stepText(char* out, size_t size, int step)
{
    return lengthText(out, size, step + 1);
}

// 16 steps of a beat: "17-32"
const char* pageText(char* out, size_t size, int p)
{
    snprintf(out, size, "%d-%d", p * 16 + 1, p * 16 + 16);
    return out;
}

const char* noteText(int16_t note)
{
    return note >= 0 && note <= 127 ? &mtNotes[note][0] : "---";
}

int clampTo(int v, int lo, int hi)
{
    return v < lo ? lo : (v > hi ? hi : v);
}

uint8_t middleC()
{
    return mtConfig.midi.middleC <= 3 ? mtConfig.midi.middleC : 2;
}

// The Kit page's row: the cursor's, or the first on All
uint8_t kitRow()
{
    return kitAt == 0 ? 0 : static_cast<uint8_t>(kitAt - 1);
}

// The Steps page's step of its row: past the row's length, the row's own step that plays there
uint8_t rowStep()
{
    const uint8_t length = s().row[rowAt].length ? s().row[rowAt].length : 1;
    return static_cast<uint8_t>(stepAt % length);
}

// The Steps page's Row: All, then the rows
uint8_t rowPick()
{
    return allRows ? 0 : static_cast<uint8_t>(rowAt + 1);
}

void pickRow(int to)
{
    allRows = to <= 0;
    rowAt = static_cast<uint8_t>(allRows ? 0 : to - 1);
}

// The Length that's the whole beat's: the Beat page's, and the Steps page's on All
bool wholeBeat(Item item)
{
    return item == itBeatLength || (item == itLength && allRows);
}

// While Shift is shown, a column whose label reads something else: Solo, Mute or Duplicate
bool shiftedLabel(uint8_t c)
{
    const Item item = shiftShown && c < kColumns ? kItems[page][c] : itNone;
    return item == itLength || item == itBeatLength || (item == itRow && !allRows);
}

// The Steps page's columns for a step: nothing on All
bool noStep(Item item)
{
    return allRows && (item == itVelocity || item == itFx1 || item == itFx2);
}

// The Steps page's pages of 16, up to the longest row
uint8_t stepPages()
{
    return static_cast<uint8_t>((longest(s()) + 15) / 16);
}

void keepCursorShown()
{
    const uint8_t last = static_cast<uint8_t>(stepPages() * 16 - 1);
    stepAt = stepAt > last ? last : stepAt;
    previewPage = previewPage > last / 16 ? static_cast<uint8_t>(last / 16) : previewPage;
    if (rowAt < firstRow)
    {
        firstRow = rowAt;
    }
    else if (rowAt > firstRow + 3)
    {
        firstRow = static_cast<uint8_t>(rowAt - 3);
    }
}

void pickColumn(uint8_t c)
{
    column = c;
    pickedColumn = c;
}

void placeFrame()
{
    column = pickedColumn;
    while (column > 0 && !isSetting(kItems[page][column]))
    {
        column--;
    }
}

const char* fitText(char* out, size_t size, const char* text, uint8_t font, int16_t width)
{
    size_t n = getMaxTextLengthThatFitSpecificWidth(&fonts[font], text, width);
    if (n > size - 1)
    {
        n = size - 1;
    }
    memmove(out, text, n);
    out[n] = 0;
    return out;
}

const char* fitValue(uint8_t c, const char* value)
{
    constexpr uint32_t kSecondLine = controlStyleFont2; // as showPage() sets it
    return fitText(valueTexts[c], sizeof(valueTexts[c]), value, static_cast<uint8_t>(((kSecondLine >> 8) & 15) - 1),
                   kColumnWidth - 6);
}

// ---- CE's instruments ---------------------------------------------------------------------------

// How each instrument plays a note now: the Kit page's Sound list and what Fill writes (trtot.h's Kind).
void readInstruments()
{
#ifdef FEATURE_SYNTH
    Synth* synth = newFileManager.getSynth();
#endif
    for (uint8_t i = 0; i < kInstruments; i++)
    {
        Instrument& in = instruments[i];
        in.kind = kindNote;
        in.slices = 0;
        in.sample = isSampleInstrument(i);
        in.volume = 0;
        if (in.sample)
        {
            const strInstrument& ce = mtProject.instrument[i];
            // an empty slot's Volume is 0, but a sample loaded into it later starts at 0 dB: V 0 would leave it silent
            constexpr uint8_t kNewSampleVolume = 50; // defaultInstrumentParams.volume
            in.volume = !ce.isActive                           ? kNewSampleVolume
                        : ce.volume <= MAX_INSTRUMENT_VOLUME ? ce.volume
                                                               : MAX_INSTRUMENT_VOLUME;
            if (ce.playMode == playModeBeatSlice || ce.playMode == playModeSlice)
            {
                in.kind = ce.playMode == playModeBeatSlice ? kindBeatSlice : kindSlice;
                in.slices = ce.sliceNumber <= kMaxSlices ? ce.sliceNumber : kMaxSlices;
            }
        }
        else if (isMidiInstrument(i))
        {
            in.kind = kindMidi;
        }
#ifdef FEATURE_SYNTH
        else if (synth != nullptr) // a synth part: PERC by its model, as the Instrument editor tells it
        {
            const auto& types = synth->getSynthTypes();
            const int type = mtProject.values.synthPart[instrumentIdxToSynthIdx(i)].synthType;
            if (type >= 0 && type < static_cast<int>(types.size()) &&
                types[type] == polysynth::InstrumentTypeId::kDrumSynth)
            {
                in.kind = kindPerc;
            }
        }
#endif
    }
}

const Instrument* instrumentOf(uint8_t instrument)
{
    return instrument >= 1 && instrument <= kInstruments ? &instruments[instrument - 1] : nullptr;
}

// An instrument's row in the list, which is in the Instrument popup's order (listInstruments: the synths, the
// samples, MIDI), and back. Both 0 for none, else 1 + the instrument.
uint8_t instrumentRow(uint8_t instrument)
{
    if (instrument == 0 || instrument > kTotalInstrumentsCount)
    {
        return 0;
    }
    const uint8_t i = instrument - 1;
    return static_cast<uint8_t>(
      1 + (i >= SYNTH_INSTRUMENTS_START_IDX ? i - SYNTH_INSTRUMENTS_START_IDX : i + kSynthInstrumentsCount));
}

uint8_t instrumentAt(uint8_t row)
{
    if (row == 0)
    {
        return 0;
    }
    const uint8_t i = row - 1;
    return static_cast<uint8_t>(
      1 + (i < kSynthInstrumentsCount ? i + SYNTH_INSTRUMENTS_START_IDX : i - kSynthInstrumentsCount));
}

// As the pattern shows it: S1, 12, M10; -- for none
void instrumentShort(char* out, size_t size, uint8_t instrument)
{
    if (instrument == 0 || instrument > kInstruments)
    {
        snprintf(out, size, "--");
        return;
    }
    const int idx = instrument - 1;
    if (idx >= SYNTH_INSTRUMENTS_START_IDX)
    {
        snprintf(out, size, "S%d", idx - SYNTH_INSTRUMENTS_START_IDX + 1);
    }
    else if (idx >= MIDI_INSTRUMENTS_START_IDX)
    {
        snprintf(out, size, "M%02d", idx - kSampleInstrumentsCount + 1);
    }
    else
    {
        snprintf(out, size, "%02d", idx + 1);
    }
}

// The Kit page's table: S1 PERC, 12 and the sample's name, M10
void instrumentLong(char* out, size_t size, uint8_t instrument)
{
    instrumentShort(out, size, instrument);
    const Instrument* in = instrumentOf(instrument);
    if (in == nullptr)
    {
        return;
    }
    const size_t n = strlen(out);
    if (in->kind == kindPerc)
    {
        snprintf(out + n, size - n, " PERC");
    }
    else if (in->sample && mtProject.instrument[instrument - 1].isActive)
    {
        snprintf(out + n, size - n, " %s", mtProject.instrument[instrument - 1].sample.file_name);
    }
}

// ---- sounds -------------------------------------------------------------------------------------

// PERC's notes C5 to B5 in pairs (CE's isSynthPercSectionBegin), then the engine's Tom on C6
const char* percPart(uint8_t note, bool shortForm)
{
    static const char* const kLong[6] = { "Kick", "Snare", "Closed hat", "Open hat", "Cymbal", "Perc" };
    static const char* const kShort[6] = { "Kick", "Snare", "C.hat", "O.hat", "Cymbal", "Perc" };
    if (note >= 60 && note < 72)
    {
        return (shortForm ? kShort : kLong)[(note - 60) / 2];
    }
    return note == 72 ? "Tom" : nullptr;
}

// General MIDI's drum map, 35-81 (a published standard), as list text
const char* const kGmNames[47] = {
    "Kick 2",        "Kick",         "Rimshot",        "Snare",           "Clap",          "Snare 2",
    "Low floor tom", "Closed hat",   "High floor tom", "Pedal hat",       "Low tom",       "Open hat",
    "Low mid tom",   "High mid tom", "Crash",          "High tom",        "Ride",          "China",
    "Ride bell",     "Tambourine",   "Splash",         "Cowbell",         "Crash 2",       "Vibraslap",
    "Ride 2",        "High bongo",   "Low bongo",      "Mute high conga", "Open high conga", "Low conga",
    "High timbale",  "Low timbale",  "High agogo",     "Low agogo",       "Cabasa",        "Maracas",
    "Short whistle", "Long whistle", "Short guiro",    "Long guiro",      "Claves",        "High wood block",
    "Low wood block", "Mute cuica",  "Open cuica",     "Mute triangle",   "Open triangle",
};

const char* gmName(uint8_t note)
{
    return note >= 35 && note <= 81 ? kGmNames[note - 35] : nullptr;
}

uint16_t soundCount(const Instrument* in)
{
    if (in == nullptr)
    {
        return 0;
    }
    if (in->kind == kindBeatSlice || in->kind == kindSlice)
    {
        return in->slices ? in->slices : 1;
    }
    return 128;
}

// A sound that's a note: the pads pick it as CE's note column does, and light its pads
bool noteSound(const Instrument* in)
{
    return in != nullptr && in->kind != kindBeatSlice && in->kind != kindSlice;
}

// A note sound's note as the pattern shows it. A MIDI sound is the note the drum machine gets, so the
// pattern's note allows for Config's Middle C (noteFor); the others are the note itself.
int16_t shownNote(const Instrument& in, uint8_t sound)
{
    int16_t slice = -1;
    return noteFor(in, sound, middleC(), slice);
}

// And back: the sound for a note the pads give
uint8_t soundOfNote(const Instrument& in, int16_t note)
{
    const int sound = in.kind == kindMidi ? note - 12 * (static_cast<int>(middleC()) - 2) : note;
    return static_cast<uint8_t>(clampTo(sound, 0, 127));
}

// A sound as the Kit page's table and labels show it (shortForm), or as its list has it
void soundText(char* out, size_t size, const Instrument* in, uint8_t sound, bool shortForm)
{
    if (in == nullptr)
    {
        snprintf(out, size, "--");
        return;
    }
    switch (in->kind)
    {
        case kindBeatSlice:
        case kindSlice: snprintf(out, size, "Slice %d", sound + 1); return;
        case kindMidi:
        {
            // the note as the pattern shows it; the list adds General MIDI's name for what the drum machine
            // plays (too wide for the table and the label)
            const char* name = shortForm ? nullptr : gmName(sound);
            if (name != nullptr)
            {
                snprintf(out, size, "%s %s", noteText(shownNote(*in, sound)), name);
            }
            else
            {
                snprintf(out, size, "%s", noteText(shownNote(*in, sound)));
            }
            return;
        }
        case kindPerc:
        {
            const char* part = percPart(sound, shortForm);
            if (part != nullptr)
            {
                if (shortForm)
                {
                    snprintf(out, size, "%s %s", part, noteText(sound));
                }
                else
                {
                    snprintf(out, size, "%s %s", noteText(sound), part);
                }
                return;
            }
            break;
        }
        default: break;
    }
    snprintf(out, size, "%s", noteText(sound));
}

void buildSoundRows(const Instrument* in)
{
    if (in == nullptr || (in->kind == soundKind && in->slices == soundSlices && middleC() == soundMiddleC))
    {
        return;
    }
    soundKind = in->kind;
    soundSlices = in->slices;
    soundMiddleC = middleC(); // a MIDI list's notes allow for it
    const uint16_t n = soundCount(in);
    for (uint16_t i = 0; i < n; i++)
    {
        soundText(soundTexts[i], sizeof(soundTexts[i]), in, static_cast<uint8_t>(i), false);
        soundRows[i] = soundTexts[i];
    }
}

// ---- FX -----------------------------------------------------------------------------------------

constexpr uint8_t kFxRows = FX_COUNT - FX_COUNT_HIDDEN_FXes;

uint8_t fxRow(uint8_t type)
{
    return interfaceGlobals.fxIdToName(type);
}

bool fxRange(uint8_t type, uint8_t& min, uint8_t& max)
{
    const uint8_t row = fxRow(type);
    if (row == 0 || row >= kFxRows)
    {
        return false;
    }
    min = static_cast<uint8_t>(sequencer.getFxMin(type));
    max = static_cast<uint8_t>(sequencer.getFxMax(type));
    return true;
}

// The FX as the pattern shows it: its letter and value, "----" for none
void fxText(char* out, size_t size, uint8_t type, uint8_t value)
{
    if (type == kFxNone || size < 6)
    {
        snprintf(out, size, "----");
        return;
    }
    out[0] = interfaceGlobals.fxNames[fxRow(type)][0]; // "C - Chance": C
    sequencer.makeFxValLabelWithAlgin(out + 1, 4, type, value, Sequencer::fxValLabelAlign_right);
}

// The cursor's step's FX: 0 FX 1, 1 FX 2. A Slice row's FX 1 is its slice: fixed.
uint8_t* stepFx(uint8_t which)
{
    return &s().fx[rowAt][rowStep()][which * 2];
}

bool fxFixed(uint8_t which)
{
    const Instrument* in = instrumentOf(s().row[rowAt].instrument);
    return which == 0 && in != nullptr && in->kind == kindSlice;
}

// ---- the region and the writing -----------------------------------------------------------------

uint8_t trackLength(uint8_t track, uint8_t patternLength)
{
#if MT_HAS_TRACKLEN
    if (on(Mod::tracklen))
    {
        return static_cast<uint8_t>(
          tracklen::ownLength(tracklen::stored(mtProject.values.actualPattern, track), patternLength));
    }
#endif
    (void)track;
    return patternLength;
}

// The region (7.1): the selection's steps, or the whole pattern, cut per track at its own length; tracks from
// the cursor's (or the selection's first) on, those the project shows. False if none.
bool findRegion()
{
    cPatternEditor& e = editor();
    const uint8_t patternLength = sequencer.getPatternLength();
    int track = e.trackerPattern.actualTrack;
    int firstStep = 0;
    int lastStep = patternLength - 1;
    if (isMultiSelection())
    {
        const int a = e.trackerPattern.selectStartTrack;
        const int b = e.trackerPattern.selectEndTrack;
        track = a < b ? a : b;
        if (!e.trackerPattern.selectColumn)
        {
            firstStep = e.trackerPattern.selectStartStep;
            lastStep = e.trackerPattern.selectEndStep;
            if (firstStep > lastStep)
            {
                const int t = firstStep;
                firstStep = lastStep;
                lastStep = t;
            }
        }
    }
    if (track < 0 || track >= kTracks || firstStep < 0)
    {
        return false;
    }
    firstTrack = static_cast<uint8_t>(track);
    regionFirst = static_cast<uint8_t>(firstStep);
    const uint8_t shown = getProjectMaxTracks();
    bool any = false;
    for (uint8_t t = 0; t < kTracks; t++)
    {
        region[t] = 0;
        if (t < firstTrack || t >= shown)
        {
            continue;
        }
        const int last = lastStep < trackLength(t, patternLength) - 1 ? lastStep : trackLength(t, patternLength) - 1;
        if (last < firstStep)
        {
            continue;
        }
        const int length = last - firstStep + 1;
        region[t] = static_cast<uint8_t>(length > kMaxLength ? kMaxLength : length);
        any = true;
    }
    return any;
}

// A step as CE's empty one, written note first so the interrupt never plays a note with half its step
void clearStepIn(Step& to)
{
    if (to.note == Sequencer::STEP_NOTE_EMPTY && to.instrument == 0 && to.volume == Sequencer::STEP_VELO_DEFAULT &&
        to.micromove == -1 && to.fx[0].type == 0 && to.fx[1].type == 0)
    {
        return;
    }
    to.note = Sequencer::STEP_NOTE_EMPTY;
    to.instrument = 0;
    to.micromove = -1;
    to.volume = Sequencer::STEP_VELO_DEFAULT;
    to.fx[0].type = 0;
    to.fx[0].value = 0;
    to.fx[1].type = 0;
    to.fx[1].value = 0;
}

void clearTrack(void* ctx, uint8_t track)
{
    (void)ctx;
    memset(hitBits[track], 0, sizeof(hitBits[track]));
}

// A hit (7.3): the step is replaced whole. CE stores FX 1 as fx[1] and FX 2 as fx[0] (cPatternEditor::
// cancelPopups, refreshPattern). The fields go in the order instrument, m, V, FX, note (7.5).
void writeStep(void* ctx, uint8_t track, uint8_t step, const Written& w)
{
    (void)ctx;
    Step& to = openedOn->track[track].step[regionFirst + step];
    to.instrument = static_cast<uint8_t>(w.instrument >= 0 ? w.instrument : 0);
    to.micromove = w.micromove;
    to.volume = w.volume >= 0 ? w.volume : static_cast<int8_t>(Sequencer::STEP_VELO_DEFAULT);
    to.fx[1].type = w.fx[0];
    to.fx[1].value = w.fx[1];
    to.fx[0].type = w.fx[2];
    to.fx[0].value = w.fx[3];
    to.note = w.note;
    hitBits[track][step / 8] = static_cast<uint8_t>(hitBits[track][step / 8] | 1u << (step % 8));
}

bool onItsPattern()
{
    return sequencer.getPatternToUI() == openedOn && mtProject.values.actualPattern == openedNumber;
}

void restoreTrack(uint8_t t)
{
    if (region[t] != 0)
    {
        memcpy(&openedOn->track[t].step[regionFirst], &copy.track[t].step[regionFirst], region[t] * sizeof(Step));
    }
}

// The beat into the pattern TR T0T opened on, wherever it is now: the tracks it writes cleared whole over the
// region but for their hits, and the tracks it wrote before and doesn't now put back from the copy.
//
// Muted rows write nothing. While it's the preview, Solo silences the rest, and a silent row's hits are
// note-offs, which end a Roll that's still going; `kept` (Fill) ignores Solo and leaves those steps empty.
uint8_t silentRows()
{
    return soloRows ? static_cast<uint8_t>(~soloRows) : mutedRows(s());
}

void writeBeat(bool kept = false)
{
    place(s(), instruments, firstTrack, placement);
    const uint16_t tracks = fill(s(), instruments, middleC(), firstTrack, region, clearTrack, writeStep, nullptr,
                                 leftOutHits, kept ? mutedRows(s()) : silentRows(), !kept);
    for (uint8_t t = 0; t < kTracks; t++)
    {
        if (tracks >> t & 1)
        {
            for (uint8_t i = 0; i < region[t]; i++)
            {
                if (!(hitBits[t][i / 8] >> (i % 8) & 1))
                {
                    clearStepIn(openedOn->track[t].step[regionFirst + i]);
                }
            }
        }
        else if (writtenTracks >> t & 1)
        {
            restoreTrack(t);
        }
    }
    writtenTracks = tracks;
    wroteAny = true;
}

void restoreCopy()
{
    for (uint8_t t = 0; t < kTracks; t++)
    {
        if (writtenTracks >> t & 1)
        {
            restoreTrack(t);
        }
    }
    writtenTracks = 0;
}

// ---- the library: names on the card ------------------------------------------------------------

constexpr char kKitsDir[] = "/Mods/TR T0T/Kits";
constexpr char kBeatsDir[] = "/Mods/TR T0T/Beats";

const char* suffixOf(bool kits)
{
    return kits ? ".ttk" : ".ttb";
}

bool cardFree(bool lent)
{
    return !lent && newFileManager.getStatus() == fmIdle && cardFreeOfPatternLoad();
}

uint8_t listNames(const char* dir, const char* suffix, char (*names)[kNameSize + 4])
{
    const size_t n = trtotFiles().list(dir, suffix, &names[0][0], kLibraryMax, kNameSize + 4);
    uint8_t kept = 0;
    for (size_t i = 0; i < n; i++)
    {
        char* name = names[i];
        const size_t length = strlen(name);
        if (length > 4)
        {
            name[length - 4] = 0; // the suffix
        }
        if (validName(name))
        {
            if (kept != i)
            {
                memcpy(names[kept], name, kNameSize);
            }
            kept++;
        }
    }
    return kept;
}

void buildPickRows()
{
    for (uint8_t i = 0; i <= kBeats; i++)
    {
        beatRows[i] = beatName(i);
    }
    for (uint8_t i = 0; i < savedBeatsCount; i++)
    {
        beatRows[1 + kBeats + i] = savedBeats[i];
        libraryBeatRows[i] = savedBeats[i];
    }
    for (uint8_t i = 0; i < savedKitsCount; i++)
    {
        libraryKitRows[i] = savedKits[i];
    }
}

void libraryPath(char* out, size_t size, bool kits, const char* name, const char* suffix)
{
    snprintf(out, size, "%s/%s%s", kits ? kKitsDir : kBeatsDir, name, suffix);
}

// What a Save cut short (a power cut) leaves: <name>.bak with no <name>.ttk is the old file, put back; a .bak
// beside its file and any .tmp are removed. names is scratch for the listing.
void tidyLibrary(bool kits, char (*names)[kNameSize + 4])
{
    FileIo& io = trtotFiles();
    const char* dir = kits ? kKitsDir : kBeatsDir;
    char from[64];
    char to[64];
    size_t n = io.list(dir, ".bak", &names[0][0], kLibraryMax, kNameSize + 4);
    for (size_t i = 0; i < n; i++)
    {
        names[i][strlen(names[i]) - 4] = 0;
        libraryPath(from, sizeof(from), kits, names[i], ".bak");
        libraryPath(to, sizeof(to), kits, names[i], suffixOf(kits));
        if (!io.exists(to))
        {
            io.rename(from, to);
        }
        else
        {
            io.remove(from);
        }
    }
    n = io.list(dir, ".tmp", &names[0][0], kLibraryMax, kNameSize + 4);
    for (size_t i = 0; i < n; i++)
    {
        snprintf(from, sizeof(from), "%s/%s", dir, names[i]);
        io.remove(from);
    }
}

void showSaved()
{
    buildPickRows();
    libraryKit = static_cast<uint8_t>(clampTo(libraryKit, 0, savedKitsCount ? savedKitsCount - 1 : 0));
    libraryBeat = static_cast<uint8_t>(clampTo(libraryBeat, 0, savedBeatsCount ? savedBeatsCount - 1 : 0));
}

void readLibrary()
{
    tidyLibrary(true, savedKits);
    savedKitsCount = listNames(kKitsDir, ".ttk", savedKits);
    tidyLibrary(false, savedBeats);
    savedBeatsCount = listNames(kBeatsDir, ".ttb", savedBeats);
    listed = true;
    pendingKit = -1; // a pick waiting for the card was a place in the list before
    pendingBeat = -1;
    showSaved();
}

// A file that can't be read leaves the list until the card is read again
void dropSaved(bool kits, uint8_t index)
{
    char(*names)[kNameSize + 4] = kits ? savedKits : savedBeats;
    uint8_t& count = kits ? savedKitsCount : savedBeatsCount;
    if (index >= count)
    {
        return;
    }
    memmove(names[index], names[index + 1], static_cast<size_t>(count - index - 1) * sizeof(names[0]));
    count--;
    showSaved();
}

// A saved file into the settings; false if it can't be read. The file is read into jobData's room, so only
// while no job holds it (update()).
bool readSaved(bool kits, uint8_t index)
{
    char path[64];
    libraryPath(path, sizeof(path), kits, kits ? savedKits[index] : savedBeats[index], suffixOf(kits));
    const size_t n = trtotFiles().read(path, jobData, kJobDataSize);
    if (kits ? !decodeKit(jobData, n, s()) : !decodeBeat(jobData, n, s()))
    {
        return false;
    }
    if (kits)
    {
        snprintf(s().kitName, kNameSize, "%s", savedKits[index]);
    }
    else
    {
        s().beat = kSavedBeat;
        snprintf(s().beatName, kNameSize, "%s", savedBeats[index]);
    }
    clamp(s());
    return true;
}

size_t encodeFile(bool kits, uint8_t* data)
{
    return kits ? encodeKit(s(), data) : encodeBeat(s(), data);
}

// Save: <name>.tmp is written whole, then takes the name. A file there already becomes <name>.bak first and
// goes last, so a power cut leaves the old file or the new one (tidyLibrary).
bool saveFile(bool kits, const char* name)
{
    FileIo& io = trtotFiles();
    io.makeDir("/Mods");
    io.makeDir("/Mods/TR T0T");
    io.makeDir(kits ? kKitsDir : kBeatsDir);
    char tmp[64];
    char file[64];
    char bak[64];
    libraryPath(tmp, sizeof(tmp), kits, name, ".tmp");
    libraryPath(file, sizeof(file), kits, name, suffixOf(kits));
    libraryPath(bak, sizeof(bak), kits, name, ".bak");
    if (!io.write(tmp, jobData, jobDataSize))
    {
        io.remove(tmp);
        return false;
    }
    const bool replacing = io.exists(file);
    if (replacing)
    {
        io.remove(bak);
        if (!io.rename(file, bak))
        {
            io.remove(tmp);
            return false;
        }
    }
    if (!io.rename(tmp, file))
    {
        if (replacing)
        {
            io.rename(bak, file);
        }
        io.remove(tmp);
        return false;
    }
    if (replacing)
    {
        io.remove(bak);
    }
    return true;
}

int savedIndex(bool kits)
{
    const char* name = kits ? s().kitName : s().beatName;
    const uint8_t count = kits ? savedKitsCount : savedBeatsCount;
    for (uint8_t i = 0; i < count && name[0]; i++)
    {
        if (strcmp(kits ? savedKits[i] : savedBeats[i], name) == 0)
        {
            return i;
        }
    }
    return -1;
}

// ---- what a column shows, and its edits ---------------------------------------------------------

void buildTextRows()
{
    for (uint8_t i = 0; i < kSpeeds; i++)
    {
        speedRows[i] = speedName(i);
    }
    instrumentRows[0] = "--";
    mtPopups.listInstruments(stepPopupInstr); // CE's names, as its Instrument popup has them
    for (uint8_t i = 0; i < kTotalInstrumentsCount; i++)
    {
        instrumentRows[1 + i] = interfaceGlobals.ptrIntrumentsNames[i];
    }
    soundKind = 255;
}

int16_t beatAt()
{
    if (s().beat == kSavedBeat)
    {
        const int i = savedIndex(false);
        return static_cast<int16_t>(i >= 0 ? 1 + kBeats + i : 0);
    }
    return s().beat <= kBeats ? s().beat : 0;
}

const char* beatText()
{
    return s().beat == kSavedBeat ? s().beatName : beatName(s().beat);
}

uint8_t stepValue()
{
    return s().step[rowAt][rowStep()];
}

void describe(Item item, uint8_t c, Column& col)
{
    char* text = valueTexts[c];
    const size_t size = sizeof(valueTexts[c]);
    text[0] = 0;
    col.value = text;
    Settings& st = s();
    const Row& kit = st.row[kitRow()];
    if (noStep(item))
    {
        col.title = item == itVelocity ? "Velocity" : item == itFx1 ? "Fx 1" : "Fx 2";
        col.value = item == itVelocity ? "--" : "----";
        col.grey = true;
        return;
    }
    if (wholeBeat(item))
    {
        col.title = shiftShown ? "Duplicate" : "Length"; // CE's Duplicate Pattern
        col.value = shiftShown ? "Beat" : lengthText(text, size, longest(st));
        col.grey = shiftShown && !canDuplicate(st);
        return;
    }
    switch (item)
    {
        case itNone:
        case itBeatLength: break;
        case itPreview:
            col.title = "Show";
            pageText(text, size, previewPage);
            break;
        case itBeat:
            col.title = "Beat";
            col.value = beatText();
            col.rows = beatRows;
            col.count = static_cast<uint16_t>(1 + kBeats + savedBeatsCount);
            col.at = beatAt();
            break;
        case itSpeed:
            col.title = "Speed";
            col.value = speedName(st.speed);
            col.rows = speedRows;
            col.count = kSpeeds;
            col.at = st.speed;
            break;
        case itLayout:
            col.title = "Layout";
            col.value = kLayoutShort[st.layout < kLayouts ? st.layout : 0];
            col.rows = kLayoutRows;
            col.count = kLayouts;
            col.at = st.layout;
            break;
        case itRow:
            if (allRows)
            {
                col.title = "Row";
                col.value = "All";
                break;
            }
            col.title = shiftShown ? "Solo" : "Row";
            col.value = shiftShown ? kOnOff[soloRows >> rowAt & 1] : shortName(st.row[rowAt].name);
            break;
        case itLength:
            col.title = shiftShown ? "Mute" : "Length";
            if (shiftShown)
            {
                col.value = kOnOff[st.row[rowAt].muted ? 1 : 0];
                break;
            }
            lengthText(text, size, st.row[rowAt].length);
            break;
        case itVelocity:
        {
            col.title = "Velocity";
            const uint8_t v = stepValue();
            if (v == 0)
            {
                col.value = "--";
            }
            else if (v & kMuted)
            {
                col.value = "Muted";
            }
            else if (accentAt(st, rowAt, rowStep()))
            {
                snprintf(text, size, "Acc %d", v);
            }
            else
            {
                snprintf(text, size, "%d", v);
            }
            break;
        }
        case itFx1:
        case itFx2:
        {
            const uint8_t which = item == itFx1 ? 0 : 1;
            col.title = which ? "Fx 2" : "Fx 1"; // as CE's Fill ("Fill Fx 1")
            if (fxFixed(which))
            {
                col.value = "S";
                col.grey = true;
                break;
            }
            const uint8_t* fx = stepFx(which);
            fxText(text, size, fx[0], fx[1]);
            break;
        }
        case itKitRow:
            col.title = "Row";
            if (kitAt == 0)
            {
                col.value = "All";
            }
            else
            {
                snprintf(text, size, "%d", kitAt);
            }
            break;
        case itName:
            col.title = "Name";
            col.value = kitAt == 0 ? "--" : shortName(kit.name);
            break;
        case itInstr:
            col.title = accentView ? "Acc. Instr." : "Instrument";
            instrumentShort(text, size, accentView ? kit.accentInstrument : kit.instrument);
            break;
        case itSound:
        {
            col.title = accentView ? "Acc. Sound" : "Sound";
            const uint8_t instr = accentView ? kit.accentInstrument : kit.instrument;
            if (kitAt == 0 || instr == 0)
            {
                col.value = "--";
            }
            else
            {
                soundText(text, size, instrumentOf(instr), accentView ? kit.accentSound : kit.sound, true);
            }
            break;
        }
        case itTrack:
            col.title = "Track";
            if (kit.track == kTrackOff)
            {
                col.value = "Off";
            }
            else if (kit.track == kTrackAuto)
            {
                col.value = "Auto";
            }
            else
            {
                snprintf(text, size, "%d", kit.track - 1);
            }
            break;
        case itShow:
            col.title = "Show";
            col.value = kShowRows[libraryBeats ? 1 : 0];
            col.rows = kShowRows;
            col.count = 2;
            col.at = libraryBeats ? 1 : 0;
            break;
        case itLibName:
            col.title = "Name"; // the list above has the whole name: no second line
            col.rows = libraryBeats ? libraryBeatRows : libraryKitRows;
            col.count = libraryBeats ? savedBeatsCount : savedKitsCount;
            col.at = libraryBeats ? libraryBeat : libraryKit;
            col.width = 4;
            break;
        case itLoad:
        case itLibDelete:
            col.title = item == itLoad ? "Load" : "Delete";
            col.button = "";
            col.enabled = listed && !lentNow && job == jobNone && (libraryBeats ? savedBeatsCount : savedKitsCount) > 0;
            break;
        case itSave:
            col.title = "Save";
            col.button = "";
            col.enabled = listed && !lentNow && job == jobNone;
            break;
    }
}

// A pick in the Beat list: index into its rows.
void pickBeat(int index)
{
    if (index <= 0)
    {
        s().beat = 0;
        return;
    }
    if (index <= kBeats)
    {
        loadBeat(s(), static_cast<uint8_t>(index));
        s().beat = static_cast<uint8_t>(index);
        takeOwnLengths(s(), ownLengths);
        stepAt = 0;
        previewPage = 0;
        keepCursorShown();
        return;
    }
    pendingBeat = static_cast<int16_t>(index - 1 - kBeats); // read in update(), when the card is free
}

// What an edit can change, to tell if it did
struct Before
{
    Row row[kRows];
    uint8_t speed;
    uint8_t layout;
    uint8_t step;
    uint8_t fx[4];
    bool accent;
};

void takeBefore(Before& b)
{
    memcpy(b.row, s().row, sizeof(b.row));
    b.speed = s().speed;
    b.layout = s().layout;
    b.step = stepValue();
    memcpy(b.fx, s().fx[rowAt][rowStep()], 4);
    b.accent = accentAt(s(), rowAt, rowStep());
}

bool sameAs(const Before& b)
{
    return memcmp(b.row, s().row, sizeof(b.row)) == 0 && b.speed == s().speed && b.layout == s().layout &&
           b.step == stepValue() && memcmp(b.fx, s().fx[rowAt][rowStep()], 4) == 0 &&
           b.accent == accentAt(s(), rowAt, rowStep());
}

bool editsBeat(Item item)
{
    return item == itLength || item == itBeatLength || item == itVelocity || item == itFx1 || item == itFx2;
}

bool editsKit(Item item)
{
    return item == itName || item == itInstr || item == itSound || item == itTrack;
}

// The FX columns while their list is held: the jog picks the FX, not its value
bool pickingFx(Item item)
{
    return heldOpen && (item == itFx1 || item == itFx2);
}

void setFxType(uint8_t which, uint8_t type)
{
    uint8_t* fx = stepFx(which);
    if (type != fx[0]) // another FX starts at CE's value for it, as in the pattern
    {
        fx[0] = type;
        fx[1] = static_cast<uint8_t>(type == kFxNone ? 0 : sequencer.getFxDefault(type));
    }
}

// The jog or Up/Down on a column. True if the beat changes.
bool change(Item item, int16_t delta)
{
    Settings& st = s();
    if (noStep(item))
    {
        return false;
    }
    Before before;
    takeBefore(before);
    Row& kit = st.row[kitRow()];
    switch (item)
    {
        case itBeat:
        {
            const int count = 1 + kBeats + savedBeatsCount;
            const int to = clampTo(beatAt() + delta, 0, count - 1);
            if (to == beatAt())
            {
                return false;
            }
            pickBeat(to);
            return true; // a pick, which a saved one changes only once it's read
        }
        case itSpeed: st.speed = static_cast<uint8_t>(clampTo(st.speed + delta, 0, kSpeeds - 1)); break;
        case itLayout: st.layout = static_cast<uint8_t>(clampTo(st.layout + delta, 0, kLayouts - 1)); break;
        case itRow:
            pickRow(clampTo(rowPick() + delta, 0, kRows));
            keepCursorShown();
            return false;
        case itPreview:
            previewPage = static_cast<uint8_t>(clampTo(previewPage + delta, 0, stepPages() - 1));
            return false;
        case itLength:
        case itBeatLength:
            if (wholeBeat(item))
            {
                setBeatLength(st, ownLengths, static_cast<uint8_t>(clampTo(longest(st) + delta, 1, kMaxLength)));
            }
            else
            {
                setRowLength(st, ownLengths, rowAt,
                             static_cast<uint8_t>(clampTo(st.row[rowAt].length + delta, 1, kMaxLength)));
            }
            keepCursorShown();
            break;
        case itVelocity:
        {
            const uint8_t v = velocityValue(st, rowAt, rowStep()); // past 100 is the accent
            if (v == 0)
            {
                if (delta <= 0)
                {
                    return false;
                }
                setVelocity(st, rowAt, rowStep(), kMaxVelocity); // the first turn adds a hit at 100
            }
            else
            {
                const int to = v + delta;
                setVelocity(st, rowAt, rowStep(), static_cast<uint8_t>(clampTo(to, 0, kAccentVelocity)));
            }
            break;
        }
        case itFx1:
        case itFx2:
        {
            const uint8_t which = item == itFx1 ? 0 : 1;
            if (fxFixed(which))
            {
                return false;
            }
            uint8_t* fx = stepFx(which);
            if (pickingFx(item))
            {
                setFxType(which, static_cast<uint8_t>(interfaceGlobals.fxNameToId(
                                   static_cast<int16_t>(clampTo(fxRow(fx[0]) + delta, 0, kFxRows - 1)))));
                break;
            }
            uint8_t min = 0;
            uint8_t max = 0;
            if (!fxRange(fx[0], min, max))
            {
                return false;
            }
            fx[1] = static_cast<uint8_t>(clampTo(fx[1] + delta, min, max));
            break;
        }
        case itKitRow: kitAt = static_cast<uint8_t>(clampTo(kitAt + delta, 0, kRows)); return false;
        case itName:
            if (kitAt == 0)
            {
                return false;
            }
            setName(st, kitRow(), static_cast<uint8_t>(clampTo(kit.name + delta, 0, kNames - 1)), instruments);
            break;
        case itInstr:
        {
            const uint8_t current = accentView ? kit.accentInstrument : kit.instrument;
            const uint8_t to =
              instrumentAt(static_cast<uint8_t>(clampTo(instrumentRow(current) + delta, 0, kTotalInstrumentsCount)));
            for (uint8_t r = 0; r < kRows; r++)
            {
                if (kitAt == 0 || r == kitRow())
                {
                    if (accentView)
                    {
                        setAccentInstrument(st, r, to, instruments);
                    }
                    else
                    {
                        setInstrument(st, r, to, instruments);
                    }
                }
            }
            break;
        }
        case itSound:
        {
            const uint8_t instr = accentView ? kit.accentInstrument : kit.instrument;
            const uint16_t count = soundCount(instrumentOf(instr));
            if (kitAt == 0 || count == 0)
            {
                return false;
            }
            uint8_t& sound = accentView ? kit.accentSound : kit.sound;
            sound = static_cast<uint8_t>(clampTo(sound + delta, 0, count - 1));
            break;
        }
        case itTrack:
            for (uint8_t r = 0; r < kRows; r++)
            {
                if (kitAt == 0 || r == kitRow())
                {
                    st.row[r].track = static_cast<uint8_t>(clampTo(st.row[r].track + delta, kTrackOff, kTracks + 1));
                }
            }
            break;
        case itShow: libraryBeats = delta > 0; return false;
        case itLibName:
        {
            uint8_t& at = libraryBeats ? libraryBeat : libraryKit;
            const uint8_t count = libraryBeats ? savedBeatsCount : savedKitsCount;
            at = static_cast<uint8_t>(clampTo(at + delta, 0, count ? count - 1 : 0));
            return false;
        }
        default: return false;
    }
    if (sameAs(before))
    {
        return false; // already at the end: not an edit, so the beat or kit keeps its name
    }
    if (editsBeat(item))
    {
        st.beat = 0; // Custom
    }
    if (editsKit(item))
    {
        st.kitName[0] = 0;
    }
    return true;
}

// The pads, as CE takes them: a list's row, as in CE's Fill and its Instrument and Fx popups; Velocity and an
// FX value as the pattern's Volume and FX columns; a sound's note as the pattern's note column, or a slice as
// its Beat Slice notes and the Slice FX. True if the beat changes.
bool changeByPad(uint8_t c, uint8_t padIndex)
{
    if (padIndex >= kPads)
    {
        return false;
    }
    const Item item = kItems[page][c];
    int at = 0;
    int to = padIndex;
    int count = 0;
    if (noStep(item))
    {
        return false;
    }
    switch (item)
    {
        case itBeat: at = beatAt(); count = 1 + kBeats + savedBeatsCount; break;
        case itSpeed: at = s().speed; count = kSpeeds; break;
        case itLayout: at = s().layout; count = kLayouts; break;
        case itRow: at = rowPick(); count = kRows + 1; break;
        case itPreview: at = previewPage; count = stepPages(); break;
        case itLength:
        case itBeatLength:
            // as CE's Length (setActualPatternLength): 4 steps a pad. Those past the longest row do nothing
            at = (wholeBeat(item) ? longest(s()) : s().row[rowAt].length) - 1;
            to = mapClamped<int>(padIndex, 0, kPads - 1, 3, 191);
            count = kMaxLength;
            break;
        case itVelocity:
        {
            // as CE's Volume column (mapClamped(pad, 0, 47, 0, 100), rounded): the first pad none, the last 100.
            // Set here: change()'s first step up from none is 100
            to = (padIndex * kMaxVelocity + (kPads - 1) / 2) / (kPads - 1);
            if (to == velocityValue(s(), rowAt, rowStep()))
            {
                return false;
            }
            setVelocity(s(), rowAt, rowStep(), static_cast<uint8_t>(to));
            s().beat = 0; // Custom
            return true;
        }
        case itFx1:
        case itFx2:
        {
            const uint8_t which = item == itFx1 ? 0 : 1;
            const uint8_t* fx = stepFx(which);
            if (pickingFx(item))
            {
                at = fxRow(fx[0]);
                count = kFxRows;
                break;
            }
            uint8_t min = 0;
            uint8_t max = 0;
            if (fxFixed(which) || !fxRange(fx[0], min, max) || max == min)
            {
                return false;
            }
            const int range = max - min;
            const int last = range < kPads - 1 ? range : kPads - 1;
            at = fx[1] - min;
            to = padIndex >= last ? range : (2 * padIndex * range + last) / (2 * last);
            count = range + 1;
            break;
        }
        case itKitRow: at = kitAt; count = kRows + 1; break;
        case itName: at = s().row[kitRow()].name; count = kNames; break;
        case itInstr: // as CE's Instrument popup: the first pad its list's first instrument; -- is the jog's
            at = instrumentRow(accentView ? s().row[kitRow()].accentInstrument : s().row[kitRow()].instrument);
            to = padIndex + 1;
            count = 1 + kTotalInstrumentsCount;
            break;
        case itSound:
        {
            const Row& kit = s().row[kitRow()];
            const Instrument* in = instrumentOf(accentView ? kit.accentInstrument : kit.instrument);
            at = accentView ? kit.accentSound : kit.sound;
            count = soundCount(in);
            if (noteSound(in)) // the pad's note in the project's pad layout (Scale, Root note)
            {
                to = soundOfNote(*in, mtPadBoard.getNoteFromPad(static_cast<int8_t>(padIndex)));
            } // a slice: the pad from the top left, as CE's Beat Slice notes and its Slice FX value
            break;
        }
        case itTrack: at = s().row[kitRow()].track; count = kTracks + 2; break;
        case itShow: at = libraryBeats ? 1 : 0; count = 2; break;
        case itLibName:
            at = libraryBeats ? libraryBeat : libraryKit;
            count = libraryBeats ? savedBeatsCount : savedKitsCount;
            break;
        default: return false;
    }
    return to < count && to != at && change(item, static_cast<int16_t>(to - at));
}

bool atLast(Item item, uint8_t c)
{
    (void)c;
    const Row& kit = s().row[kitRow()];
    switch (item)
    {
        case itBeat: return beatAt() + 1 >= 1 + kBeats + savedBeatsCount;
        case itSpeed: return s().speed + 1 >= kSpeeds;
        case itLayout: return s().layout + 1 >= kLayouts;
        case itRow: return rowPick() >= kRows;
        case itPreview: return previewPage + 1 >= stepPages();
        case itLength:
        case itBeatLength: return (wholeBeat(item) ? longest(s()) : s().row[rowAt].length) >= kMaxLength;
        case itVelocity: return velocityValue(s(), rowAt, rowStep()) >= kAccentVelocity;
        case itFx1:
        case itFx2:
        {
            uint8_t min = 0;
            uint8_t max = 0;
            const uint8_t* fx = stepFx(item == itFx1 ? 0 : 1);
            return !fxRange(fx[0], min, max) || fx[1] >= max;
        }
        case itKitRow: return kitAt >= kRows;
        case itName: return kit.name + 1 >= kNames;
        case itInstr:
            return instrumentRow(accentView ? kit.accentInstrument : kit.instrument) >= kTotalInstrumentsCount;
        case itSound:
        {
            const uint16_t count = soundCount(instrumentOf(accentView ? kit.accentInstrument : kit.instrument));
            return (accentView ? kit.accentSound : kit.sound) + 1 >= count;
        }
        case itTrack: return kit.track >= kTracks + 1;
        case itShow: return libraryBeats;
        case itLibName:
        {
            const uint8_t count = libraryBeats ? savedBeatsCount : savedKitsCount;
            return (libraryBeats ? libraryBeat : libraryKit) + 1 >= count;
        }
        default: return true;
    }
}

// The button of the column that has the frame already: one on, and from the last value to the first, as
// CE's Fill. True if the beat changes.
bool changeByButton(Item item, uint8_t c)
{
    constexpr int16_t kToFirst = -1000; // past every setting's range: change() stops at the first
    return change(item, atLast(item, c) ? kToFirst : static_cast<int16_t>(1));
}

// ---- the mod's control: the Steps and Kit pages, the Beat page's preview -----------

// Every color is the theme's, by the role CE gives it, read when it's drawn: the panel is a bar's and a list's,
// the cells the pattern's rows, in turn each 4 steps, the texts a label's name and value.
const Theme& theme()
{
    return display.getTheme();
}

uint32_t panelColor() { return theme().activeBarColors[4]; }
uint32_t cellColor(bool other) { return theme().patternTrackerColors[other ? 11 : 12]; }
uint32_t textColor() { return theme().activeLabelsColors[3]; }
uint32_t smallColor() { return theme().activeLabelsColors[0]; }
uint32_t numberColor() { return theme().patternTrackerColors[16]; } // the pattern's row numbers'
uint32_t hitColor() { return theme().activeBarColors[0]; }

int32_t brightness(uint32_t c) { return static_cast<int32_t>((c >> 16 & 0xFF) * 2 + (c >> 8 & 0xFF) * 5 + (c & 0xFF)); }

// Past the row's length, or not heard: a label's background, or its text when it's off if that's brighter. The
// first is the cells' own color on most of the card's themes, the second on Monochrome.
uint32_t repeatColor()
{
    const uint32_t box = theme().activeLabelsColors[1];
    const uint32_t off = theme().inactiveLabelsColors[0];
    return brightness(off) > brightness(box) ? off : box;
}

// The Kit page's row: a tenth of the way from the panel to its text, 0x222222 on Original. CE's lit button is the
// text's own color on some of the card's themes.
uint32_t lineColor()
{
    const uint32_t from = panelColor();
    const uint32_t to = textColor();
    uint32_t c = 0;
    for (uint8_t shift = 0; shift < 24; shift += 8)
    {
        const int32_t a = from >> shift & 0xFF;
        const int32_t b = to >> shift & 0xFF;
        c |= static_cast<uint32_t>(a + (b - a) / 10) << shift;
    }
    return c;
}

// The theme's yellow, or the text's color where the hits are (nearly) that yellow, as on four of the card's themes
uint32_t accentColor()
{
    const uint32_t yellow = theme().yellow;
    int32_t apart = 0;
    for (uint8_t shift = 0; shift < 24; shift += 8)
    {
        const int32_t d = static_cast<int32_t>(yellow >> shift & 0xFF) - static_cast<int32_t>(hitColor() >> shift & 0xFF);
        apart += d < 0 ? -d : d;
    }
    return apart > 130 ? yellow : textColor();
}
constexpr uint32_t kBlack = 0x000000; // on the theme's yellow

uint32_t offColor() // half way to the panel, as CE dims a color (tracker.cpp, dimFx1Color)
{
    return ((smallColor() & 0xFEFEFE) >> 1) + ((panelColor() & 0xFEFEFE) >> 1);
}

// The display list is counted against the frame's 8,172 bytes (CLAUDE.md), so the rectangles go in RECTS
// blocks with a colour word only where it changes, and the texts after them, grouped by colour the same way.
uint32_t lastColor = 0xFFFFFFFF;

void color(uint32_t c)
{
    if (c != lastColor)
    {
        API_COLOR(c);
        lastColor = c;
    }
}

void beginRects()
{
    API_LINE_WIDTH(16);
    API_BEGIN(RECTS);
}

void rect(int16_t x, int16_t y, int16_t w, int16_t h, uint32_t c)
{
    if (w <= 0 || h <= 0)
    {
        return;
    }
    color(c);
    API_VERTEX2F(x, y);
    API_VERTEX2F(x + w - 1, y + h - 1);
}

// The fade at a panel's foot, where the theme has one, as CE's lists and bars draw it (Arp Fill's)
void fade(int16_t x, int16_t y, int16_t w, int16_t h, uint32_t c)
{
    if (theme().bottomScreenShadow == 0)
    {
        return;
    }
    constexpr int16_t height = 12;
    const int16_t top = static_cast<int16_t>(y + h + 2 - height); // it runs on under the panel
    API_SAVE_CONTEXT();
    API_SCISSOR_XY(x, top);
    API_SCISSOR_SIZE(w, height);
    API_CMD_GRADIENT(0, top, c, 0, top + height, 0x0);
    API_RESTORE_CONTEXT();
}

// A page's panel, with the RECTS block open after it
void beginPanel(int16_t x, int16_t w)
{
    beginRects();
    rect(x, kListY, w, kListH, panelColor());
    API_END();
    fade(x, kListY, w, kListH, panelColor());
    beginRects();
}

void outline(int16_t x, int16_t y, int16_t w, int16_t h, int16_t line, uint32_t c)
{
    rect(x, y, w, line, c);
    rect(x, y + h - line, w, line, c);
    rect(x, y, line, h, c);
    rect(x + w - line, y, line, h, c);
}

void drawText(int16_t x, int16_t y, uint8_t font, uint16_t options, const char* str, uint32_t c)
{
    color(c);
    API_CMD_TEXT(x, y, fonts[font].handle, options, str);
}

constexpr uint8_t kFont14 = 0;     // 14 Regular
constexpr uint8_t kFont14Bold = 2; // 14 Bold
constexpr uint8_t kFont17Bold = 3; // 17 Bold
constexpr uint8_t kFont12 = 4;     // 12 Regular

// At the right of the title bar: a hint, or black on yellow what the user has to notice (yellow alone can't be read
// on a light title bar)
void titleHint(const char* str)
{
    drawText(792, 41, kFont14, OPT_RIGHTX | OPT_CENTERY, str, theme().topBarLabelColors[0]);
}

void titleWarning(const char* str)
{
    const int16_t w = static_cast<int16_t>(getTextWidth(&fonts[kFont14], str, static_cast<uint16_t>(strlen(str))));
    beginRects();
    rect(static_cast<int16_t>(792 - w - 8), 32, static_cast<int16_t>(w + 14), 19, theme().yellow);
    API_END();
    drawText(792, 41, kFont14, OPT_RIGHTX | OPT_CENTERY, str, kBlack);
}

// The Steps page (the plan's 4.4)
constexpr int16_t kLaneX = 76;
constexpr int16_t kCellW = 45;
constexpr int16_t kStripY = 58;
constexpr int16_t kNumY = 82;
constexpr int16_t kLaneY = 92;
constexpr int16_t kLaneH = 82;

// The Kit page's table (4.5)
constexpr int16_t kTableX[7] = { 14, 44, 176, 262, 362, 462, 520 };
constexpr int16_t kKitLine = 36; // a line: All and 8 rows fill the height
const char* const kTableHead[7] = { "Row", "Name", "Instrument", "Sound", "Accent", "Track", "Plays on" };

// Plays on, and whether it's a warning
const char* playsOn(uint8_t r, char* out, size_t size, bool& bad)
{
    bad = false;
    switch (placement.status[r])
    {
        case statusOff: return "Off";
        case statusNoInstrument: return "No instrument";
        case statusNoHits: return "No hits";
        case statusShared:
            snprintf(out, size, "Shared from %d", firstTrack + 1);
            return s().row[r].muted ? "Muted" : out;
        case statusSampleHigh: bad = true; return "Not filled: 9-16";
        case statusNoTrack: bad = true; return "Not filled: no track";
        default: break;
    }
    const int8_t t = placement.track[r];
    if (s().row[r].muted)
    {
        return "Muted";
    }
    if (t < 0 || region[t] == 0) // the track isn't shown (Max tracks), or ends before the region
    {
        bad = true;
        snprintf(out, size, "Not filled: track %d", t + 1);
        return out;
    }
    snprintf(out, size, "Track %d", t + 1);
    return out;
}

// The Kit page's warning in the title's place, or nullptr
const char* kitWarning(char* out, size_t size)
{
    bool high = false;
    bool none = false;
    for (uint8_t r = 0; r < kRows; r++)
    {
        high = high || placement.status[r] == statusSampleHigh;
        none = none || placement.status[r] == statusNoTrack ||
               (placement.status[r] == statusOnTrack && region[placement.track[r]] == 0);
    }
    if (high)
    {
        return "Samples don't play on tracks 9-16";
    }
    if (none)
    {
        return "Some rows have no track";
    }
    if (leftOutHits)
    {
        snprintf(out, size, "%d hits left out", leftOutHits);
        return out;
    }
    return nullptr;
}

class cTrTotView : public cDisplayControl
{
  public:
    explicit cTrTotView(strControlProperties* properties)
      : cDisplayControl(controlIdSimpleBox, 1)
    {
        (void)properties;
    }
    void setStyle(uint32_t st) override { style = st; }
    void setText(const char* t) override { text = t; }
    void setValue(int v) override { value = v; }
    void setColors(const uint32_t* c) override { colors = c; }
    void setData(void* d) override { (void)d; }

    void update() override
    {
        if (!opened)
        {
            return;
        }
        lastColor = 0xFFFFFFFF;
        switch (page)
        {
            case pageBeat:
                preview();
                if (!soloHint())
                {
                    titleHint("Shift+Length: duplicate");
                }
                break;
            case pageSteps: steps(); break;
            case pageKit: kitTable(); break;
            default: soloHint(); break;
        }
    }

  private:
    // The Beat page: the kit's rows of the beat, the 16 steps Show says, and the steps it fills at this Speed. Past a
    // row's length its repeats, gray, as on the Steps page
    void preview()
    {
        const Settings& st = s();
        const int16_t x0 = columnX(3);
        constexpr int16_t w = kColumnWidth * 5 - 3;
        constexpr int16_t cell = (w - 60) / 16;
        const uint8_t pages = stepPages();
        const int16_t boxX = static_cast<int16_t>(x0 + (pages <= 6 ? 48 : 12)); // 113-128 needs the room
        const int16_t boxStep = pages <= 4 ? 90 : pages <= 6 ? 72 : 59;
        beginPanel(x0, w);
        for (uint8_t p = 0; p < pages; p++)
        {
            rect(static_cast<int16_t>(boxX + p * boxStep), kListY + 30, boxStep - 4, 16,
                 p == previewPage ? repeatColor() : cellColor(false));
        }
        for (uint8_t r = 0; r < kRows; r++)
        {
            const int16_t y = previewY(r);
            for (uint8_t i = 0; i < 16; i++)
            {
                rect(static_cast<int16_t>(x0 + 48 + i * cell), y, cell - 3, 30, cellColor((i / 4) % 2 != 0));
            }
        }
        for (uint8_t r = 0; r < kRows; r++)
        {
            const int16_t y = previewY(r);
            const uint8_t rowLength = st.row[r].length ? st.row[r].length : 1;
            for (uint8_t i = 0; i < 16; i++)
            {
                const uint8_t step = static_cast<uint8_t>(previewPage * 16 + i);
                const uint8_t v = st.step[r][step % rowLength];
                if (v != 0 && !(v & kMuted))
                {
                    const int16_t h = static_cast<int16_t>(26 * v / 100);
                    rect(static_cast<int16_t>(x0 + 48 + i * cell + 2), static_cast<int16_t>(y + 28 - h), cell - 7, h,
                         step >= rowLength ? repeatColor() : hitColor());
                }
            }
        }
        API_END();

        drawText(x0 + 12, kListY + 14, kFont17Bold, OPT_CENTERY, beatText(), textColor());
        char t[40];
        const uint8_t length = longest(st);
        static const uint8_t kNum[kSpeeds] = { 1, 2, 4, 4, 8 };
        static const uint8_t kDen[kSpeeds] = { 1, 1, 1, 3, 3 };
        const uint8_t sp = st.speed < kSpeeds ? st.speed : 0;
        const int over = (length * kNum[sp] + kDen[sp] - 1) / kDen[sp];
        char n[8];
        char o[8];
        lengthText(n, sizeof(n), length);
        if (over == length)
        {
            snprintf(t, sizeof(t), "%s steps", n);
        }
        else
        {
            snprintf(t, sizeof(t), "%s steps, filled over %s", n, lengthText(o, sizeof(o), over));
        }
        drawText(x0 + w - 12, kListY + 14, kFont14, OPT_CENTERY | OPT_RIGHTX, t, smallColor());
        for (uint8_t p = 0; p < pages; p++)
        {
            drawText(static_cast<int16_t>(boxX + p * boxStep + (pages <= 6 ? 6 : 2)), kListY + 38, kFont12, OPT_CENTERY,
                     pageText(t, sizeof(t), p), p == previewPage ? textColor() : numberColor());
        }
        for (uint8_t r = 0; r < kRows; r++)
        {
            drawText(x0 + 12, static_cast<int16_t>(previewY(r) + 14), kFont14Bold, OPT_CENTERY,
                     shortName(st.row[r].name), hasHits(st, r) ? textColor() : offColor());
        }
    }

    static int16_t previewY(uint8_t r)
    {
        return static_cast<int16_t>(kListY + 54 + r * 38);
    }

    // While rows are soloed, on every page: which. False if none are.
    static bool soloHint()
    {
        if (soloRows == 0)
        {
            return false;
        }
        char t[48] = "Solo:";
        for (uint8_t r = 0; r < kRows; r++)
        {
            if (soloRows >> r & 1)
            {
                const size_t n = strlen(t);
                snprintf(t + n, sizeof(t) - n, " %s", shortName(s().row[r].name));
            }
        }
        if (page == pageSteps && !allRows && (soloRows >> rowAt & 1))
        {
            const size_t n = strlen(t);
            snprintf(t + n, sizeof(t) - n, "   Shift+Row: off");
        }
        titleWarning(t);
        return true;
    }

    static int16_t cellX(uint8_t i)
    {
        return static_cast<int16_t>(kLaneX + i * kCellW);
    }

    // Under the held list: not drawn, as its bytes count against the frame's
    static uint8_t shownCells()
    {
        return heldOpen ? 12 : 16;
    }

    void steps()
    {
        const Settings& st = s();
        const uint8_t pages = stepPages();
        const uint8_t shownPage = static_cast<uint8_t>(stepAt / 16);
        const int16_t boxStep = pages <= 6 ? 90 : 76;
        const uint8_t cells = shownCells();
        constexpr int16_t ch = kLaneH - 6;
        const uint8_t silent = silentRows();
        beginPanel(1, 797);
        for (uint8_t p = 0; p < pages; p++)
        {
            rect(static_cast<int16_t>(kLaneX + p * boxStep), kStripY + 4, boxStep - 4, 16, p == shownPage ? repeatColor() : cellColor(false));
        }
        rect(4, kStripY + 4, 68, 26, cellColor(!allRows)); // All, above row 1
        // the lanes' cells, each group of 4 shaded, drawn by colour: a colour change costs a word
        for (uint8_t shade = 0; shade < 2; shade++)
        {
            for (uint8_t k = 0; k < 4; k++)
            {
                const int16_t y = static_cast<int16_t>(kLaneY + k * kLaneH);
                if ((!allRows && firstRow + k == rowAt) == (shade == 0) && !(soloRows >> (firstRow + k) & 1))
                {
                    rect(4, y, 68, ch, cellColor(shade != 0));
                }
                for (uint8_t i = 0; i < cells; i++)
                {
                    const uint8_t n = static_cast<uint8_t>(shownPage * 16 + i);
                    if ((n / 4) % 2 == shade)
                    {
                        rect(cellX(i), y, kCellW - 3, ch, cellColor(shade != 0));
                    }
                }
            }
        }
        for (uint8_t k = 0; k < 4; k++)
        {
            if (soloRows >> (firstRow + k) & 1)
            {
                rect(4, static_cast<int16_t>(kLaneY + k * kLaneH), 68, ch, theme().yellow);
            }
        }
        // the hits: bars (gray past the row's length or in a silent row), then accents' bars yellow whole (a cap on top
        // of the bar cost a rectangle more each: the frame with a list held came within 250 bytes of the
        // limit in the rig, the plan's 10.1 fallback), then muted outlines
        for (uint8_t pass = 0; pass < 3; pass++)
        {
            for (uint8_t k = 0; k < 4; k++)
            {
                const uint8_t r = static_cast<uint8_t>(firstRow + k);
                const uint8_t length = st.row[r].length ? st.row[r].length : 1;
                const int16_t y = static_cast<int16_t>(kLaneY + k * kLaneH);
                for (uint8_t i = 0; i < cells; i++)
                {
                    const uint8_t n = static_cast<uint8_t>(shownPage * 16 + i);
                    const uint8_t at = static_cast<uint8_t>(n % length);
                    const uint8_t v = st.step[r][at] & static_cast<uint8_t>(~kMuted);
                    const bool muted = (st.step[r][at] & kMuted) != 0;
                    const bool past = n >= length || (silent >> r & 1);
                    if (v == 0)
                    {
                        continue;
                    }
                    const int16_t h = static_cast<int16_t>((ch - 22) * v / 100);
                    const int16_t x = cellX(i);
                    const bool accent = accentAt(st, r, at);
                    if (pass == 0 && !muted && !accent)
                    {
                        rect(x + 4, y + ch - h - 4, kCellW - 11, h, past ? repeatColor() : hitColor());
                    }
                    else if (pass == 1 && !muted && accent)
                    {
                        rect(x + 4, y + ch - h - 4, kCellW - 11, h, past ? repeatColor() : accentColor());
                    }
                    else if (pass == 2 && muted)
                    {
                        outline(x + 4, y + ch - h - 4, kCellW - 11, h, 1, smallColor());
                    }
                }
            }
        }
        // which rows are shown: a scroll bar at the right edge
        rect(794, kLaneY, 3, 4 * kLaneH - 6, theme().activeListColors[6]);
        rect(795, static_cast<int16_t>(kLaneY + (4 * kLaneH - 6) * firstRow / kRows), 2, (4 * kLaneH - 6) / 2,
             theme().activeListColors[2]);
        if (allRows)
        {
            outline(3, kStripY + 3, 70, 28, 2, theme().frameColors[0]);
        }
        else if (rowAt >= firstRow && rowAt < firstRow + 4 && stepAt % 16 < cells)
        {
            outline(cellX(static_cast<uint8_t>(stepAt % 16)) - 2,
                    static_cast<int16_t>(kLaneY + (rowAt - firstRow) * kLaneH - 2), kCellW + 1, ch + 4, 2,
                    theme().frameColors[0]);
        }
        API_END();

        // the texts, by colour
        char t[24];
        for (uint8_t p = 0; p < pages; p++)
        {
            char last[8];
            stepText(t, sizeof(t), p * 16);
            const size_t n = strlen(t);
            snprintf(t + n, sizeof(t) - n, "-%s", stepText(last, sizeof(last), p * 16 + 15));
            drawText(static_cast<int16_t>(kLaneX + p * boxStep + 6), kStripY + 12, kFont12, OPT_CENTERY, t,
                     p == shownPage ? textColor() : numberColor());
        }
        drawText(10, kStripY + 17, kFont14Bold, OPT_CENTERY, "All", allRows ? textColor() : smallColor());
        drawText(69, kStripY + 17, kFont12, OPT_CENTERY | OPT_RIGHTX, lengthText(t, sizeof(t), longest(st)), smallColor());
        snprintf(t, sizeof(t), "Rows %d-%d of %d", firstRow + 1, firstRow + 4, kRows);
        drawText(792, kStripY + 12, kFont12, OPT_CENTERY | OPT_RIGHTX, t, smallColor());
        for (uint8_t i = 0; i < cells; i++)
        {
            stepText(t, sizeof(t), shownPage * 16 + i);
            drawText(static_cast<int16_t>(cellX(i) + (kCellW - 3) / 2), kNumY + 1, kFont12, OPT_CENTERX | OPT_CENTERY,
                     t, i % 4 == 0 ? smallColor() : numberColor());
        }
        for (uint8_t k = 0; k < 4; k++)
        {
            const uint8_t r = static_cast<uint8_t>(firstRow + k);
            const int16_t y = static_cast<int16_t>(kLaneY + k * kLaneH);
            drawText(10, y + 16, kFont17Bold, OPT_CENTERY, shortName(st.row[r].name),
                     soloRows >> r & 1 ? kBlack : silent >> r & 1 ? offColor()
                                                  : !allRows && r == rowAt ? textColor() : smallColor());
        }
        for (uint8_t k = 0; k < 4; k++)
        {
            const uint8_t r = static_cast<uint8_t>(firstRow + k);
            const int16_t y = static_cast<int16_t>(kLaneY + k * kLaneH);
            const bool solo = soloRows >> r & 1;
            instrumentShort(t, sizeof(t), st.row[r].instrument); // Solo or Mute in its place
            drawText(10, y + 38, kFont12, OPT_CENTERY, solo ? "Solo" : st.row[r].muted ? "Mute" : t,
                     solo ? kBlack : st.row[r].muted ? theme().red : smallColor());
            memcpy(t, "Len ", 4);
            lengthText(t + 4, sizeof(t) - 4, st.row[r].length);
            drawText(10, y + 56, kFont12, OPT_CENTERY, t, solo ? kBlack : smallColor());
        }
        // a step's FX letters at the top of its cell, one text a cell ("R C"): a text each cost 1.1 KB more
        // on a full page (the rig's count, 2026-12-18)
        for (uint8_t k = 0; k < 4; k++)
        {
            const uint8_t r = static_cast<uint8_t>(firstRow + k);
            const uint8_t length = st.row[r].length ? st.row[r].length : 1;
            const int16_t y = static_cast<int16_t>(kLaneY + k * kLaneH);
            for (uint8_t i = 0; i < cells; i++)
            {
                const uint8_t n = static_cast<uint8_t>(shownPage * 16 + i);
                const uint8_t at = static_cast<uint8_t>(n % length);
                if (!hasFx(st, r, at))
                {
                    continue;
                }
                char letters[4] = {};
                uint8_t j = 0;
                for (uint8_t f = 0; f < 2; f++)
                {
                    const uint8_t type = st.fx[r][at][f * 2];
                    if (type != kFxNone)
                    {
                        if (j > 0)
                        {
                            letters[j++] = ' ';
                        }
                        letters[j++] = interfaceGlobals.fxNames[fxRow(type)][0];
                    }
                }
                if (j == 0)
                {
                    continue;
                }
                drawText(static_cast<int16_t>(cellX(i) + 5), y + 9, kFont12, OPT_CENTERY, letters,
                         n >= length || (silent >> r & 1) ? offColor() : smallColor());
            }
        }
        if (!heldOpen && !soloHint()) // the list's title is over it
        {
            titleHint(allRows      ? "Length: the whole beat   Shift+Length: duplicate"
                      : shiftShown ? "Solo: only to listen   Mute: left out by Fill"
                                   : "Note, or Velocity past 100: accent   Shift+Note: mute");
        }
    }

    static int16_t kitLineY(uint8_t line)
    {
        return static_cast<int16_t>(kListY + 34 + line * kKitLine);
    }

    void kitTable()
    {
        const Settings& st = s();
        beginPanel(1, 797);
        rect(4, kListY + 30, 790, 1, repeatColor());
        for (uint8_t line = 0; line <= kRows; line++) // All, then the rows
        {
            if (kitAt == 0 || line == kitAt)
            {
                rect(4, kitLineY(line), 790, kKitLine - 3, lineColor());
            }
        }
        API_END();

        for (uint8_t c = 0; c < 7; c++)
        {
            if (heldOpen && c == 6)
            {
                continue;
            }
            drawText(kTableX[c], kListY + 16, kFont12, OPT_CENTERY, kTableHead[c],
                     accentView && c == 4 ? textColor() : smallColor());
        }
        char t[40];
        char cut[40];
        drawText(kTableX[0], kitLineY(0) + 16, kFont14Bold, OPT_CENTERY, "All", textColor());
        drawText(kTableX[1] + 6, kitLineY(0) + 16, kFont14, OPT_CENTERY, "every row", smallColor());
        bool same = st.row[0].instrument != 0;
        for (const Row& row : st.row)
        {
            same = same && row.instrument == st.row[0].instrument;
        }
        if (same) // the one they share
        {
            instrumentLong(t, sizeof(t), st.row[0].instrument);
            drawText(kTableX[2], kitLineY(0) + 16, kFont14, OPT_CENTERY,
                     fitText(cut, sizeof(cut), t, kFont14, kTableX[3] - kTableX[2] - 6), smallColor());
        }
        for (uint8_t r = 0; r < kRows; r++)
        {
            const Row& row = st.row[r];
            const int16_t y = static_cast<int16_t>(kitLineY(static_cast<uint8_t>(r + 1)) + 16);
            snprintf(t, sizeof(t), "%d", r + 1);
            drawText(kTableX[0], y, kFont14Bold, OPT_CENTERY, t, textColor());
            snprintf(t, sizeof(t), "%s %s", shortName(row.name), longName(row.name));
            drawText(kTableX[1], y, kFont14, OPT_CENTERY, fitText(cut, sizeof(cut), t, kFont14, kTableX[2] - kTableX[1] - 6),
                     textColor());
            instrumentLong(t, sizeof(t), row.instrument);
            drawText(kTableX[2], y, kFont14, OPT_CENTERY, fitText(cut, sizeof(cut), t, kFont14, kTableX[3] - kTableX[2] - 6),
                     row.instrument ? textColor() : smallColor());
            soundText(t, sizeof(t), instrumentOf(row.instrument), row.sound, true);
            drawText(kTableX[3], y, kFont14, OPT_CENTERY, fitText(cut, sizeof(cut), t, kFont14, kTableX[4] - kTableX[3] - 6),
                     row.instrument ? textColor() : smallColor());
            soundText(t, sizeof(t), instrumentOf(row.accentInstrument), row.accentSound, true);
            if (row.accentInstrument && row.accentInstrument != row.instrument) // another instrument: its number first
            {
                char instr[8];
                instrumentShort(instr, sizeof(instr), row.accentInstrument);
                char both[40];
                snprintf(both, sizeof(both), "%s %s", instr, t);
                memcpy(t, both, sizeof(t));
            }
            drawText(kTableX[4], y, kFont14, OPT_CENTERY, fitText(cut, sizeof(cut), t, kFont14, kTableX[5] - kTableX[4] - 6),
                     row.accentInstrument ? textColor() : smallColor());
            if (row.track == kTrackOff)
            {
                snprintf(t, sizeof(t), "Off");
            }
            else if (row.track == kTrackAuto)
            {
                snprintf(t, sizeof(t), "Auto");
            }
            else
            {
                snprintf(t, sizeof(t), "%d", row.track - 1);
            }
            drawText(kTableX[5], y, kFont14, OPT_CENTERY, t, textColor());
            if (!heldOpen)
            {
                bool bad = false;
                const char* plays = playsOn(r, t, sizeof(t), bad);
                drawText(kTableX[6], y, kFont14, OPT_CENTERY, plays, bad ? theme().yellow : smallColor());
            }
        }
        if (!heldOpen && !soloHint())
        {
            const char* warn = kitWarning(t, sizeof(t));
            if (warn != nullptr)
            {
                titleWarning(warn);
            }
            else
            {
                titleHint(playShown ? (accentView ? "Note: Switch to: Normal" : "Note: Switch to: Accent")
                                    : (accentView ? "Shift+Note: Preview Sound   Note: Switch to: Normal"
                                                  : "Shift+Note: Preview Sound   Note: Switch to: Accent")); // only stopped
            }
        }
    }
};

// ---- the page on Fill's controls -----------------------------------------------------------------

hControl listControl(uint8_t i)
{
    cPatternEditor& e = editor();
    const hControl all[5] = { e.param3PopupListControl, e.param1PopupListControl, e.param2PopupListControl,
                              e.intstrumentsFromPopupListControl, e.intstrumentsToPopupListControl };
    return all[i];
}

hControl barControl(uint8_t i)
{
    cPatternEditor& e = editor();
    const hControl all[3] = { e.val1PopupBar, e.val2PopupBar, e.val3PopupBar };
    return all[i];
}

void hideFillControls()
{
    cPatternEditor& e = editor();
    for (uint8_t i = 0; i < 5; i++)
    {
        display.setControlHide(listControl(i));
        display.refreshControl(listControl(i));
    }
    for (uint8_t i = 0; i < 3; i++)
    {
        display.setControlHide(barControl(i));
        display.refreshControl(barControl(i));
    }
    display.setControlHide(e.valCancelEmptyPopupBar);
    display.setControlHide(e.valFillEmptyPopupBar);
    display.refreshControl(e.valCancelEmptyPopupBar);
    display.refreshControl(e.valFillEmptyPopupBar);
}

void showFrame()
{
    cPatternEditor& e = editor();
    display.setControlValue(e.frameControl, column);
    display.setControlShow(e.frameControl);
    display.refreshControl(e.frameControl);
}

void lightPad(int pad)
{
    if (pad >= 0 && pad < kPads)
    {
        padsBacklight.setBackLayer(1, mtConfig.values.padsLightBack, static_cast<uint8_t>(pad));
    }
}

// A note's pads, as CE's note column lights them (lightUpPadBoard)
void lightNotePads(int16_t note)
{
    uint8_t lit[kPads];
    if (note >= 0 && note <= 127 && mtPadBoard.countPadsWithNote(static_cast<int8_t>(note), lit))
    {
        for (uint8_t i = 0; i < kPads; i++)
        {
            if (lit[i])
            {
                lightPad(i);
            }
        }
    }
}

// The pads show the value the pads would set, as CE's pattern lights its columns (lightUpPadBoard) and its
// Instrument and Fx popups their pick (lightUpPads): a sound's note, or its slices with the slice brighter;
// the instrument; Velocity as CE's Volume; the FX value, or the FX while its list is held. A held list's row
// too. Not the Beat page's lists, as CE's Fill lights none. finish() gives the pads back to CE.
void lightPads()
{
    padsBacklight.clearGlobalPads(1, 1, 0);
    if (heldPad < kPads) // CE lit the pad pressed (functPads): it stays lit until it's let go
    {
        padsBacklight.setFrontLayer(1, mtConfig.values.padsLightFront, heldPad);
    }
    if (dialog != dialogNone || column >= kColumns)
    {
        return;
    }
    const Row& kit = s().row[kitRow()];
    switch (kItems[page][column])
    {
        case itSound:
        {
            const Instrument* in = instrumentOf(accentView ? kit.accentInstrument : kit.instrument);
            const uint8_t sound = accentView ? kit.accentSound : kit.sound;
            if (kitAt == 0 || in == nullptr)
            {
                break;
            }
            if (noteSound(in))
            {
                lightNotePads(shownNote(*in, sound));
            }
            else if (in->kind == kindBeatSlice) // as CE's note column on a Beat Slice instrument
            {
                for (uint8_t i = 0; i < in->slices && i < kPads; i++)
                {
                    lightPad(i);
                }
                if (sound < kPads)
                {
                    padsBacklight.setFrontLayer(1, mtConfig.values.padsLightFront, sound);
                }
            }
            else // as the Slice FX's value
            {
                lightPad(sound);
            }
            break;
        }
        case itInstr:
        {
            lightPad(instrumentRow(accentView ? kit.accentInstrument : kit.instrument) - 1); // as Instrument shows
            break;
        }
        case itLength: // as CE's Length (lightUpPadBoard)
        case itBeatLength:
            if (!shiftShown)
            {
                const uint8_t length = wholeBeat(kItems[page][column]) ? longest(s()) : s().row[rowAt].length;
                lightPad(mapClamped<int>(length - 1, 3, 191, 0, kPads - 1));
            }
            break;
        case itVelocity:
        {
            const uint8_t v = velocityValue(s(), rowAt, rowStep());
            if (v > 0)
            {
                lightPad(((v > kMaxVelocity ? kMaxVelocity : v) * (kPads - 1) + kMaxVelocity / 2) / kMaxVelocity);
            }
            break;
        }
        case itFx1:
        case itFx2:
        {
            const uint8_t which = kItems[page][column] == itFx1 ? 0 : 1;
            const uint8_t* fx = stepFx(which);
            uint8_t min = 0;
            uint8_t max = 0;
            if (pickingFx(kItems[page][column]))
            {
                lightPad(fxRow(fx[0]));
            }
            else if (fx[0] != 0 && !fxFixed(which) && fxRange(fx[0], min, max) && max > min && fx[1] >= min &&
                     fx[1] <= max)
            {
                const int last = max - min < kPads - 1 ? max - min : kPads - 1;
                lightPad(((fx[1] - min) * last * 2 + (max - min)) / (2 * (max - min)));
            }
            break;
        }
        case itKitRow:
            if (heldOpen)
            {
                lightPad(kitAt);
            }
            break;
        default: break;
    }
}

void showPage()
{
    cPatternEditor& e = editor();
    hideFillControls();
    lightPads();
    for (uint8_t i = 0; i < 8; i++) // as CE's Fill sets them; the name keyboard changes them
    {
        display.setControlStyle(e.label[i],
                                controlStyleCenterX | controlStyleCenterY | controlStyleFont3 | controlStyleShow);
        display.setControlStyle2(e.label[i], controlStyleCenterX | controlStyleCenterY | controlStyleFont2);
    }

    uint8_t nextList = 0;
    for (uint8_t c = 0; c < kColumns; c++)
    {
        Column col;
        describe(kItems[page][c], c, col);
        const int16_t x = columnX(c);
        int16_t fy = kListY;
        int16_t fh = kListH;
        int16_t fw = static_cast<int16_t>(kColumnWidth * col.width - 3);
        if (listsPage() && col.rows != nullptr && nextList < 5)
        {
            strList& l = lists[nextList];
            l.linesCount = 13; // as CE's Fill
            l.length = col.count;
            l.start = col.at;
            l.data = const_cast<char**>(col.rows);
            l.lineWidthMax = static_cast<uint16_t>(kColumnWidth * col.width - 30);
            l.lineTextLenMax = static_cast<uint16_t>(col.width > 1 ? kNameSize - 1 : 15);
            const hControl h1 = listControl(nextList++);
            display.setControlPosition(h1, x, kListY);
            display.setControlSize(h1, fw, kListH);
            display.setControlData(h1, &l);
            display.setControlValue(h1, col.count ? col.at : -1);
            display.setControlShow(h1);
            display.refreshControl(h1);
        }
        else if (page != pageLibrary) // the frame is on the label: also the Beat page's columns under the preview
        {
            fy = kLabelY;
            fh = kLabelH;
        }
        framePlaces[c][0] = static_cast<uint16_t>(x);
        framePlaces[c][1] = static_cast<uint16_t>(fy);
        framePlaces[c][2] = static_cast<uint16_t>(fw);
        framePlaces[c][3] = static_cast<uint16_t>(fh);

        display.setControlText(e.label[c], col.title);
        if (col.button != nullptr) // its second line is the rest of its name, in the first's font and color
        {
            display.setControlStyle2(e.label[c], controlStyleCenterX | controlStyleCenterY | controlStyleFont3);
            display.setControlText2(e.label[c], col.button);
            display.setControlValue(e.label[c], col.button[0] ? 1 : 0);
            display.setControlColors(e.label[c], col.enabled ? display.getTheme().activeButtonLabelsColors
                                                             : display.getTheme().inactiveButtonLabelsColors);
        }
        else
        {
            const bool second = col.value != nullptr && col.value[0] != 0;
            display.setControlText2(e.label[c], second ? fitValue(c, col.value) : "");
            display.setControlValue(e.label[c], second ? 1 : 0);
            display.setControlColors(e.label[c], col.grey ? display.getTheme().inactiveLabelsColors
                                                          : display.getTheme().activeLabelsColors);
        }
        display.refreshControl(e.label[c]);
    }
    for (uint8_t c = 0; c < kColumns; c++)
    {
        e.frameData.places[c] = &framePlaces[c][0];
    }
    e.frameData.placesCount = kColumns;

    display.setControlText(e.label[5], "More");
    display.setControlText2(e.label[5], "");
    display.setControlText(e.label[6], "Cancel");
    display.setControlText2(e.label[6], "");
    display.setControlText(e.label[7], "Fill");
    display.setControlText2(e.label[7], "");
    // CE's dots under More, as its Pattern screen's pages have them (showActionButtonPage1Labels)
    e.labelDataMore.dotIndicator.count = kPages;
    e.labelDataMore.dotIndicator.current = page;
    display.setControlData(e.label[5], &e.labelDataMore);
    display.setAddControlStyle(e.label[5], controlStyleSpecialFx2);
    display.setControlValue(e.label[5], 1); // More on the first of two lines, over the dots
    for (uint8_t c = 5; c < 8; c++)
    {
        display.setControlColors(e.label[c], c == 5 ? theme().moreButtonColors : theme().activeLabelsColors);
        display.refreshControl(e.label[c]);
    }

    if (!heldOpen) // its title is there
    {
        e.showActualParamOnBar(true); // CE's own right label
    }
    display.setControlText(e.patternPopupTitleLabel, page == pageKit && accentView ? kKitAccentTitle : kPageTitles[page]);
    display.setControlShow(e.patternPopupLabel);
    display.setControlShow(e.patternPopupTitleLabel);
    e.trackerPattern.popupMode |= 1;
    display.setControlHide(e.patternControl);
    display.refreshControl(e.patternPopupLabel);
    display.refreshControl(e.patternPopupTitleLabel);
    display.refreshControl(e.patternControl);
    display.setControlValue(e.bgLabel, 255);
    display.refreshControl(e.bgLabel);

    if (viewControl >= 0)
    {
        display.setControlShow(viewControl);
        display.refreshControl(viewControl);
    }
    showFrame();
    display.synchronizeRefresh();
}

// ---- open, Fill and Cancel -----------------------------------------------------------------------

void finish(bool keep, bool restartScreen);
void bindButtons();

// ---- Save and Delete: CE's name keyboard and confirm popup ------------------------------------

constexpr char kSaveKitTitle[] = "TR T0T: Save Kit";
constexpr char kSaveBeatTitle[] = "TR T0T: Save Beat";

void hidePage()
{
    cPatternEditor& e = editor();
    hideFillControls();
    const hControl own[4] = { viewControl, e.frameControl, e.patternPopupLabel, e.patternPopupTitleLabel };
    for (hControl h : own)
    {
        if (h >= 0)
        {
            display.setControlHide(h);
            display.refreshControl(h);
        }
    }
}

void endDialog()
{
    cPatternEditor& e = editor();
    if (e.keyboardManager.getState())
    {
        e.keyboardManager.deactivateKeyboard();
    }
    if (dialog == dialogOverwrite || dialog == dialogDelete)
    {
        mtPopups.hideInfoPopup();
    }
    dialog = dialogNone;
    nameEntered = false;
    e.showTitleBar();
}

void keyEnter() { editor().keyboardManager.confirmKey(); }
void nameCancel();
void nameConfirm();
void confirmNo();
void confirmYes();

void bindDialog()
{
    cPatternEditor& e = editor();
    e.ip->clearButtonsRange(interfaceButton0, interfaceButton7);
    if (dialog == dialogName)
    {
        e.ip->setButtonObj(interfaceButton0, buttonPress, keyEnter);
        e.ip->setButtonObj(interfaceButton6, buttonPress, nameCancel);
        e.ip->setButtonObj(interfaceButton7, buttonPress, nameConfirm);
    }
    else
    {
        e.ip->setButtonObj(interfaceButton6, buttonPress, confirmNo);
        e.ip->setButtonObj(interfaceButton7, buttonPress, confirmYes);
    }
}

void showKeyboard(const char* name)
{
    cPatternEditor& e = editor();
    dialog = dialogName;
    nameEntered = false;
    hidePage();
    e.keyboardManager.fillName(name);
    e.keyboardManager.activateKeyboard(kNameSize - 1);
    e.showKeyboardNameEdit(dialogKits ? kSaveKitTitle : kSaveBeatTitle, false);
    bindDialog();
}

// CE's confirm: the popup and two buttons, lit where CE lights them (showDeleteModLastWindow)
void showConfirm(const char* text1, const char* text2, const char* no, const char* yes, bool lit)
{
    cPatternEditor& e = editor();
    for (uint8_t i = 0; i < 8; i++)
    {
        display.setControlText(e.label[i], i == 6 ? no : i == 7 ? yes : "");
        display.setControlText2(e.label[i], "");
        display.setControlValue(e.label[i], 0);
        display.setRemoveControlStyle(e.label[i], controlStyleSpecialFx2); // More's dots
        if (lit && i >= 6)
        {
            display.setControlColors(e.label[i], theme().highlightedButtonLabelsColors);
            display.setAddControlStyle(e.label[i], controlStyleBackground);
        }
        display.refreshControl(e.label[i]);
    }
    display.setControlValue(e.bgLabel, 255);
    display.refreshControl(e.bgLabel);
    mtPopups.showInfoPopup(text1, text2);
    bindDialog();
    display.synchronizeRefresh();
}

void backToPage()
{
    endDialog();
    bindButtons();
    redrawPending = true;
}

void startSave()
{
    dialogKits = !libraryBeats;
    const uint8_t count = dialogKits ? savedKitsCount : savedBeatsCount;
    const uint8_t at = dialogKits ? libraryKit : libraryBeat;
    showKeyboard(count ? (dialogKits ? savedKits[at] : savedBeats[at]) : "");
}

void queueJob(uint8_t what, bool kits, const char* name)
{
    job = what;
    jobKits = kits;
    if (name != jobName) // the dialogs have it there already
    {
        snprintf(jobName, kNameSize, "%s", name);
    }
    if (what == jobSave)
    {
        jobDataSize = static_cast<uint16_t>(encodeFile(kits, jobData));
        jobEdits = edits;
    }
}

void nameCancel()
{
    backToPage();
}

void nameConfirm()
{
    nameEntered = true;
}

// The keyboard's Save, in update() once the card is free: it asks first if the card has the name. The card is
// asked, not the list: FatFs takes "verse" for "Verse", and the list stops at 64 names.
void checkName()
{
    nameEntered = false;
    cPatternEditor& e = editor();
    const char* name = e.keyboardManager.getName();
    if (!validName(name))
    {
        return; // nothing to save under: the keyboard stays
    }
    snprintf(jobName, kNameSize, "%s", name);
    char path[64];
    libraryPath(path, sizeof(path), dialogKits, jobName, suffixOf(dialogKits));
    if (trtotFiles().exists(path))
    {
        e.keyboardManager.deactivateKeyboard();
        dialog = dialogOverwrite;
        showConfirm("This name already exists.", "Do you want to overwrite it?", "No", "Yes", false);
        return;
    }
    queueJob(jobSave, dialogKits, jobName);
    backToPage();
}

void askDelete()
{
    dialogKits = !libraryBeats;
    const uint8_t at = dialogKits ? libraryKit : libraryBeat;
    snprintf(jobName, kNameSize, "%s", dialogKits ? savedKits[at] : savedBeats[at]);
    dialog = dialogDelete;
    snprintf(questionText, sizeof(questionText), "\"%s\"?", jobName);
    showConfirm("Do you want to delete file:", questionText, "Cancel", "Delete", true);
}

void confirmNo()
{
    if (dialog == dialogOverwrite)
    {
        mtPopups.hideInfoPopup();
        char name[kNameSize];
        snprintf(name, sizeof(name), "%s", jobName);
        showKeyboard(name); // back to the name, to change it
        return;
    }
    backToPage();
}

void confirmYes()
{
    queueJob(dialog == dialogDelete ? jobDelete : jobSave, dialogKits, jobName);
    backToPage();
}

// The card work, in update() once the card is free: Save or Delete, then the lists read again.
void runJob()
{
    const bool kits = jobKits;
    bool done = false;
    if (job == jobSave)
    {
        done = saveFile(kits, jobName);
    }
    else
    {
        char path[64];
        libraryPath(path, sizeof(path), kits, jobName, suffixOf(kits));
        trtotFiles().remove(path);
        done = true;
    }
    const uint8_t what = job;
    job = jobNone;
    if (what == jobSave && done && edits == jobEdits)
    {
        // the project's kit or beat is now the saved one, by its name (until it's edited)
        if (kits)
        {
            snprintf(s().kitName, kNameSize, "%s", jobName);
        }
        else
        {
            s().beat = kSavedBeat;
            snprintf(s().beatName, kNameSize, "%s", jobName);
        }
        projectSettingEdited();
    }
    readLibrary();
    if (!done)
    {
        mtPopups.show(0, "Save failed");
        return;
    }
    const int at = savedIndex(kits);
    uint8_t& pickAt = kits ? libraryKit : libraryBeat;
    const uint8_t count = kits ? savedKitsCount : savedBeatsCount;
    pickAt = static_cast<uint8_t>(at >= 0 ? at : (pickAt < count ? pickAt : (count ? count - 1 : 0)));
}

// ---- hearing a row's sound: the Kit page ------------------------------------------------------

constexpr uint32_t kHearDelay = 80; // ms the jog rests before a sound plays
constexpr uint32_t kHearFor = 800;  // ms to its note-off

// The sound the Kit page is on, 0 for none or All
uint32_t soundNow()
{
    const Row& kit = s().row[kitRow()];
    const uint32_t instrument = accentView ? kit.accentInstrument : kit.instrument;
    const uint32_t sound = accentView ? kit.accentSound : kit.sound;
    return page != pageKit || kitAt == 0 || instrument == 0
             ? 0
             : kitAt | instrument << 4 | sound << 11 | (accentView ? 1u << 18 : 0u);
}

void playSound(uint32_t now)
{
    const uint8_t r = kitRow();
    const uint8_t instrument = static_cast<uint8_t>((now >> 4 & 0x7F) - 1);
    int16_t slice = -1;
    const int16_t note = noteFor(instruments[instrument], static_cast<uint8_t>(now >> 11 & 0x7F), middleC(), slice);
    const uint8_t track = placement.track[r] >= 0 ? static_cast<uint8_t>(placement.track[r]) : firstTrack;
    sequencer.previewNote(track, instrument, static_cast<uint8_t>(note), slice >= 0 ? kFxSlice : kFxNone,
                          static_cast<uint8_t>(slice >= 0 ? slice : 0));
    hearSince = nowMs();
}

// Plays the sound when the cursor comes to a row or its sound changes, and when Shift + Note asks; only while
// stopped. Coming to the page plays nothing. A pad on Instrument or Sound plays it while it's held (pad()).
void hearKit()
{
    const uint32_t now = soundNow();
    if (now != heardSound)
    {
        hear = now != 0 && hearPage == pageKit ? hearSoon : hear;
        hearSince = nowMs();
        heardSound = now;
    }
    hearPage = page;
    if (now == 0 || sequencer.isPlay())
    {
        if (hear != hearNone)
        {
            sequencer.previewNoteOff(); // play() has ended it already: nothing then
            hear = hearNone;
        }
        return;
    }
    if (hear == hearSoon && nowMs() - hearSince >= kHearDelay)
    {
        playSound(now);
        hear = hearing;
    }
    else if (hear == hearing && nowMs() - hearSince >= kHearFor)
    {
        sequencer.previewNoteOff();
        hear = hearNone;
    }
}

// ---- the held lists ----------------------------------------------------------------------------

void dropHeld()
{
    heldBy = kNotHeld;
    if (!heldOpen)
    {
        return;
    }
    heldOpen = false;
    mtPopups.hideHeldList();
    if (mtConfig.general.patternInfo == 0)
    {
        songTimer.show(); // as cancelPopups()
    }
    redrawPending = true;
}

int16_t heldRow()
{
    const Row& kit = s().row[kitRow()];
    switch (kItems[page][column])
    {
        case itFx1: return fxRow(stepFx(0)[0]);
        case itFx2: return fxRow(stepFx(1)[0]);
        case itSound: return accentView ? kit.accentSound : kit.sound;
        case itKitRow: return kitAt;
        default: return instrumentRow(accentView ? kit.accentInstrument : kit.instrument);
    }
}

void openHeld()
{
    const Item item = kItems[page][column];
    const char* title = "  Instruments";
    heldList->length = 1 + kTotalInstrumentsCount;
    heldList->linesCount = 14; // as CE's Instrument popup; its Fx one has 15
    heldList->data = const_cast<char**>(instrumentRows);
    if (item == itFx1 || item == itFx2)
    {
        if (allRows || fxFixed(item == itFx1 ? 0 : 1))
        {
            heldBy = kNotHeld;
            return;
        }
        title = "  Fx";
        heldList->length = kFxRows;
        heldList->linesCount = 15;
        heldList->data = (char**)interfaceGlobals.ptrFxNames; // as showFxesPopup
    }
    else if (item == itSound)
    {
        const Row& kit = s().row[kitRow()];
        const Instrument* in = instrumentOf(accentView ? kit.accentInstrument : kit.instrument);
        if (kitAt == 0 || in == nullptr)
        {
            heldBy = kNotHeld;
            return;
        }
        buildSoundRows(in);
        title = "  Sound";
        heldList->length = soundCount(in);
        heldList->data = const_cast<char**>(soundRows);
    }
    else if (item == itKitRow)
    {
        kitRows[0] = "All";
        for (uint8_t r = 0; r < kRows; r++)
        {
            const uint8_t name = s().row[r].name;
            snprintf(kitTexts[r], sizeof(kitTexts[r]), "%d %s %s", r + 1, shortName(name), longName(name));
            kitRows[1 + r] = kitTexts[r];
        }
        title = "  Row";
        heldList->length = 1 + kRows;
        heldList->data = const_cast<char**>(kitRows);
    }
    heldOpen = true;
    heldList->start = heldRow();
    heldList->lineWidthMax = 800 / 4 - 30;
    heldList->lineTextLenMax = 21;
    songTimer.hide();
    editor().hideActualParamOnBar();
    mtPopups.showHeldList(title, heldList);
    redrawPending = true; // without what's under it
}

void pressHeld(uint8_t by, uint8_t c, bool wasOn)
{
    pickColumn(c);
    heldBy = by;
    heldWasOn = wasOn;
    heldSince = nowMs();
    redrawPending = true;
}

void releaseHeld(uint8_t by)
{
    if (heldBy != by)
    {
        return;
    }
    const bool tapped = !heldOpen && heldWasOn;
    dropHeld();
    if (tapped && changeByButton(kItems[page][column], column)) // a tap: one value on
    {
        rewritePending = true;
    }
    redrawPending = true;
}

bool holdsList(Item item)
{
    return item == itFx1 || item == itFx2 || item == itInstr || item == itSound || item == itKitRow;
}

void buttonPressed(uint8_t button)
{
    if (!opened || dialog != dialogNone || heldOpen) // the held list covers two of the buttons: none act
    {
        return;
    }
    heldBy = kNotHeld;
    static_assert(kItems[pageBeat][kBeatLengthColumn] == itBeatLength, "Length is the Beat page's fourth column");
    if (((page == pageSteps && button <= kLengthColumn) || (page == pageBeat && button == kBeatLengthColumn)) &&
        editor().buttons->isButtonPressed(interfaceButtonShift))
    {
        if (allRows && page == pageSteps && button == kRowColumn)
        {
            return; // no row to solo
        }
        if (wholeBeat(kItems[page][button]))
        {
            const uint8_t from = longest(s());
            if (!duplicateBeat(s(), ownLengths))
            {
                return; // its label is gray
            }
            s().beat = 0; // Custom
            if (page == pageBeat) // both pages go to where the copy starts
            {
                previewPage = static_cast<uint8_t>(from / 16);
            }
            else
            {
                stepAt = from;
            }
            keepCursorShown();
        }
        else if (button == kRowColumn)
        {
            soloRows = static_cast<uint8_t>(soloRows ^ 1u << rowAt);
        }
        else
        {
            s().row[rowAt].muted = s().row[rowAt].muted ? 0 : 1;
        }
        rewritePending = true;
        redrawPending = true;
        return;
    }
    if (button < kColumns)
    {
        const Item item = kItems[page][button];
        if (item == itNone)
        {
            return;
        }
        if (isButton(item)) // at once; the frame stays on the setting it's on
        {
            Column col;
            describe(item, button, col);
            if (!col.enabled)
            {
                return;
            }
            switch (item)
            {
                case itSave: startSave(); return;
                case itLibDelete: askDelete(); return;
                case itLoad:
                    if (libraryBeats)
                    {
                        pendingBeat = libraryBeat;
                    }
                    else
                    {
                        pendingKit = libraryKit;
                    }
                    loadAsked = true;
                    return;
                default: return;
            }
        }
        if (holdsList(item))
        {
            pressHeld(button, button, column == button);
        }
        else
        {
            const bool again = column == button;
            pickColumn(button);
            if (again && changeByButton(item, button))
            {
                rewritePending = true;
            }
        }
        redrawPending = true;
        return;
    }
    if (button == 5)
    {
        const bool back = editor().buttons->isButtonPressed(interfaceButtonShift);
        page = static_cast<uint8_t>(back ? (page + kPages - 1) % kPages : (page + 1) % kPages);
        s().page = page;
        placeFrame();
        redrawPending = true;
        return;
    }
    finish(button == 7, true);
}

void buttonState(uint8_t button, uint8_t state)
{
    const uint8_t i = static_cast<uint8_t>(button - interfaceButton0);
    if (state == buttonPress)
    {
        buttonPressed(i);
    }
    else if (state == buttonRelease)
    {
        releaseHeld(i);
    }
}

void bindButtons()
{
    cPatternEditor& e = editor();
    e.ip->clearButtonsRange(interfaceButton0, interfaceButton7);
    for (uint8_t i = 0; i < 8; i++)
    {
        e.ip->setButtonObj(static_cast<uint8_t>(interfaceButton0 + i), buttonState);
    }
}

void restoreControls()
{
    cPatternEditor& e = editor();
    for (uint8_t i = 0; i < 5; i++)
    {
        display.setControlSize(listControl(i), kColumnWidth - 3, kListH);
        display.setControlPosition(listControl(i), columnX(0), kListY);
    }
    for (uint16_t i = 0; i < savedPlacesCount && i < 12; i++)
    {
        e.frameData.places[i] = savedPlaces[i];
    }
    e.frameData.placesCount = savedPlacesCount;
    e.labelDataMore.dotIndicator.count = savedDots;
    if (viewControl >= 0)
    {
        display.setControlHide(viewControl);
        display.refreshControl(viewControl);
    }
}

void finish(bool keep, bool restartScreen)
{
    if (!opened)
    {
        return;
    }
    const bool here = onItsPattern(); // if not, its pattern is gone from the screen: only Cancel's part
    keep = keep && here;
    dropHeld();
    if (dialog != dialogNone)
    {
        endDialog();
    }
    sequencer.previewNoteOff();
    hear = hearNone;
    heldPad = 255;
    soloRows = 0;
    restoreCopy();
    opened = false; // after the copy is back, so a save (patternToSave) never has the preview
    if (keep)
    {
        newFileManager.storePatternUndoRevision();
        writeBeat(true);
    }
    if (here && (keep || wroteAny))
    {
        newFileManager.setActualPatternStructChanged();
    }
    s().page = page;
    projectSettingEdited(); // the choices are the project's, Fill or Cancel

    cPatternEditor& e = editor();
    restoreControls();
    e.fillState = 0;
    e.selectedPlace = -1;
    e.hideFillPopup();
    e.lightUpPadBoard();          // the pads back to CE's (lightPads)
    e.showActualParamOnBar(true); // the title bar's right label back to CE's (showPage)
    display.setControlShow(e.patternControl);
    if (restartScreen)
    {
        e.start(0);
    }
}

} // namespace

// ---- the API -------------------------------------------------------------------------------------

using FxType = Sequencer::strFxConsts;
static_assert(kFxNone == FxType::FX_TYPE_NONE && kFxSlice == FxType::FX_TYPE_SAMPLE_SLICE,
              "trtot.h's FX numbers are CE's");
static_assert(kNoteOff == Sequencer::STEP_NOTE_OFF_DEFAULT, "trtot.h's note-off is CE's");

bool isOpen()
{
    return opened;
}

void createControl()
{
    memset(listsBytes, 0, sizeof(listsBytes));
    memset(heldListBytes, 0, sizeof(heldListBytes));
    memset(valueTexts, 0, sizeof(valueTexts));
    // Every time: leaving the Pattern screen deletes all its controls, this one with them
    // (Interface::deactivateModule -> cDisplay::destroyModulesControls), and the slot goes to another control.
    strControlProperties prop;
    prop.x = 0;
    prop.y = 0;
    prop.w = 800;
    prop.h = 480;
    prop.style = 0;
    viewControl = display.createControl<cTrTotView>(&prop);
}

void open()
{
    cPatternEditor& e = editor();
    // a step popup's end gives the screen back to CE (cancelPopups), so not while one is up
    if (opened || e.fillState != 0 || !on(Mod::trtot) || mtPopups.getStepPopupState() != stepPopupNone)
    {
        return;
    }
    // Left while it plays, performance mode keeps other patterns' tracks in this one until it ends: a fill
    // would mark the mix as changed, and CE would save it as the pattern (as Arp Fill).
    if (sequencer.isPerformancePatternChanged())
    {
        return;
    }
    DISABLE_GLOBAL_INTERRUPTS(); // the two together: the interrupt changes both on a pattern switch
    openedOn = sequencer.getPatternToUI();
    openedNumber = mtProject.values.actualPattern;
    ENABLE_GLOBAL_INTERRUPTS();
    memcpy(&copy, openedOn, sizeof(Pattern));
    if (!findRegion())
    {
        return;
    }
    opened = true;
    wroteAny = false;
    writtenTracks = 0;
    leftOutHits = 0;
    clamp(s());
    page = s().page < kPages ? s().page : static_cast<uint8_t>(pageBeat);
    pickColumn(0);
    heldBy = kNotHeld;
    heldOpen = false;
    rowAt = 0;
    allRows = false;
    stepAt = 0;
    previewPage = 0;
    firstRow = 0;
    takeOwnLengths(s(), ownLengths);
    kitAt = 1;
    accentView = false;
    soloRows = 0;
    shiftShown = false;
    playShown = false;
    hear = hearNone;
    heldPad = 255;
    heardSound = 0;
    hearPage = pageBeat;
    libraryBeats = false;
    libraryKit = 0;
    libraryBeat = 0;
    loadAsked = false;
    pendingKit = -1;
    pendingBeat = -1;
    if (!listed)
    {
        savedKitsCount = 0;
        savedBeatsCount = 0;
    }
    readInstruments();
    buildPickRows();
    buildTextRows();

    savedPlacesCount = e.frameData.placesCount;
    savedDots = static_cast<uint8_t>(e.labelDataMore.dotIndicator.count);
    for (uint16_t i = 0; i < 12; i++)
    {
        savedPlaces[i] = e.frameData.places[i];
    }

    e.focusOnPattern(); // before fillState 3, which leaves the focus to TR T0T
    e.fillState = 3;
    e.undoRedoButtonReleaseBlocker = 1;
    e.trackerPattern.popupMode |= 1;
    bindButtons();

    writeBeat();
    showPage();
}

void redraw()
{
    if (opened && dialog == dialogNone)
    {
        showPage();
    }
}

void jog(int16_t value)
{
    if (!opened || column >= kColumns || dialog != dialogNone || shiftedLabel(column))
    {
        return; // with Shift the label reads Solo, Mute or Duplicate: nothing unseen changes
    }
    heldWasOn = false; // turned while a button is held: its release changes nothing more
    const Item item = kItems[page][column];
    if (item == itSound && editor().buttons->isButtonPressed(interfaceButtonShift))
    {
        const Row& kit = s().row[kitRow()];
        if (noteSound(instrumentOf(accentView ? kit.accentInstrument : kit.instrument)))
        {
            value = static_cast<int16_t>(value * 12); // octaves, as CE's note column (changeSelectionNote)
        }
    }
    if (change(item, value))
    {
        rewritePending = true;
    }
    redrawPending = true;
}

void arrow(int8_t x, int8_t y, bool shift)
{
    if (!opened)
    {
        return;
    }
    if (dialog == dialogName) // the keyboard's cursor
    {
        editor().keyboardManager.makeMove(x < 0 ? 'a' : x > 0 ? 'd' : y < 0 ? 's' : 'w');
        return;
    }
    if (dialog != dialogNone)
    {
        return;
    }
    if (heldOpen) // the held list: a row, or 12 with Left and Right, as CE's Instrument and Fx popups
    {                // (changeStepPopupValue)
        jog(static_cast<int16_t>(x != 0 ? x * 12 : -y));
        return;
    }
    if (page == pageSteps) // the cursor (the plan's D7): the columns are picked with their buttons
    {
        heldBy = kNotHeld;
        if (x != 0)
        {
            const int last = stepPages() * 16 - 1;
            stepAt = static_cast<uint8_t>(clampTo(stepAt + x * (shift || allRows ? 16 : 1), 0, last));
        }
        else
        {
            pickRow(clampTo(rowPick() - y, 0, kRows)); // Up from row 1: All
        }
        keepCursorShown();
        redrawPending = true;
        return;
    }
    if (page == pageKit && y != 0) // Up and Down: the row
    {
        kitAt = static_cast<uint8_t>(clampTo(kitAt - y, 0, kRows));
        redrawPending = true;
        return;
    }
    if (page == pageBeat && x != 0 && shift) // the preview's steps, as the Steps page's
    {
        change(itPreview, x);
        redrawPending = true;
        return;
    }
    if (x != 0)
    {
        heldBy = kNotHeld;
        int to = column + x;
        while (to >= 0 && to < kColumns && !isSetting(kItems[page][to])) // past the buttons
        {
            to += x;
        }
        if (to >= 0 && to < kColumns)
        {
            pickColumn(static_cast<uint8_t>(to));
        }
        redrawPending = true;
        return;
    }
    // a list goes down the rows with Down (CE's Fill); the Beat page's Length and Show go up with Up
    const Item item = column < kColumns ? kItems[page][column] : itNone;
    jog(item == itBeatLength || item == itPreview ? y : static_cast<int16_t>(-y));
}

void deleteKey()
{
    if (!opened)
    {
        return;
    }
    if (dialog == dialogName) // backspace, as on CE's name keyboard
    {
        editor().keyboardManager.makeBackspace();
        return;
    }
    if (dialog != dialogNone || heldOpen)
    {
        return;
    }
    if (page == pageLibrary)
    {
        buttonPressed(kColumns - 1);
    }
    else if (page == pageSteps && !allRows)
    {
        clearStep(s(), rowAt, rowStep());
        s().beat = 0;
        rewritePending = true;
        redrawPending = true;
    }
}

void noteKey(bool shift)
{
    if (!opened || dialog != dialogNone || heldOpen)
    {
        return;
    }
    if (page == pageSteps && allRows)
    {
        return; // no step to set
    }
    if (page == pageSteps)
    {
        if (shift)
        {
            muteKey(s(), rowAt, rowStep());
        }
        else
        {
            trtot::noteKey(s(), rowAt, rowStep());
        }
        s().beat = 0;
        rewritePending = true;
        redrawPending = true;
    }
    else if (page == pageKit && shift)
    {
        hear = hearSoon;
        hearSince = nowMs() - kHearDelay; // now
    }
    else if (page == pageKit)
    {
        accentView = !accentView;
        redrawPending = true;
    }
}

void pad(uint8_t padIndex, uint8_t state)
{
    if (state == buttonRelease)
    {
        if (padIndex == heldPad)
        {
            heldPad = 255;
            if (hear == hearHeld) // its note-off, as CE's pads
            {
                sequencer.previewNoteOff();
                hear = hearNone;
            }
            redrawPending = opened; // CE has unlit it: the pads again (lightPads)
        }
        return;
    }
    if (state != buttonPress || !opened)
    {
        return;
    }
    heldPad = padIndex;
    redrawPending = true;
    if (dialog != dialogNone || shiftedLabel(column)) // as jog()
    {
        return;
    }
    heldWasOn = false; // as jog()
    if (changeByPad(column, padIndex))
    {
        rewritePending = true;
    }
    const Item item = column < kColumns ? kItems[page][column] : itNone;
    const uint32_t now = soundNow();
    if ((item == itSound || item == itInstr) && now != 0 && !sequencer.isPlay())
    {
        heardSound = now; // hearKit() doesn't play it again
        playSound(now);
        hear = hearHeld;
    }
}

void instrumentKey(uint8_t state)
{
    if (!opened)
    {
        return;
    }
    if (state == buttonRelease)
    {
        releaseHeld(kInstrumentKey);
        return;
    }
    static_assert(kItems[pageKit][kInstrColumn] == itInstr, "Instrument is the Kit page's third column");
    if (state != buttonPress || dialog != dialogNone || heldOpen || page != pageKit)
    {
        return;
    }
    pressHeld(kInstrumentKey, kInstrColumn, false); // a tap only goes to the column
}

void fxKey(uint8_t which, uint8_t state)
{
    if (!opened)
    {
        return;
    }
    const uint8_t by = which ? kFx2Key : kFx1Key;
    if (state == buttonRelease)
    {
        releaseHeld(by);
        return;
    }
    static_assert(kItems[pageSteps][kFx1Column] == itFx1 && kItems[pageSteps][kFx2Column] == itFx2,
                  "FX 1 and FX 2 are the Steps page's last columns");
    if (state != buttonPress || dialog != dialogNone || heldOpen || page != pageSteps || allRows)
    {
        return;
    }
    pressHeld(by, which ? kFx2Column : kFx1Column, false); // a tap only goes to the column
}

void close()
{
    finish(false, false);
}

void beforePatternLoad()
{
    if (opened)
    {
        finish(false, true);
    }
}

void cardChanged()
{
    listed = false;
}

void* patternToSave(void* pattern)
{
    return opened && pattern == openedOn ? &copy : pattern;
}

void update(bool cardLent)
{
    // Its pattern gone (onItsPattern), or CE's screen no longer TR T0T's: close as Cancel. Open behind another
    // screen it would draw over CE's and stop open() until power-off (Arp Fill's diag13 device run).
    if (opened && (!onItsPattern() || editor().fillState != 3))
    {
        finish(false, true);
    }
    if (lentNow != cardLent)
    {
        lentNow = cardLent;
        listed = false; // the computer may have changed the files: read again once the card is back
        redrawPending = redrawPending || (opened && page == pageLibrary);
    }
    if (nameEntered && job == jobNone && cardFree(cardLent))
    {
        checkName();
    }
    if (job != jobNone && cardFree(cardLent))
    {
        runJob();
        redrawPending = opened;
    }
    if (!opened)
    {
        return;
    }
    if (dialog != dialogNone)
    {
        return; // the keyboard or a confirm is on screen; the page is drawn when it closes
    }
    if (heldBy != kNotHeld && !heldOpen && nowMs() - heldSince > cPatternEditor::kStepPopupShowDelay)
    {
        openHeld();
    }
    if (cardFree(cardLent) && job == jobNone) // a saved file is read into the job's room
    {
        if (!listed)
        {
            dropHeld(); // its rows can change
            readLibrary();
            redrawPending = true;
        }
        else if (pendingKit >= 0 || pendingBeat >= 0)
        {
            const bool kits = pendingKit >= 0;
            const int16_t index = kits ? pendingKit : pendingBeat;
            pendingKit = kits ? -1 : pendingKit;
            pendingBeat = kits ? pendingBeat : -1;
            const bool asked = loadAsked;
            loadAsked = false;
            if (index < (kits ? savedKitsCount : savedBeatsCount))
            {
                if (readSaved(kits, static_cast<uint8_t>(index)))
                {
                    if (!kits)
                    {
                        takeOwnLengths(s(), ownLengths);
                        previewPage = 0;
                    }
                    stepAt = 0;
                    keepCursorShown();
                    rewritePending = true;
                    if (asked)
                    {
                        mtPopups.show(0, "Loaded");
                    }
                }
                else
                {
                    mtPopups.show(0, "Load failed");
                    dropHeld(); // a row goes
                    dropSaved(kits, static_cast<uint8_t>(index));
                }
            }
            redrawPending = true;
        }
    }
    hearKit();
    const bool shift = (page == pageSteps || page == pageBeat) && !heldOpen && editor().buttons->isButtonPressed(interfaceButtonShift);
    const bool playing = sequencer.isPlay();
    redrawPending = redrawPending || shift != shiftShown || (page == pageKit && playing != playShown);
    shiftShown = shift;
    playShown = playing;
    if (rewritePending)
    {
        rewritePending = false;
        edits++;
        writeBeat();
    }
    if (redrawPending)
    {
        redrawPending = false;
        showPage();
        if (heldOpen)
        {
            mtPopups.setHeldListValue(heldRow());
        }
    }
}

} // namespace trtot
} // namespace mods

#endif // MT_HAS_TRTOT && !MT_HOST_TEST
