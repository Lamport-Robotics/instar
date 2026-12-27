#!/usr/bin/env python3
"""Pretend STS3215 servo for dry runs of sts3215_test.py only. Never used in
a real run. It follows the Waveshare memory table as that program reads it:
48 loaded from 16 at power-up, the lock at 55, torque on by a write to 40
(or, as a fault to test, to another address). Version 2 adds the protection
addresses 19, 34, 35, 36 at the table's initial values (19 has none given;
0 here), a stall that stops short of the limit (weak), a supply voltage, and
a servo that answers every packet with status 1 (voltage).
It does not model the overload protection itself or a sagging supply.
"""
import time
from sts3215_test import (ADDR_ID, ADDR_MAX_TORQUE, ADDR_PHASE, ADDR_TORQUE_EN,
                          ADDR_GOAL, ADDR_SPEED, ADDR_TQ_LIMIT, ADDR_LOCK, ADDR_POS,
                          ADDR_LOAD, ADDR_VOLT, ADDR_TEMP, ADDR_CURRENT,
                          ADDR_PROT_ON, ADDR_HOLD_TQ, ADDR_PROT_TIME, ADDR_OVERLOAD,
                          STEPS_PER_S_PER_COUNT, checksum, signed15, enc15)


class FakeServo:
    """Pretend servo, dry runs only; the arguments are its faults."""
    def __init__(self, sid, phase=0, start=2048, eeprom16=1000, keep_ok=True,
                 enable_on=ADDR_GOAL, echo=False, nudge=0, real_unit=None,
                 weak=None, prot_time=200, volt=120, volt_fault=False):
        self.sid, self.mem, self.out = sid, bytearray(80), b""
        self.enable_on, self.echo, self.nudge = enable_on, echo, nudge
        self.real_unit, self.keep_ok = real_unit, keep_ok
        self.weak, self.volt, self.volt_fault = weak, volt, volt_fault
        self.saved16, self.start = eeprom16, start
        self.cord = None                 # position the cord holds the lever at, in run E
        self.mem[ADDR_ID], self.mem[ADDR_PHASE] = sid, phase
        self.mem[ADDR_PROT_ON], self.mem[ADDR_HOLD_TQ] = 0, 20
        self.mem[ADDR_PROT_TIME], self.mem[ADDR_OVERLOAD] = prot_time, 80
        self.power_up()

    def power_up(self):
        """As the memory table says: 48 loaded from 16, lock set, torque off."""
        self._w2(ADDR_MAX_TORQUE, self.saved16)
        self._w2(ADDR_TQ_LIMIT, self.saved16)
        self.mem[ADDR_LOCK], self.mem[ADDR_TORQUE_EN] = 1, 0
        self.pos = float(self.start)
        self._w2(ADDR_POS, self.start); self._w2(ADDR_GOAL, self.start)
        self.mem[ADDR_VOLT], self.mem[ADDR_TEMP] = self.volt, 28
        self.questions, self.t = 0, time.time()

    def _w2(self, a, v):
        self.mem[a], self.mem[a + 1] = v & 0xFF, (v >> 8) & 0xFF

    def _r2(self, a):
        return self.mem[a] | (self.mem[a + 1] << 8)

    def question(self):
        self.questions += 1
        if self.questions == 2 and self.nudge:
            self.pos = max(0.0, min(4095.0, self.pos + self.nudge))
            self._w2(ADDR_POS, enc15(int(round(self.pos))))

    def _advance(self):
        now = time.time()
        dt, self.t = now - self.t, now
        if self.mem[ADDR_TORQUE_EN] == 1:
            unit = (self.mem[ADDR_PHASE] >> 2) & 1
            per = self.real_unit if self.real_unit is not None else STEPS_PER_S_PER_COUNT[unit]
            goal = max(0, min(4095, signed15(self._r2(ADDR_GOAL))))
            d = goal - self.pos
            stepmax = self._r2(ADDR_SPEED) * per * dt
            self.pos += max(-stepmax, min(stepmax, d))
            stalled = False
            if self.cord is not None and abs(self.pos - self.cord) > 1:
                self.pos = self.cord + (1 if self.pos > self.cord else -1)
                stalled = True
            self._w2(ADDR_POS, enc15(int(round(self.pos))))
            moving = abs(goal - self.pos) > 0.5
            if stalled:
                lim = self._r2(ADDR_TQ_LIMIT)
                cur, load = 150, (lim if self.weak is None else min(lim, self.weak))
            else:
                cur, load = (60, 120) if moving else (15, 30)
            self._w2(ADDR_CURRENT, (cur | 0x8000) if (moving and d < 0) else cur)
            self._w2(ADDR_LOAD, load)
        else:
            self._w2(ADDR_CURRENT, 0); self._w2(ADDR_LOAD, 0)

    def write(self, data):
        sid, n, instr = data[2], data[3], data[4]
        params = data[5:5 + n - 2]
        assert data[-1] == checksum(list(data[2:-1])), "bad checksum"
        echo = bytes(data) if self.echo else b""
        if sid != self.sid:
            self.out = echo
            return
        self._advance()
        if instr == 3:
            a = params[0]
            assert a >= 40 or a == ADDR_MAX_TORQUE, "pretend servo: write to an EEPROM address other than 16"
            if a == ADDR_MAX_TORQUE:
                assert self.mem[ADDR_TORQUE_EN] == 0, "pretend servo: EEPROM write with torque on"
                if self.mem[ADDR_LOCK] == 0 and self.keep_ok:
                    self.saved16 = params[1] | (params[2] << 8)
            self.mem[a:a + len(params) - 1] = bytes(params[1:])
            if a == self.enable_on:
                self.mem[ADDR_TORQUE_EN] = 1
        reply = []
        if instr == 2:
            a, ln = params[0], params[1]
            reply = list(self.mem[a:a + ln])
        body = [self.sid, len(reply) + 2, 1 if self.volt_fault else 0] + reply
        self.out = echo + bytes([0xFF, 0xFF] + body + [checksum(body)])

    def read(self, n):
        d, self.out = self.out[:n], self.out[n:]
        return d

    def reset_input_buffer(self):
        self.out = b""

    def close(self):
        pass
