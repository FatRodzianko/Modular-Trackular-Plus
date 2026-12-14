#!/usr/bin/env python3
"""The lockup recorder on the real boot path: does a lockup get written down, and does it restart?

    python tools/emu/test_lockup_recorder.py <diagnostic firmware.axf>

Built with CUSTOM_DEFINES=-DMT_LOCKUP_RECORDER=1. Each case makes what a device would do happen by hand:
the SysTick interrupt keeps firing, the main loop stops counting, or a fault handler is entered with a
fault's stack frame. What this can't show is whether a real fault or stall on the device reaches them, or
whether SNVS and SDRAM really survive that reset.
"""
import struct
import sys
from pathlib import Path

from unicorn import UC_HOOK_MEM_WRITE

sys.path.insert(0, str(Path(__file__).parent))
from boot_rig import BootRig  # noqa: E402
from machine import after_hooked_store  # noqa: E402
from sai_model import SaiModel, start_audio  # noqa: E402

AIRCR = 0xE000ED0C
CFSR = 0xE000ED28
BFAR = 0xE000ED38
IABR0 = 0xE000E300
SNVS_LPGPR = 0x400D4100
FRAME_SP = 0x20050000
STALLED_PC = 0x60012344
STALLED_LR = 0x60012001
RETURN_ADDRESS = 0x60023457
PLAY = 23
SAI1_TCSR = 0x40384008
SAI1_RCSR = 0x40384088
FEF = 1 << 18
FR = 1 << 25

failures = 0


def check(ok, what):
    global failures
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    failures += 0 if ok else 1


class Rig(BootRig):
    def __init__(self, axf):
        super().__init__(axf)
        m = self.m
        self.resets = 0

        def on_reset(uc, access, address, size, value, user):
            after_hooked_store(uc)
            if address == AIRCR and value & 4:
                self.resets += 1
                uc.emu_stop()
        m.uc.hook_add(UC_HOOK_MEM_WRITE, on_reset, begin=AIRCR, end=AIRCR + 3)

    def to_pattern_screen(self):
        updates = [0]

        def on_update(mm):
            updates[0] += 1
        self.watch(self.m.addr("_ZN14cPatternEditor6updateEv"), on_update)
        self.fill_stack()
        self.boot()
        for _ in range(3000):
            self.loop()
            self.interrupt()
            self.beat()
            if updates[0] > 5:
                return True
        return False

    def beat(self):
        self.m.call(self.m.addr("mtLockupBeat"))

    def frame(self):
        """An exception frame as the CPU stacks it, then a return address further up."""
        words = [0, 0, 0, 0, 0, STALLED_LR, STALLED_PC, 0x61000000, 0, 0, RETURN_ADDRESS]
        self.m.write(FRAME_SP, struct.pack(f"<{len(words)}I", *words))

    def tick(self):
        """SysTick, on the interrupted code's stack."""
        try:
            self.m.call(self.m.addr("SysTick_Handler"), stack=FRAME_SP, max_insns=3_000_000)
        except RuntimeError:
            pass        # the spin after a reset

    def log(self):
        return self.sd.files.get("/mfx_log.txt", b"").decode()

    def carry_over(self, old):
        """What survives a reset: SDRAM (record) and SNVS, and the card."""
        name = next(n for n, y in self.syms.items() if n.endswith("6recordE") and y.addr >= 0x80000000)
        at, size = self.syms[name].addr, self.syms[name].size
        self.m.write(at, bytes(old.m.read(at, size)))
        self.m.write(SNVS_LPGPR, bytes(old.m.read(SNVS_LPGPR, 32)))
        self.sd.files.update(old.sd.files)


