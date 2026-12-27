// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// The parts of CE's Fill popup that Arp Fill and TR T0T share (modsFillPopup.h). Main loop only.

#include "modsFillPopup.h"

#if (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !defined(MT_HOST_TEST)

#include "modsCardGuard.h"
#if MT_HAS_TRACKLEN
#include "tracklen.h"
#endif

#include "core/interfaceDefs.h"
#include "core/interfacePopups.h"
#include "core/songTimer.h"
#include "fileManager.h"
#include "mtStructs.h"
#include "Tracker.h"

#include "modsSdram.h"
#include <cstdio>
#include <cstring>

namespace mods
{

namespace fillpopup
{

namespace
{

MT_SDRAM(Pattern) patternCopy;
const Popup* holder = nullptr; // the mod whose popup is open: patternCopy is its pattern
Pattern* openedOn = nullptr;   // the RAM pattern it opened on
uint8_t openedNumber = 0;      // and its number

// Fill's five lists, in the order the page's columns take them. strList has default values, so an
// array of it would get a static constructor, which writes SDRAM before main has set SDRAM up and
// hangs the unit at boot: raw bytes instead, zeroed in clearLists() (test_static_init.py).
MT_SDRAM_ALIGNED(strList, uint8_t) listsBytes[sizeof(strList) * 5];
strList* const lists = reinterpret_cast<strList*>(listsBytes);

MT_SDRAM_ALIGNED(strList, uint8_t) heldListBytes[sizeof(strList)];

// The frame's places for the page shown: one a column (0-4), as x, y, w, h
MT_SDRAM(uint16_t) framePlaces[kColumns][4];
constexpr uint16_t kSavedPlaces = 12;
MT_SDRAM(const uint16_t*) savedPlaces[kSavedPlaces]; // CE's
uint16_t savedPlacesCount = 0;
uint8_t savedDots = 0; // CE's pages of buttons, under its More

bool dialogFirst = true; // the kind of file the keyboard or the question is about
MT_SDRAM(char) questionText[kNameRoom + 3]; // the delete question's name, in quotes: the popup keeps the pointer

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

// A value's text in its column's own buffer, cut to the label's width: CE's label cuts its first line
// only (controlStyleLimitTextWidth), and a saved name or an instrument's is wider than a column.
const char* fitValue(char (&out)[24], const char* value)
{
    constexpr uint32_t kSecondLine = controlStyleFont2; // as startPage() sets it
    return fitText(out, sizeof(out), value, static_cast<uint8_t>(((kSecondLine >> 8) & 15) - 1), kColumnWidth - 6);
}

} // namespace

// ---- the pattern copy --------------------------------------------------------------------------

bool begin(const Popup& popup)
{
    // a step popup's end gives the screen back to CE (cancelPopups), so not while one is up
    if (*popup.opened || editor().fillState != 0 || !on(popup.mod) || mtPopups.getStepPopupState() != stepPopupNone)
    {
        return false;
    }
    // Left while it plays, performance mode keeps other patterns' tracks in this one until it ends (the
    // title says Pattern PERF). A fill would mark the mix as changed, and CE would save it as the pattern.
    if (sequencer.isPerformancePatternChanged())
    {
        return false;
    }
    // The other mod still open here means something took CE's fillState from it since its last update(). Its
    // Cancel needs the copy, so it goes first.
    if (holder != nullptr)
    {
        holder->close();
    }
    DISABLE_GLOBAL_INTERRUPTS(); // the two together: the interrupt changes both on a pattern switch
    openedOn = sequencer.getPatternToUI();
    openedNumber = mtProject.values.actualPattern;
    ENABLE_GLOBAL_INTERRUPTS();
    memcpy(&patternCopy, openedOn, sizeof(Pattern));
    return true;
}

void hold(const Popup& popup)
{
    *popup.opened = true;
    holder = &popup;
}

void release(const Popup& popup)
{
    *popup.opened = false;
    holder = nullptr;
}

Pattern* openedPattern()
{
    return openedOn;
}

const Pattern& copy()
{
    return patternCopy;
}

bool onItsPattern()
{
    return sequencer.getPatternToUI() == openedOn && mtProject.values.actualPattern == openedNumber;
}

bool lost(const Popup& popup)
{
    return *popup.opened && (!onItsPattern() || editor().fillState != popup.fillState);
}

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

// ---- the frame ---------------------------------------------------------------------------------

void clearLists()
{
    memset(listsBytes, 0, sizeof(listsBytes));
    memset(heldListBytes, 0, sizeof(heldListBytes));
}

void enter(const Popup& popup)
{
    cPatternEditor& e = editor();
    savedDots = static_cast<uint8_t>(e.labelDataMore.dotIndicator.count);
    savedPlacesCount = e.frameData.placesCount;
    for (uint16_t i = 0; i < kSavedPlaces; i++)
    {
        savedPlaces[i] = e.frameData.places[i];
    }

    e.focusOnPattern(); // before fillState, which leaves the focus to the mod
    e.fillState = popup.fillState;
    e.undoRedoButtonReleaseBlocker = 1;
    e.trackerPattern.popupMode |= 1;
}

void leave(const Popup& popup, bool restartScreen)
{
    cPatternEditor& e = editor();
    for (uint8_t i = 0; i < 5; i++)
    {
        display.setControlSize(listControl(i), kColumnWidth - 3, kListH);
        display.setControlPosition(listControl(i), columnX(0), kListY);
    }
    for (uint16_t i = 0; i < savedPlacesCount && i < kSavedPlaces; i++)
    {
        e.frameData.places[i] = savedPlaces[i];
    }
    e.frameData.placesCount = savedPlacesCount;
    e.labelDataMore.dotIndicator.count = savedDots;
    if (*popup.control >= 0)
    {
        display.setControlHide(*popup.control);
        display.refreshControl(*popup.control);
    }
    e.fillState = 0;
    e.selectedPlace = -1;
    e.hideFillPopup();
    e.lightUpPadBoard();          // the pads back to CE's (the mod's lightPads)
    e.showActualParamOnBar(true); // the title bar's right label back to CE's
    display.setControlShow(e.patternControl);
    if (restartScreen)
    {
        e.start(0);
    }
}

void startPage()
{
    cPatternEditor& e = editor();
    hideFillControls();
    for (uint8_t i = 0; i < 8; i++) // as CE's Fill sets them; the name keyboard changes them
    {
        display.setControlStyle(e.label[i],
                                controlStyleCenterX | controlStyleCenterY | controlStyleFont3 | controlStyleShow);
        display.setControlStyle2(e.label[i], controlStyleCenterX | controlStyleCenterY | controlStyleFont2);
    }
}

void showColumns(const Popup& popup, const PageLayout& layout)
{
    cPatternEditor& e = editor();
    uint8_t nextList = 0;
    uint8_t nextBar = 0;
    for (uint8_t c = 0; c < kColumns; c++)
    {
        Column col;
        popup.describe(c, col);
        const int16_t x = columnX(c);
        int16_t fy = kListY;
        int16_t fh = kListH;
        int16_t fw = static_cast<int16_t>(kColumnWidth * col.width - 3);
        if (layout.lists && col.rows != nullptr && nextList < 5)
        {
            strList& l = lists[nextList];
            l.linesCount = layout.lines;
            l.length = col.count;
            l.start = col.at;
            l.data = const_cast<char**>(col.rows);
            l.lineWidthMax = static_cast<uint16_t>(kColumnWidth * col.width - 30);
            l.lineTextLenMax = static_cast<uint16_t>(col.width > 1 ? kNameRoom - 1 : 15);
            const hControl h1 = listControl(nextList++);
            display.setControlPosition(h1, x, layout.listY);
            display.setControlSize(h1, fw, layout.listH);
            display.setControlData(h1, &l);
            display.setControlValue(h1, col.count ? col.at : -1);
            display.setControlShow(h1);
            display.refreshControl(h1);
            fy = layout.listY;
            fh = layout.listH;
        }
        else if (layout.lists && col.bar >= 0 && nextBar < 3)
        {
            const hControl h1 = barControl(nextBar++);
            display.setControlPosition(h1, x, -1);
            display.setControlValue(h1, col.bar);
            display.setControlShow(h1);
            display.refreshControl(h1);
        }
        else if (layout.frameOnLabel)
        {
            fy = kLabelY;
            fh = kLabelH;
        }
        framePlaces[c][0] = static_cast<uint16_t>(x);
        framePlaces[c][1] = static_cast<uint16_t>(fy);
        framePlaces[c][2] = static_cast<uint16_t>(fw);
        framePlaces[c][3] = static_cast<uint16_t>(fh);

        display.setControlText(e.label[c], col.title);
        // cLabel draws its second line only with a value of 1 or more (label.cpp), as CE's Fill sets it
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
            display.setControlText2(e.label[c], second ? fitValue((*popup.valueTexts)[c], col.value) : "");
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
}

void showButtons(const Popup& popup)
{
    cPatternEditor& e = editor();
    display.setControlText(e.label[5], "More");
    display.setControlText2(e.label[5], "");
    display.setControlText(e.label[6], "Cancel");
    display.setControlText2(e.label[6], "");
    display.setControlText(e.label[7], "Fill");
    display.setControlText2(e.label[7], "");
    // CE's dots under More, as its Pattern screen's pages have them (showActionButtonPage1Labels)
    e.labelDataMore.dotIndicator.count = popup.pages;
    e.labelDataMore.dotIndicator.current = *popup.page;
    display.setControlData(e.label[5], &e.labelDataMore);
    display.setAddControlStyle(e.label[5], controlStyleSpecialFx2);
    display.setControlValue(e.label[5], 1); // More on the first of two lines, over the dots
    for (uint8_t c = 5; c < 8; c++)
    {
        display.setControlColors(e.label[c], c == 5 ? display.getTheme().moreButtonColors
                                                    : display.getTheme().activeLabelsColors);
        display.refreshControl(e.label[c]);
    }
}

void showTitle(const Popup& popup, const char* title)
{
    cPatternEditor& e = editor();
    if (!*popup.heldOpen) // its title is there
    {
        e.showActualParamOnBar(true); // CE's own right label
    }
    display.setControlText(e.patternPopupTitleLabel, title);
    display.setControlShow(e.patternPopupLabel);
    display.setControlShow(e.patternPopupTitleLabel);
    e.trackerPattern.popupMode |= 1;
    display.setControlHide(e.patternControl);
}

void endPage(const Popup& popup)
{
    cPatternEditor& e = editor();
    display.refreshControl(e.patternPopupLabel);
    display.refreshControl(e.patternPopupTitleLabel);
    display.refreshControl(e.patternControl);
    display.setControlValue(e.bgLabel, 255);
    display.refreshControl(e.bgLabel);

    if (*popup.control >= 0)
    {
        display.setControlShow(*popup.control);
        display.refreshControl(*popup.control);
    }
    display.setControlValue(e.frameControl, *popup.column);
    display.setControlShow(e.frameControl);
    display.refreshControl(e.frameControl);
    display.synchronizeRefresh();
}

void hidePage(const Popup& popup)
{
    cPatternEditor& e = editor();
    hideFillControls();
    const hControl own[4] = { *popup.control, e.frameControl, e.patternPopupLabel, e.patternPopupTitleLabel };
    for (hControl h : own)
    {
        if (h >= 0)
        {
            display.setControlHide(h);
            display.refreshControl(h);
        }
    }
}

// ---- the held lists ----------------------------------------------------------------------------

strList* const heldList = reinterpret_cast<strList*>(heldListBytes);

uint32_t nowMs()
{
    return Tracker::getInstance()->getPlatform()->getTimer()->millis();
}

void startHeld(const Popup& popup, uint8_t by, bool wasOn)
{
    *popup.heldBy = by;
    *popup.heldWasOn = wasOn;
    *popup.heldSince = nowMs();
    *popup.redrawPending = true;
}

bool heldLongEnough(const Popup& popup)
{
    return *popup.heldBy != kNotHeld && !*popup.heldOpen &&
           nowMs() - *popup.heldSince > cPatternEditor::kStepPopupShowDelay;
}

void showHeld(const Popup& popup, const char* title, int16_t row)
{
    *popup.heldOpen = true;
    heldList->start = row;
    heldList->lineWidthMax = 800 / 4 - 30;
    heldList->lineTextLenMax = 21;
    songTimer.hide();
    editor().hideActualParamOnBar();
    mtPopups.showHeldList(title, heldList);
    *popup.redrawPending = true; // without what's under it
}

void dropHeld(const Popup& popup)
{
    *popup.heldBy = kNotHeld;
    if (!*popup.heldOpen)
    {
        return;
    }
    *popup.heldOpen = false;
    mtPopups.hideHeldList();
    if (mtConfig.general.patternInfo == 0)
    {
        songTimer.show(); // as cancelPopups()
    }
    *popup.redrawPending = true;
}

// ---- Save and Delete: CE's name keyboard and confirm popup --------------------------------------

namespace
{

uint8_t kindOf(bool first)
{
    return first ? 0 : 1;
}

// The buttons have no argument: they are the holder's, as a dialog is up only while its popup is open
void keyEnter() { editor().keyboardManager.confirmKey(); }
void nameCancel();
void nameConfirm();
void confirmNo();
void confirmYes();

void bindDialog(const Popup& popup)
{
    cPatternEditor& e = editor();
    e.ip->clearButtonsRange(interfaceButton0, interfaceButton7);
    if (*popup.dialog == dialogName)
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

void showKeyboard(const Popup& popup, const char* name)
{
    cPatternEditor& e = editor();
    if (popup.beforeDialog != nullptr)
    {
        popup.beforeDialog();
    }
    *popup.dialog = dialogName;
    *popup.nameEntered = false;
    hidePage(popup);
    e.keyboardManager.fillName(name);
    e.keyboardManager.activateKeyboard(kNameRoom - 1);
    e.showKeyboardNameEdit(popup.library->saveTitles[kindOf(dialogFirst)], false);
    bindDialog(popup);
}

// CE's confirm: the popup and two buttons, lit where CE lights them (showDeleteModLastWindow).
void showConfirm(const Popup& popup, const char* text1, const char* text2, const char* no, const char* yes, bool lit)
{
    cPatternEditor& e = editor();
    if (popup.beforeDialog != nullptr)
    {
        popup.beforeDialog();
    }
    for (uint8_t i = 0; i < 8; i++)
    {
        display.setControlText(e.label[i], i == 6 ? no : i == 7 ? yes : "");
        display.setControlText2(e.label[i], "");
        display.setControlValue(e.label[i], 0);
        display.setRemoveControlStyle(e.label[i], controlStyleSpecialFx2); // More's dots
        if (lit && i >= 6)
        {
            display.setControlColors(e.label[i], display.getTheme().highlightedButtonLabelsColors);
            display.setAddControlStyle(e.label[i], controlStyleBackground);
        }
        display.refreshControl(e.label[i]);
    }
    display.setControlValue(e.bgLabel, 255);
    display.refreshControl(e.bgLabel);
    mtPopups.showInfoPopup(text1, text2);
    bindDialog(popup);
    display.synchronizeRefresh();
}

void backToPage(const Popup& popup)
{
    endDialog(popup);
    popup.bindButtons();
    *popup.redrawPending = true;
}

void nameCancel()
{
    if (holder != nullptr)
    {
        backToPage(*holder);
    }
}

void nameConfirm()
{
    if (holder != nullptr)
    {
        *holder->nameEntered = true;
    }
}

void confirmNo()
{
    if (holder == nullptr)
    {
        return;
    }
    const Popup& popup = *holder;
    if (*popup.dialog == dialogOverwrite)
    {
        mtPopups.hideInfoPopup();
        char name[kNameRoom];
        snprintf(name, sizeof(name), "%s", popup.library->jobName);
        showKeyboard(popup, name); // back to the name, to change it
        return;
    }
    backToPage(popup);
}

void confirmYes()
{
    if (holder == nullptr)
    {
        return;
    }
    const Popup& popup = *holder;
    popup.queueJob(*popup.dialog == dialogDelete ? jobDelete : jobSave, dialogFirst);
    backToPage(popup);
}

} // namespace

void libraryPath(char* out, size_t size, const Library& library, bool first, const char* name, const char* suffix)
{
    snprintf(out, size, "%s/%s%s", library.dirs[kindOf(first)], name, suffix);
}

// Back to the page from the keyboard or a confirm.
void endDialog(const Popup& popup)
{
    cPatternEditor& e = editor();
    if (e.keyboardManager.getState())
    {
        e.keyboardManager.deactivateKeyboard();
    }
    if (*popup.dialog == dialogOverwrite || *popup.dialog == dialogDelete)
    {
        mtPopups.hideInfoPopup();
    }
    *popup.dialog = dialogNone;
    *popup.nameEntered = false;
    e.showTitleBar();
}

void startSave(const Popup& popup)
{
    const Library& library = *popup.library;
    dialogFirst = !*library.second;
    const uint8_t kind = kindOf(dialogFirst);
    showKeyboard(popup, *library.counts[kind] ? library.names[kind][*library.picks[kind]] : "");
}

// It asks first if the card has the name. The card is asked, not the list: FatFs takes "verse" for "Verse",
// and the list stops at 64 names.
void checkName(const Popup& popup)
{
    const Library& library = *popup.library;
    *popup.nameEntered = false;
    cPatternEditor& e = editor();
    const char* name = e.keyboardManager.getName();
    if (!library.validName(name))
    {
        return; // nothing to save under: the keyboard stays
    }
    snprintf(library.jobName, kNameRoom, "%s", name);
    char path[64];
    libraryPath(path, sizeof(path), library, dialogFirst, library.jobName, library.suffixes[kindOf(dialogFirst)]);
    if (library.files().exists(path))
    {
        e.keyboardManager.deactivateKeyboard();
        *popup.dialog = dialogOverwrite;
        showConfirm(popup, "This name already exists.", "Do you want to overwrite it?", "No", "Yes", false);
        return;
    }
    popup.queueJob(jobSave, dialogFirst);
    backToPage(popup);
}

void askDelete(const Popup& popup)
{
    const Library& library = *popup.library;
    dialogFirst = !*library.second;
    const uint8_t kind = kindOf(dialogFirst);
    snprintf(library.jobName, kNameRoom, "%s", library.names[kind][*library.picks[kind]]);
    *popup.dialog = dialogDelete;
    snprintf(questionText, sizeof(questionText), "\"%s\"?", library.jobName);
    showConfirm(popup, "Do you want to delete file:", questionText, "Cancel", "Delete", true);
}

// ---- the library's files -----------------------------------------------------------------------

namespace
{

// What a Save cut short (a power cut) leaves: <name>.bak with no file of that name is the old file, put
// back; a .bak beside its file and any .tmp are removed. names is scratch for the listing.
void tidyLibrary(const Library& library, bool first)
{
    FileIo& io = library.files();
    const char* dir = library.dirs[kindOf(first)];
    SavedName* names = library.names[kindOf(first)];
    char from[64];
    char to[64];
    size_t n = io.list(dir, ".bak", &names[0][0], kLibraryMax, sizeof(SavedName));
    for (size_t i = 0; i < n; i++)
    {
        names[i][strlen(names[i]) - 4] = 0;
        libraryPath(from, sizeof(from), library, first, names[i], ".bak");
        libraryPath(to, sizeof(to), library, first, names[i], library.suffixes[kindOf(first)]);
        if (!io.exists(to))
        {
            io.rename(from, to);
        }
        else
        {
            io.remove(from);
        }
    }
    n = io.list(dir, ".tmp", &names[0][0], kLibraryMax, sizeof(SavedName));
    for (size_t i = 0; i < n; i++)
    {
        snprintf(from, sizeof(from), "%s/%s", dir, names[i]);
        io.remove(from);
    }
}

} // namespace

bool cardFree(bool lent)
{
    return !lent && newFileManager.getStatus() == fmIdle && cardFreeOfPatternLoad();
}

void readNames(const Library& library, bool first)
{
    tidyLibrary(library, first);
    const uint8_t kind = kindOf(first);
    SavedName* names = library.names[kind];
    const size_t n =
      library.files().list(library.dirs[kind], library.suffixes[kind], &names[0][0], kLibraryMax, sizeof(SavedName));
    uint8_t kept = 0;
    for (size_t i = 0; i < n; i++)
    {
        char* name = names[i];
        const size_t length = strlen(name);
        if (length > 4)
        {
            name[length - 4] = 0; // the suffix
        }
        if (library.validName(name))
        {
            if (kept != i)
            {
                memcpy(names[kept], name, kNameRoom);
            }
            kept++;
        }
    }
    *library.counts[kind] = kept;
}

bool dropName(const Library& library, bool first, uint8_t index)
{
    SavedName* names = library.names[kindOf(first)];
    uint8_t& count = *library.counts[kindOf(first)];
    if (index >= count)
    {
        return false;
    }
    memmove(names[index], names[index + 1], static_cast<size_t>(count - index - 1) * sizeof(SavedName));
    count--;
    return true;
}

int savedIndex(const Library& library, bool first, const char* name)
{
    const uint8_t count = *library.counts[kindOf(first)];
    for (uint8_t i = 0; i < count && name[0]; i++)
    {
        if (strcmp(library.names[kindOf(first)][i], name) == 0)
        {
            return i;
        }
    }
    return -1;
}

// Save: <name>.tmp is written whole, then takes the name. A file there already becomes <name>.bak
// first and goes last, so a power cut leaves the old file or the new one (tidyLibrary).
bool saveFile(const Library& library, bool first, const uint8_t* data, size_t size)
{
    FileIo& io = library.files();
    io.makeDir("/Mods");
    io.makeDir(library.root);
    io.makeDir(library.dirs[kindOf(first)]);
    char tmp[64];
    char file[64];
    char bak[64];
    libraryPath(tmp, sizeof(tmp), library, first, library.jobName, ".tmp");
    libraryPath(file, sizeof(file), library, first, library.jobName, library.suffixes[kindOf(first)]);
    libraryPath(bak, sizeof(bak), library, first, library.jobName, ".bak");
    if (!io.write(tmp, data, size))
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

void removeFile(const Library& library, bool first)
{
    char path[64];
    libraryPath(path, sizeof(path), library, first, library.jobName, library.suffixes[kindOf(first)]);
    library.files().remove(path);
}

// ---- text --------------------------------------------------------------------------------------

const char* fitText(char* out, size_t size, const char* text, uint8_t font, int16_t width)
{
    size_t n = getMaxTextLengthThatFitSpecificWidth(&fonts[font], text, width);
    if (n > size - 1)
    {
        n = size - 1;
    }
    memmove(out, text, n); // text can be this buffer
    out[n] = 0;
    return out;
}

} // namespace fillpopup

// ---- CE's file manager (mods.h) ----------------------------------------------------------------

void* fillPatternToSave(void* pattern)
{
    using namespace fillpopup;
    return holder != nullptr && pattern == openedOn ? &patternCopy : pattern;
}

void fillBeforePatternLoad()
{
    if (fillpopup::holder != nullptr)
    {
        fillpopup::holder->beforePatternLoad();
    }
}

} // namespace mods

#endif // (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !MT_HOST_TEST
