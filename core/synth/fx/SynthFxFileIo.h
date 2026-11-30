// SPDX-License-Identifier: MIT
//
// The few file operations Synth FX needs: the plugins' folder and the project's slot file.
// The firmware implements it on CE's FileSystem (SynthFxPlatform.cpp); a host test can
// implement it in memory.

#ifndef SYNTH_FX_SYNTHFXFILEIO_H_
#define SYNTH_FX_SYNTHFXFILEIO_H_

#include <cstddef>
#include <cstdint>

namespace synthfx
{

class FileIo
{
  public:
    static constexpr size_t kReadFailed = static_cast<size_t>(-1);

    virtual ~FileIo() = default;

    // Reads up to capacity bytes; returns the file's full size (which may be larger than
    // capacity), or kReadFailed if it doesn't exist or can't be read.
    virtual size_t read(const char* path, uint8_t* buffer, size_t capacity) = 0;
    // Creates or replaces the file.
    virtual bool write(const char* path, const uint8_t* data, size_t length) = 0;
    virtual void remove(const char* path) = 0;
    virtual void makeDir(const char* path) = 0;
    virtual bool exists(const char* path) = 0;
    // The files in dir whose names end in suffix (any case), sorted, into names: up to count of
    // them, nameSize bytes each with the 0 (longer names are left out). Returns how many.
    virtual size_t list(const char* dir,
                        const char* suffix,
                        char* names,
                        size_t count,
                        size_t nameSize) = 0;
};

// The card (SynthFxPlatform.cpp): CE's FileSystem, or nothing while the card is missing or a
// computer has it (USB storage), when every call fails or does nothing.
FileIo& cardIo();

} // namespace synthfx

#endif // SYNTH_FX_SYNTHFXFILEIO_H_
