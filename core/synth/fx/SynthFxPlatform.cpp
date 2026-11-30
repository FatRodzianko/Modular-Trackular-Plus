// SPDX-License-Identifier: MIT
//
// The firmware's side of Synth FX: the card (CE's FileSystem behind FileIo), the plugins' memory
// in SDRAM (which the MPU lets run code), CE's cache sync from the .ptfx loader, the cycle
// counter, the host table plugins call, and the main loop's update. Main loop only.

#ifdef FEATURE_SYNTH

#include "SynthFx.h"
#include "SynthFxFileIo.h"
#include "SynthFxPlugins.h"

#include "Platform.h"
#include "SdPaths.h"
#include "Tracker.h"
#include "core/interface.h"
#include "ptfx_loader.h"

#include <algorithm>
#include <cmath>
#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>
#include <strings.h>

namespace synthfx
{

namespace
{

Platform* platform()
{
    return Tracker::getInstance()->getPlatform();
}

Timer* timer()
{
    return platform()->getTimer();
}

// ---- the card --------------------------------------------------------------------------------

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
        int found = static_cast<int>(std::min(count, kListMax));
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
          static_cast<int>(std::min(nameSize - 1, kListNameMax)),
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
    static constexpr size_t kListMax = plugins::kCatalogSize;
    static constexpr size_t kListNameMax = 63;
    static char listNames[kListMax * (kListNameMax + 1)];
    static char* listEntries[kListMax];

  private:
    // The card, or nullptr while it is missing or lent to a computer
    static FileSystem* usable()
    {
        FileSystem* fs = platform()->getFileSystem();
        return fs != nullptr && fs->isSdCardInserted() && mtInterface.isSdCardUsable() ? fs
                                                                                       : nullptr;
    }
};

__NOINIT(EXTERNAL_RAM) char CardIo::listNames[CardIo::kListMax * (CardIo::kListNameMax + 1)];
__NOINIT(EXTERNAL_RAM) char* CardIo::listEntries[CardIo::kListMax];

CardIo card;

// ---- the plugins' memory and host table --------------------------------------------------------

// The pools: SDRAM, not zeroed at startup (the runtime zeroes what it gives out)
__NOINIT(EXTERNAL_RAM) alignas(32) uint8_t codePool[plugins::kCodePoolSize];
__NOINIT(EXTERNAL_RAM) alignas(32) uint8_t statePool[plugins::kStatePoolSize];

uint32_t cycles()
{
    return timer()->clockCycles();
}

uint32_t millis()
{
    return timer()->millis();
}

void syncCode(void* addr, uint32_t size)
{
    PtfxLoader::syncInstructionCache(addr, size);
}

uint32_t randomState = 0x9E3779B9u;

uint32_t random()
{
    uint32_t x = randomState; // xorshift32; the main loop's calls between blocks only stir it
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    randomState = x;
    return x;
}

float hostSin(float x)
{
    return sinf(x);
}
float hostCos(float x)
{
    return cosf(x);
}
float hostTan(float x)
{
    return tanf(x);
}
float hostTanh(float x)
{
    return tanhf(x);
}
float hostExp(float x)
{
    return expf(x);
}
float hostLog(float x)
{
    return logf(x);
}
float hostPow(float x, float y)
{
    return powf(x, y);
}
float hostSqrt(float x)
{
    return sqrtf(x);
}
float hostAbs(float x)
{
    return fabsf(x);
}
float hostMin(float x, float y)
{
    return fminf(x, y);
}
float hostMax(float x, float y)
{
    return fmaxf(x, y);
}

int print(char* out, uint32_t size, const char* format, float value)
{
    return snprintf(out, size, format, static_cast<double>(value)); // format() only: the main loop
}

const PtsfxHost host = {
    1u,      PTSFX_RATE, PTSFX_BLOCK, hostSin, hostCos, hostTan, hostTanh, hostExp,
    hostLog, hostPow,    hostSqrt,    hostAbs, hostMin, hostMax, random,   print,
};

void startPlugins()
{
    FileSystem* fs = platform()->getFileSystem();
    const std::string dir = SdPaths::synthFxDir(fs); // the runtime copies it
    // A quarter of a block: 128 frames at 44.1 kHz is 2,902 us
    const uint32_t budget = timer()->clockCyclesPerUs() * (2902u / 4u);
    const plugins::Env env = { dir.c_str(), codePool, statePool, syncCode,
                               cycles,      millis,   budget,    &host };
    plugins::start(card, env);
}

} // namespace

FileIo& cardIo()
{
    return card;
}

void update()
{
    initSlots();
    if (!plugins::started())
    {
        FileSystem* fs = platform()->getFileSystem();
        if (fs == nullptr || !fs->isSdCardInserted() || !mtInterface.isSdCardUsable())
        {
            return;
        }
        startPlugins();
    }
    plugins::update();
    updateSlots(); // a project's slots made, old plugins let go
}

void pageOpened()
{
    if (!plugins::started())
    {
        update();
    }
    if (plugins::started())
    {
        plugins::scan(); // the card may have new files
        retryFailed();
    }
}

} // namespace synthfx

#endif // FEATURE_SYNTH
