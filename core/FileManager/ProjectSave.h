#ifndef FILEMANAGER_PROJECTSAVE_H_
#define FILEMANAGER_PROJECTSAVE_H_

#include "FileManagerOperation.h"
#include "mtStructs.h"

#include <stdint.h>

class ProjectSave : public FileManagerOperation
{
  public:
    virtual void update() override;
    virtual float getProgress() override;

    bool saveProject(char* projectPathToSave, char* projectNameToSave);

    // Saves a copy of the open project to path/name, for example as a template. The open
    // project keeps its name, its location, its Recent entry and its unsaved state. Without
    // notes, the copy gets one pattern, pattern 1, with its steps cleared, and a song of
    // that pattern only.
    bool saveProjectCopy(const char* path, const char* name, bool withNotes);
    bool isSavingCopy() const { return copyMode; }
    bool isCopyWithNotes() const { return copyWithNotes; }
    const char* getDestinationPath() const { return destPath; }
    const char* getDestinationName() const { return destName; }

  private:
    enum ProjectSaveStep
    {
        initStep,
        copyProjectFile,
        copyPatternFiles,
        copyInstrumentFiles,
        finishStep,
    };

    ProjectSaveStep operationStep;

    int currentInstrument;
    int currentPattern;
    uint8_t copyStep;

    uint32_t instrumentsSizeTotal;
    uint32_t instrumentsSizeCopied;

    bool isIncrementalSave = false;

    // Where this save writes: the open project for Save and Save As, another folder for a copy.
    char destPath[PATCH_SIZE] = {};
    char destName[PROJECT_NAME_SIZE] = {};
    bool copyMode = false;
    bool copyWithNotes = true;
    char** existingInstrumentsList = nullptr;
    uint32_t existingInstrumentsSizeOut = 0;

    bool startSave();
    void writeEmptyFirstPattern();
    void saveProjectInit();
    void copyProject();
    bool copyPaterns(int& idx);
    bool copyInstruments(int idx, uint8_t& copyState);
    void saveProjectFinish();

    void listProjectExistingInstruments();
    void clearExistingInstrumentList();
    void operationError();

    uint32_t calcWorkspaceInstrumentsSize();
};

#endif /* FILEMANAGER_PROJECTSAVE_H_ */