def main():
    axf = sys.argv[1]
    r = Rig(axf)
    ok = r.to_pattern_screen()
    check(ok and not r.failures, f"boots to the Pattern screen ({r.failures})")
    # The forced stall test waits for its own case below
    force_at = next(y.addr for n, y in r.syms.items() if n.endswith("forceStallAtMsE"))
    r.m.w32(force_at, 0xFFFFFFFF)
    check(all(l.startswith("start. Firmware ") for l in r.log().splitlines()), "a clean start logs only its start line")

    # Normal running: the main loop beats, so no restart however long
    r.frame()
    for _ in range(4000):
        r.beat()
        r.tick()
    check(r.resets == 0, "a running main loop never restarts it")

    # A pause while stopped is allowed up to 20 s
    for _ in range(3000):
        r.tick()
    check(r.resets == 0, "3 s without the main loop while stopped: no restart")
    r.beat()
    r.tick()

    # One Play, as the unit would see it
    r.press(PLAY)
    r.loop()
    r.interrupt()
    r.release(PLAY)
    r.loop()
    for _ in range(50):
        r.beat()
        r.loop()
        r.interrupt()
    # Every switch On for the Stop only, so the line has to list them all; put back after
    switches = r.syms["_ZN4mods8switchesE"]
    defaults = r.syms["_ZN4mods8defaultsE"]
    saved = (bytes(r.m.read(switches.addr, switches.size)), bytes(r.m.read(defaults.addr, defaults.size)))
    r.m.write(switches.addr, b"" * switches.size)
    r.m.write(defaults.addr, b"" * defaults.size)
    # Templates (16) and PNEM QoL (17) are device-wide: their project switch stays 0, and the line
    # still lists them, from Config -> Mods (lockupRecorder.cpp, modsOnText)
    for mod in (16, 17):
        r.m.write(switches.addr + mod, b"\x00")
    r.press(PLAY)
    r.loop()
    r.interrupt()
    r.release(PLAY)
    for _ in range(4):
        r.loop()
    r.m.write(switches.addr, saved[0])
    r.m.write(defaults.addr, saved[1])
    log = r.log()
    print("     " + log.strip())
    play = log.splitlines()[-1] if log else ""
    check(play.startswith("play ") and "Audio interrupt" in play and "voices" in play, "Stop writes the Play's line")
    check("Audio hardware: interrupt " in play and "blocks since the start" in play, "which ends with the image and the audio hardware")
    check(', project "' in log and "Polyphony " in log, "the line names the project and each part's Polyphony")
    names = ("Humanize", "Global Swing", "Master FX", "Color Song", "Synths", "Synth FX", "Templates",
             "PNEM QoL")
    check("mods on: " in log and all(n in log.split(". Master FX")[0] for n in names),
          "and lists the mods that are On, by the names Config shows")

    # The audio interrupt stops with nothing holding it off: the main loop runs on, the clock moves
    before = len(r.log())
    r.now += 200
    for _ in range(4):
        r.loop()
    check("AUDIO STOPPED" not in r.log()[before:], "200 ms without a block: nothing logged yet")
    r.now += 200
    for _ in range(4):
        r.loop()
    stopped = r.log()[before:]
    print("     " + stopped.strip())
    check(stopped.startswith("AUDIO STOPPED: the last block came ") and "held off 0" in stopped,
          "400 ms without a block: the catcher logs it, with nothing holding the interrupt off")
    check("Audio hardware: interrupt " in stopped and "before it (ms after the start:" in stopped
          and stopped.count(";") >= 1, "with the audio hardware and the trail before it")
    before = len(r.log())
    r.interrupt()
    for _ in range(4):
        r.loop()
    back = r.log()[before:]
    check(back.startswith("AUDIO BACK after "), "a block again: logged as back")
    before = len(r.log())
    r.now += 1000
    for _ in range(4):
        r.loop()
    r.interrupt()
    for _ in range(4):
        r.loop()
    check("AUDIO" not in r.log()[before:], "each is logged once per start")

    # The CE fix (AudioHardware.cpp): SAI1's FIFO error interrupt. The rig's peripherals are plain
    # memory, so a register keeps what was written and the handler's write can be read back.
    tx_errors, rx_errors = r.m.addr("mtSaiTxFifoErrors"), r.m.addr("mtSaiRxFifoErrors")
    healthy_tx, healthy_rx = 0x90100001, 0x80000001          # running, no error (the unit's readings)
    r.m.w32(SAI1_TCSR, healthy_tx)
    r.m.w32(SAI1_RCSR, healthy_rx)
    r.m.call(r.m.addr("SAI1_IRQHandler"))
    check(r.m.r32(SAI1_TCSR) == healthy_tx and r.m.r32(SAI1_RCSR) == healthy_rx
          and r.m.call(tx_errors) == 0 and r.m.call(rx_errors) == 0,
          "SAI interrupt without an error: the registers and the counts are left alone")
    stalled_tx = 0x90140401                                  # the silent start's reading, error interrupt on
    r.m.w32(SAI1_TCSR, stalled_tx)
    r.m.w32(SAI1_RCSR, healthy_rx | FEF)
    r.m.call(r.m.addr("SAI1_IRQHandler"))
    check(r.m.r32(SAI1_TCSR) == stalled_tx | FR and r.m.r32(SAI1_RCSR) == healthy_rx | FEF | FR,
          "a FIFO error: written back as read with the FIFO reset, so the flag clears and the rest stays")
    check(r.m.call(tx_errors) == 1 and r.m.call(rx_errors) == 1, "and each side's count goes up")
    before = len(r.log())
    for _ in range(4):
        r.loop()
        r.interrupt()
    cleared = r.log()[before:]
    print("     " + cleared.strip())
    check(cleared.startswith("SAI FIFO ERROR CLEARED: first seen by the main loop ")
          and "FIFO errors cleared: transmit 1, receive 1." in cleared, "the log says it was cleared, with the counts")
    r.m.w32(SAI1_TCSR, healthy_tx)
    r.m.w32(SAI1_RCSR, healthy_rx)

    # The forced stall test (TimeControl.cpp), against SAI1 as its documentation describes it
    # (sai_model.py), started by CE's own code. On the unit (diag9, 2026-12-13) the test's first DMA check
    # took the DMA's refill of the emptied FIFO for the DMA running, and logged UNEXPECTED with SAI
    # 90170001; the model gives the same with that check. The check now waits for the refill first.
    sai = SaiModel(r.m)
    idle = r.m.add_stub(lambda mm: 0)
    start_audio(r.m, sai, idle, idle)
    sai.advance(2 * 256, deliver=False)
    update = r.m.addr("_ZN11TrackerImpl6updateEv")
    for _ in range(4):
        sai.call(update, r.tracker)
        r.interrupt()
    before = len(r.log())
    r.m.w32(force_at, 0)
    for _ in range(4):
        sai.call(update, r.tracker)
        r.interrupt()
    forced = r.log()[before:]
    print("     " + forced.strip()[:700])
    check(forced.startswith("FORCED STALL TEST ") and "DMA moving before yes; FIFO error after starving yes; "
          "error set, DMA request on: SAI 90170001, DMA moving no;" in forced,
          "forced stall: starving sets the error, and the error alone keeps the DMA still once the FIFO is full")
    check("PASS: the FIFO error stopped the DMA, and the fix brought it back" in forced
          and "after the fix's interrupt: errors cleared 1, DMA moving yes" in forced and sai.taken == 1,
          "the fix's interrupt is taken as the error interrupt comes back on, and the DMA runs again")
    check(sai.tcsr() == 0x90100401, f"leaving the transmitter as it ran (SAI {sai.tcsr():08x})")
    before = len(r.log())
    for _ in range(4):
        sai.call(update, r.tracker)
        r.interrupt()
    check("FORCED" not in r.log()[before:] and "SAI FIFO ERROR CLEARED" not in r.log()[before:],
          "it runs once per start, and isn't reported as a natural error")
    sai.remove()
    r.m.w32(force_at, 0xFFFFFFFF)
    r.m.w32(SAI1_TCSR, healthy_tx)

    # The main loop stalls while playing, with the interrupt looking active
    r.press(PLAY)
    r.loop()
    r.interrupt()
    r.release(PLAY)
    r.loop()
    r.beat()
    r.tick()
    r.m.w32(IABR0, 1)
    for i in range(2999):
        r.tick()
    check(r.resets == 0, "2,999 ms stalled while playing: not yet")
    r.tick()
    check(r.resets == 1, "3,000 ms stalled while playing: restarts")

    # The next start finds it
    r2 = Rig(axf)
    r2.carry_over(r)
    r2.to_pattern_screen()
    for _ in range(4):
        r2.loop()
    log = r2.log()
    print("     " + log[-600:].strip().replace("\n", "\n     "))
    check("LOCKUP: main loop stalled, playing" in log, "the next start logs the stall")
    check(f"pc {STALLED_PC:08x}" in log and f"lr {STALLED_LR:08x}" in log, "with the interrupted code's pc and lr")
    check(f"{RETURN_ADDRESS:08x}" in log, "and the return addresses on the stack")
    check("Inside the audio interrupt then: yes" in log, "and that it was inside the audio interrupt")

    r3 = Rig(axf)
    r3.carry_over(r2)
    before = r3.log()
    r3.to_pattern_screen()
    for _ in range(4):
        r3.loop()
    check("LOCKUP" not in r3.log()[len(before):], "it's logged once, not at every start")

    # A fault
    r3.m.w32(CFSR, 0x8200)
    r3.m.w32(BFAR, 0x20280000)
    r3.frame()
    try:
        r3.m.call(r3.m.addr("BusFault_Handler"), stack=FRAME_SP, max_insns=3_000_000)
    except RuntimeError:
        pass
    check(r3.resets == 1, "a bus fault restarts instead of spinning")
    r4 = Rig(axf)
    r4.carry_over(r3)
    r4.to_pattern_screen()
    for _ in range(4):
        r4.loop()
    log = r4.log()
    print("     " + log[-500:].strip().replace("\n", "\n     "))
    check("LOCKUP: bus fault" in log and "cfsr 00008200" in log and "bfar 20280000" in log,
          "the next start logs the fault, its registers and address")
    print(f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
