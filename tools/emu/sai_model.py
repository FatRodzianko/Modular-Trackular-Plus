# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""SAI1's transmitter and its eDMA channel 0, modelled as the chip's documentation describes them, for the
rigs, whose peripherals are otherwise plain memory.

What it follows, and from where:
- The transmit FIFO: 32 words (FSL_FEATURE_SAI_FIFO_COUNT), the watermark from TCR1[TFW]. FRF is set while
  an enabled channel's FIFO holds the watermark or fewer, FWF while it is empty (TCR3[TCE] enables it).
- The transmitter takes one word per word slot while TE and the channel are on. With the FIFO empty it
  underruns and sets FEF. With TCR4[FCONT] 0, as CE sets it (peripherals.c, fifoContinueOneError false),
  it then stops until FEF is cleared ("On FIFO error, the SAI will continue from the start of the next
  frame after the FIFO error flag has been cleared", MIMXRT1051.h). FEF, SEF and WSF clear only when
  written as 1; FR empties the FIFO and doesn't stick; BCE comes on with TE.
- The eDMA: while ERQ (set by SERQ, cleared by CERQ), FRDE and FRF, one minor loop (NBYTES) goes into the
  FIFO per word slot: SADDR moves on by NBYTES and CITER counts down. At half and at the end of the major
  loop it raises the channel's interrupt if CSR asks for it, and with ESG loads the next TCD from DLAST_SGA.
- The NVIC: SAI1 (IRQ 56) is taken while ISER enables it, TCSR[FEIE] is on and FEF is set.

What it leaves out: the receiver (RCSR stays plain memory), real bus timing (time moves one word slot per
WORD_ACCESSES register accesses to the SAI or the DMA, or when a test advances it), frame alignment after
an error, interrupt priorities between the two interrupts, and anything the documentation doesn't say.
It is a model of the documentation: it can show what our code does if the chip behaves as described,
never that the chip does.
"""
from __future__ import annotations

import struct

from machine import STACK_TOP, STUB_RET, after_hooked_store
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP

SAI1 = 0x40384000
TCSR, TCR1, TCR3, TCR4 = SAI1 + 0x08, SAI1 + 0x0C, SAI1 + 0x14, SAI1 + 0x18
DMA0 = 0x400E8000
ERQ, CERQ, SERQ = DMA0 + 0x0C, DMA0 + 0x1A, DMA0 + 0x1B
TCD0 = 0x400E9000
ISER, ICER, IPR = 0xE000E100, 0xE000E180, 0xE000E400
SAI1_IRQ, DMA_IRQ = 56, 0

TE, BCE, FR, SR = 1 << 31, 1 << 28, 1 << 25, 1 << 24
WSF, SEF, FEF, FWF, FRF = 1 << 20, 1 << 19, 1 << 18, 1 << 17, 1 << 16
FEIE, FRDE = 1 << 10, 1 << 0
CONTROL = 0xF0001F03                    # TE STOPE DBGE BCE, the five interrupt enables, FWDE FRDE
FIFO = 32
WORD_ACCESSES = 150                     # register accesses per word slot (11.3 us at 44.1 kHz stereo)
ESG, INTHALF, INTMAJOR = 1 << 4, 1 << 2, 1 << 1


class SaiModel:
    def __init__(self, m):
        self.m, self.uc = m, m.uc
        self.control = m.r32(TCSR) & CONTROL
        self.flags = m.r32(TCSR) & (WSF | SEF | FEF)
        self.fifo = 0
        self.erq = m.r32(ERQ) & 1
        self.enabled = set()
        self.never = set()              # interrupts a test keeps from being taken
        self.blocked = 0                # word slots the DMA leaves its requests unserved: the race
        self.words = 0                  # word slots so far
        self.underruns = 0
        self.audio_pending = 0          # the DMA's half and major interrupts not yet delivered
        self.audio_isr = None           # if set, Python-driven time delivers them by calling this address
        self.accesses = 0
        self.running = False            # inside call(): a stop delivers an interrupt
        self.in_handler = False
        self.taken = 0                  # SAI1 interrupts delivered
        self.stops = {}                 # address -> one-shot callback, run while stopped there
        self.hooks = [
            self.uc.hook_add(UC_HOOK_MEM_WRITE, self._on_tcsr_write, begin=TCSR, end=TCSR + 3),
            self.uc.hook_add(UC_HOOK_MEM_READ, self._on_tcsr_read, begin=TCSR, end=TCSR + 3),
            self.uc.hook_add(UC_HOOK_MEM_WRITE, self._on_dma_write, begin=CERQ, end=SERQ),
            self.uc.hook_add(UC_HOOK_MEM_READ, self._on_access, begin=TCD0, end=TCD0 + 0x1F),
            self.uc.hook_add(UC_HOOK_MEM_WRITE, self._on_nvic_write, begin=ISER, end=ICER + 0x1F),
        ]
        self._store()

    def remove(self):
        for h in self.hooks:
            self.uc.hook_del(h)
        self.hooks = []

    # -- registers ---------------------------------------------------------------------------------
    def channel_on(self):
        return bool(self.m.r32(TCR3) & (1 << 16))

    def watermark(self):
        return self.m.r32(TCR1) & 0x1F

    def tcsr(self):
        value = self.control | self.flags
        if self.channel_on():
            value |= FRF if self.fifo <= self.watermark() else 0
            value |= FWF if self.fifo == 0 else 0
        return value

    def _store(self):
        self.uc.mem_write(TCSR, struct.pack("<I", self.tcsr()))

    def _on_tcsr_write(self, uc, access, address, size, value, user):
        after_hooked_store(uc)
        self.flags &= ~(value & (WSF | SEF | FEF))
        if value & (FR | SR):
            self.fifo = 0
        self.control = value & CONTROL
        if self.control & TE:
            self.control |= BCE
        self._tick()
        self._store()
        self._check_interrupt()

    def _on_tcsr_read(self, uc, access, address, size, value, user):
        self._tick()
        self._store()

    def _on_access(self, uc, access, address, size, value, user):
        self._tick()

    def _on_dma_write(self, uc, access, address, size, value, user):
        after_hooked_store(uc)
        if value & 0x1F == 0:               # channel 0 (CE's transmit channel); SAEE/CAEE (bit 6) aside
            if address == SERQ:
                self.erq = 1
            elif address == CERQ:
                self.erq = 0
        self.uc.mem_write(ERQ, struct.pack("<I", (self.m.r32(ERQ) & ~1) | self.erq))

    def _on_nvic_write(self, uc, access, address, size, value, user):
        after_hooked_store(uc)
        base = ISER if address < ICER else ICER
        first = (address - base) * 8
        for bit in range(size * 8):
            if value >> bit & 1:
                (self.enabled.add if base == ISER else self.enabled.discard)(first + bit)
        self._check_interrupt()

    def priority(self, irq):
        return self.m.r8(IPR + irq)

    # -- time --------------------------------------------------------------------------------------
    def _tick(self):
        self.accesses += 1
        if self.accesses >= WORD_ACCESSES:
            self.accesses = 0
            self.slot()

    def slot(self):
        """One word slot. The DMA answers a request at once, before and after the transmitter takes its
        word, so a running FIFO reads above its watermark (FRF clear, as the unit reads it). The frame
        timing runs while TE is on, error or not, so WSF sets each slot."""
        serve = not self.blocked
        self.blocked = max(0, self.blocked - 1)
        if serve:
            self._serve()
        if self.control & TE:
            self.flags |= WSF
        halted = self.flags & FEF and not self.m.r32(TCR4) & (1 << 28)
        if self.control & TE and self.channel_on() and not halted:
            if self.fifo:
                self.fifo -= 1
            else:
                self.flags |= FEF
                self.underruns += 1
                self._check_interrupt()
        if serve:
            self._serve()
        self.words += 1

    def _serve(self):
        if self.erq and self.control & FRDE and self.channel_on() and self.fifo <= self.watermark():
            self._minor_loop()

    def _minor_loop(self):
        m = self.m
        nbytes, soff = m.r32(TCD0 + 0x08), struct.unpack("<h", m.read(TCD0 + 0x04, 2))[0]
        citer, biter = m.read(TCD0 + 0x16, 2), m.read(TCD0 + 0x1E, 2)
        citer, biter = struct.unpack("<H", citer)[0] & 0x7FFF, struct.unpack("<H", biter)[0] & 0x7FFF
        csr = struct.unpack("<H", m.read(TCD0 + 0x1C, 2))[0]
        if not nbytes or not soff or not citer:
            return
        self.fifo = min(FIFO, self.fifo + nbytes // abs(soff))
        m.w32(TCD0, m.r32(TCD0) + nbytes)
        citer -= 1
        if citer == biter // 2 and csr & INTHALF:
            self.audio_pending += 1
        if citer == 0:
            if csr & INTMAJOR:
                self.audio_pending += 1
            if csr & ESG:
                m.write(TCD0, m.read(m.r32(TCD0 + 0x18), 32))
                return
            m.w32(TCD0, m.r32(TCD0) + m.r32(TCD0 + 0x0C))
            citer = biter
        m.write(TCD0 + 0x16, struct.pack("<H", citer))

    def advance(self, words, deliver=True):
        """Word slots from Python, between firmware calls: interrupts are delivered as they come."""
        for _ in range(words):
            self.slot()
            if deliver:
                self.deliver()

    def deliver(self):
        """Interrupts that are due, taken from Python (no firmware code is running)."""
        while self._sai_due():
            self._take_sai()
        while self.audio_pending and self.audio_isr is not None:
            self.audio_pending -= 1
            self.m.call(self.audio_isr, max_insns=50_000_000)

    # -- the SAI1 interrupt ------------------------------------------------------------------------
    def _sai_due(self):
        return (not self.in_handler and SAI1_IRQ in self.enabled - self.never and self.control & FEIE
                and self.flags & FEF)

    def _check_interrupt(self):
        if self.running and self._sai_due():
            self.uc.emu_stop()

    def _take_sai(self, stack=None):
        self.in_handler = True
        try:
            self.m.call(self.m.addr("SAI1_IRQHandler"), stack=stack, max_insns=1_000_000)
        finally:
            self.in_handler = False
        self.taken += 1

    def call(self, func, *args, max_insns=300_000_000, stack=None):
        """Machine.call, with the SAI1 interrupt taken inside the call as soon as it is due, on the
        interrupted code's stack, and the one-shot stops in self.stops run where they are."""
        m, uc = self.m, self.uc
        hooks = []
        for address, callback in self.stops.items():
            def on_code(uc_, a, size, user, cb=callback, at=address):
                if at in self.stops:
                    del self.stops[at]
                    self._stop_callback = cb
                    uc_.emu_stop()
            hooks.append(uc.hook_add(UC_HOOK_CODE, on_code, begin=address & ~1, end=address & ~1))
        self._stop_callback = None
        regs_sp = STACK_TOP - 0x100 if stack is None else stack
        m.uc.reg_write(UC_ARM_REG_SP, regs_sp)
        from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
        for reg, value in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            uc.reg_write(reg, value & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_LR, STUB_RET | 1)
        pc = func | 1
        self.running = True
        try:
            while True:
                try:
                    uc.emu_start(pc, STUB_RET, count=max_insns)
                except UcError as e:
                    raise RuntimeError(f"emulation stopped at pc={uc.reg_read(UC_ARM_REG_PC):#010x}: {e}") from e
                now = uc.reg_read(UC_ARM_REG_PC)
                if now == STUB_RET:
                    return uc.reg_read(UC_ARM_REG_R0)
                callback, self._stop_callback = self._stop_callback, None
                if not callback and not self._sai_due():
                    raise RuntimeError(f"function did not return (pc={now:#010x}); raise max_insns?")
                state = uc.context_save()
                frame = (uc.reg_read(UC_ARM_REG_SP) - 0x68) & ~7
                self.running = False
                if callback:
                    callback()
                while self._sai_due():
                    self._take_sai(stack=frame)
                self.running = True
                uc.context_restore(state)
                pc = now | 1
        finally:
            self.running = False
            for h in hooks:
                uc.hook_del(h)


def start_audio(m, sai, update, input_update):
    """CE's own audio start on a rig: BOARD_InitPeripherals (SEMC_Init stubbed: it waits on the SDRAM
    controller, and the rigs map SDRAM themselves), then AudioHardware::init with a codec whose calls do
    nothing. update and input_update are the stubs the DMA interrupts end in."""
    m.stub_function(m.addr("SEMC_Init"), lambda mm: 0)
    sai.call(m.addr("BOARD_InitPeripherals"), max_insns=50_000_000)
    vtable = m.alloc(64 * 4, 4)
    idle = m.add_stub(lambda mm: 0)
    for i in range(64):
        m.w32(vtable + 4 * i, idle)
    codec = m.alloc(256, 8)
    m.w32(codec, vtable)
    hardware = m.alloc(256, 8)
    sai.call(m.addr("_ZN13AudioHardware4initEP8Sgtl5000PFvPvS2_EPFvS2_E"), hardware, codec, update,
             input_update, max_insns=50_000_000)
