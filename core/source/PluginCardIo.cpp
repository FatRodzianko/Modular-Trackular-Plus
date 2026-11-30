// SPDX-License-Identifier: MIT
//
// The card for the card plugins' hosts (pluginkit/FileIo.h): CE's FileSystem, while the card is
// in and the Tracker has it. Main loop only.

#include "pluginkit/FileIo.h"

#include "Platform.h"
#include "SdPaths.h"
#include "Tracker.h"
#include "core/interface.h"

#include <algorithm>
#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>
#include <strings.h>

namespace pluginkit
{

namespace
{

class CardIo : public FileIo
{
  public:
    size_t read(const char* path, uint8_t* buffer, size_t capacity) override
    {
        FileSystem* fs = usable();
        if (fs == nullptr || !fs->exists(path))
        {
            return kReadFailed;
        }
        auto [isOpen, file] = fs->openFile(path);
        if (!isOpen)
        {
            return kReadFailed;
        }
        const size_t size = fs->getFileSize(file);
        const size_t wanted = std::min(size, capacity);
        const int32_t got = fs->readFile(buffer, wanted, file); // < 0: an error
        fs->closeFile(file);
        return got >= 0 && static_cast<size_t>(got) == wanted ? size : kReadFailed;
    }

    bool write(const char* path, const uint8_t* data, size_t length) override
    {
        FileSystem* fs = usable();
        if (fs == nullptr)
        {
            return false;
        }
        auto [isOpen, file] = fs->openFile(path, FileSystem::FileOpenMode::kWriteCreateNew);
        if (!isOpen)
        {
            return false;
        }
        const int32_t written = fs->writeFile(data, length, file); // < 0: an error
        fs->closeFile(file);
        return written >= 0 && static_cast<size_t>(written) == length;
    }

    void remove(const char* path) override
    {
        FileSystem* fs = usable();
        if (fs != nullptr && fs->exists(path))
        {
            fs->remove(path);
        }
    }

    void makeDir(const char* path) override
    {
        FileSystem* fs = usable();
        if (fs != nullptr)
        {
            SdPaths::ensureDir(fs, path);
        }
    }

    bool exists(const char* path) override
    {
        FileSystem* fs = usable();
        return fs != nullptr && fs->exists(path);
    }

    size_t list(const char* dir,
                const char* suffix,
                char* names,
                size_t count,
                size_t nameSize) override
    {
        FileSystem* fs = usable();
        if (fs == nullptr || count == 0 || nameSize < 2 || !fs->exists(dir))
        {
            return 0;
        }
        int found = static_cast<int>(std::min(count, kCardListMax));
        fs->listDirContents(
          dir,
          FileSystem::DirContentType::kFiles,
          [suffix](const char* name)
          {
              const size_t length = strlen(name);
              const size_t suffixLength = strlen(suffix);
              return length > suffixLength && strcasecmp(name + length - suffixLength, suffix) == 0;
          },
          listNames,
          static_cast<int>(sizeof(listNames)),
          static_cast<int>(std::min(nameSize - 1, kCardListNameMax)),
          found,
          listEntries);
        const size_t n = found > 0 ? static_cast<size_t>(found) : 0;
        for (size_t i = 0; i < n; i++)
        {
            snprintf(names + i * nameSize, nameSize, "%s", listEntries[i]);
        }
        return n;
    }

    // listDirContents' working space: names packed one after another, and where each starts
    static char listNames[kCardListMax * (kCardListNameMax + 1)];
    static char* listEntries[kCardListMax];

  private:
    // The card, or nullptr while it is missing or lent to a computer
    static FileSystem* usable()
    {
        FileSystem* fs = Tracker::getInstance()->getPlatform()->getFileSystem();
        return fs != nullptr && fs->isSdCardInserted() && mtInterface.isSdCardUsable() ? fs
                                                                                       : nullptr;
    }
};

__NOINIT(EXTERNAL_RAM) char CardIo::listNames[kCardListMax * (kCardListNameMax + 1)];
__NOINIT(EXTERNAL_RAM) char* CardIo::listEntries[kCardListMax];

CardIo card;

} // namespace

FileIo& cardIo()
{
    return card;
}

} // namespace pluginkit
