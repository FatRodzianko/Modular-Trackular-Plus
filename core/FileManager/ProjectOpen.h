#ifndef FILEMANAGER_PROJECTOPEN_H_
#define FILEMANAGER_PROJECTOPEN_H_

#include "FileManagerOperation.h"

#include <stdint.h>

class ProjectOpen : public FileManagerOperation
{
  public:
    virtual void update() override;
    virtual float getProgress() override;

    // asNew: the project becomes a new, unnamed project once it is in the Workspace (a project
    // template): Save asks for a name, and the project it came from is never written.
    bool openProject(char* path, char* name, bool asNew = false);
    bool isOpeningAsNew() const { return openAsNew; }

  private:
    enum ProjectOpenStep
    {
        initStep,
        loadProjectFile,
        saveProjectFile,
        copyPatternFiles,
        copyInstrumentFiles,
        copySampleFiles,
        finishStep,
    };

    ProjectOpenStep operationStep;

    int currentInstrument;
    int currentPattern;
    uint8_t copyStep;

    uint32_t sampleMemoryCopied;

    char** instrumentsList;
    uint32_t instrumentsSizeOut;

    bool openAsNew = false;

    uint32_t memoryToCopyTotal;
    uint32_t memoryToCopyDone;

    void openProjectInit();
    void loadProjectFileFromSd();
    bool copyPaterns(int& idx);
    bool copyInstruments(int idx, uint8_t& copyState);
    bool copySamples(int idx, uint8_t& copyState);
    void openProjectFinish();

    void operationError();

    void listProjectNewInstruments();
    void clearInstrumentList();

    uint32_t calcProjectInstrumentsSize();
    uint32_t countProjectPatterns();
};

#endif /* FILEMANAGER_PROJECTOPEN_H_ */
