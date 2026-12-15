#!/usr/bin/env python3
# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The audio start against SAI1 as its documentation describes it (sai_model.py): CE's own start-up code,
then the start-up race on purpose, with and without the fix.

    python tools/emu/test_sai_start.py <firmware.axf> [--stock <firmware without the fix.axf>]

Some starts of the unit had no audio at all (2026-12): the transmit FIFO underran once at the start, the
SAI stopped on the error (CE runs it with FCONT 0) and nothing in CE ever cleared it. The fix
(SAI1_IRQHandler in platforms/imx/source/AudioHardware.cpp, its set-up in AudioHardware::init) clears it.
On a real start the race is how fast the DMA answers the FIFO's first request; here the DMA is held off
for some word slots on purpose, at the start or later on.

What this can show: what CE's start-up code sets, that the fix's interrupt is enabled and taken, and what
the code does if the chip behaves as described. What it can't: whether the chip behaves as described,
real timing, or how often the race happens on a unit. The unit showed one natural error cleared in four
starts (diag9, 2026-12-13); the silent start's reading was SAI 90140001.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from machine import Machine  # noqa: E402
from sai_model import DMA_IRQ, FEF, FEIE, SAI1_IRQ, TE, SaiModel, start_audio  # noqa: E402

BLOCK_WORDS = 256               # one audio block: 128 frames of two words
HEALTHY = 0x90100401            # TE BCE WSF FEIE FRDE: the unit's reading with the fix, running
SILENT = 0x90140001             # TE BCE WSF FEF FRDE: the unit's silent start (stock CE: no FEIE)
RACE = 64                       # word slots the DMA is held off for: well past the FIFO's 32 words

failures = 0


def check(ok, what):
    global failures
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    failures += 0 if ok else 1


def start(axf, race_at_start=False, take_sai=True):
    """A machine with the peripherals mapped, CE's audio started on the model. race_at_start holds the
    DMA off as AudioInputI2S::begin starts: the transmitter is on by then, and the fix's set-up not yet."""
    m = Machine(Path(axf))
    m.uc.mem_map(0x40000000, 0x10000000)
    m.uc.mem_map(0xE0000000, 0x100000)
    sai = SaiModel(m)
    if not take_sai:
        sai.never.add(SAI1_IRQ)
    blocks = [0]
    update = m.add_stub(lambda mm: blocks.__setitem__(0, blocks[0] + 1))
    idle = m.add_stub(lambda mm: 0)
    if race_at_start:
        def race():
            sai.blocked = RACE
            sai.advance(RACE, deliver=False)
        sai.stops[m.addr("_ZN13AudioInputI2S5beginEPFvPvE")] = race
    start_audio(m, sai, update, idle)
    sai.audio_isr = m.addr("_ZN14AudioOutputI2S3isrEv")
    return m, sai, blocks


def tx_errors(m):
    """The fix's transmit error count (AudioHardware.cpp). Read from its variable: only the diagnostic
    builds call mtSaiTxFifoErrors, so the linker leaves it out of the others."""
    return m.r32(m.addr("_ZL17s_saiTxFifoErrors"))


def run(sai, blocks, count):
    before = blocks[0]
    sai.advance(count * BLOCK_WORDS)
    return blocks[0] - before


def fixed(axf):
    print("-- the image with the fix", flush=True)
    m, sai, blocks = start(axf)
    check(SAI1_IRQ in sai.enabled and sai.control & FEIE,
          "AudioHardware::init enables SAI1's FIFO error interrupt in the SAI and in the NVIC")
    check(sai.priority(SAI1_IRQ) == sai.priority(DMA_IRQ),
          f"at the audio DMA interrupt's priority ({sai.priority(SAI1_IRQ):#x}, {sai.priority(DMA_IRQ):#x})")
    got = run(sai, blocks, 20)
    check(got in (19, 20, 21) and sai.underruns == 0 and tx_errors(m) == 0,
          f"no race: 20 blocks' time gives {got} blocks, no underrun, nothing cleared")
    check(sai.tcsr() == HEALTHY, f"and reads SAI {sai.tcsr():08x}, as the unit does running ({HEALTHY:08x})")

    print("-- the race at the start, before the fix's set-up", flush=True)
    m, sai, blocks = start(axf, race_at_start=True)
    check(sai.underruns >= 1 and sai.taken >= 1 and tx_errors(m) >= 1 and not sai.flags & FEF,
          f"the underrun's error is taken as soon as init enables the interrupt ({sai.underruns} underruns, "
          f"{sai.taken} taken, {tx_errors(m)} counted)")
    got = run(sai, blocks, 20)
    check(got in (19, 20, 21) and sai.tcsr() == HEALTHY,
          f"and the audio runs: {got} blocks in 20 blocks' time, SAI {sai.tcsr():08x}")

    print("-- the race later on, while running", flush=True)
    m, sai, blocks = start(axf)
    run(sai, blocks, 5)
    sai.blocked = RACE
    got = run(sai, blocks, 20)
    check(sai.underruns >= 1 and sai.taken >= 1 and got >= 18 and sai.tcsr() == HEALTHY,
          f"an underrun while running is cleared and the audio goes on: {got} blocks in 20 blocks' time, "
          f"{sai.taken} taken, SAI {sai.tcsr():08x}")

    print("-- the same image with the fix's interrupt never taken", flush=True)
    m, sai, blocks = start(axf, race_at_start=True, take_sai=False)
    got = run(sai, blocks, 20)
    check(got <= 1 and sai.flags & FEF and sai.control & TE,
          f"the error stops the audio for good: {got} blocks in 20 blocks' time, SAI {sai.tcsr():08x}")


def stock(axf):
    print("-- an image without the fix", flush=True)
    m, sai, blocks = start(axf)
    check(SAI1_IRQ not in sai.enabled and not sai.control & FEIE, "nothing enables SAI1's interrupt")
    got = run(sai, blocks, 20)
    check(got in (19, 20, 21), f"no race: {got} blocks in 20 blocks' time")
    m, sai, blocks = start(axf, race_at_start=True)
    got = run(sai, blocks, 20)
    check(got <= 1 and sai.tcsr() == SILENT,
          f"the race at the start: {got} blocks in 20 blocks' time, SAI {sai.tcsr():08x}, the unit's "
          f"silent-start reading ({SILENT:08x})")


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__)
        return 2
    fixed(args[0])
    if "--stock" in args:
        stock(args[args.index("--stock") + 1])
    print(f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
