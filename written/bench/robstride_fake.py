"""Pretend RobStride motor for dry runs of robstride_bench.py. Version 5.

Used only when --real is not given. It knows nothing the real motor does
not tell us; it only answers in the same frame layout, so the whole program
can be tried without hardware. A run against it shows that the program
runs, nothing more.
v5: the pretend scale stops the lever only in a hold (kp 0), 0.227 rad
past where the motor started, the same place as before. In v4 it also
stopped the move at 0.35 rad, which the move's new reach check in bench
v13 rightly calls a lever held by a stop.
v4: keeps what is written to run_mode (one byte), limit_torque and
limit_cur and gives it back when read, so the bench code's read back can
be tried. keep=False makes it answer those writes and keep nothing, as the
review of bench v8 tried. Whether a real motor answers a type 17 read of
0x7005, 0x700B and 0x7018 is not known until one is on the bench.
v3: VERSION constant. i16:N puts a whole number in the first two value
bytes with the upper two 0, beside int:N, which fills all four bytes with
the sign. Which of the two a real motor sends for an int16 is not known.

Dry run options it serves (see robstride_bench.main):
  stale: a late feedback frame arrives after stop and after a buffer clear.
  kt: {index: reply}. A reply is a number (also nan, inf), None for no
      reply, 'refuse', 'wrong' for a reply of another type, 'int:N' or 'i16:N'.
  keep: False to drop writes of run_mode, limit_torque and limit_cur.
"""
import struct
import time

from robstride_bench import (at_decode, at_encode, f2u, u2f, HOST_ID,
                             T_GET_ID, T_CONTROL, T_FEEDBACK, T_ENABLE, T_STOP,
                             T_READ, T_WRITE, P_RUN_MODE, P_LIMIT_TORQUE,
                             P_LIMIT_CUR, P_VBUS, P_MECH_POS,
                             P_CAN_TIMEOUT, MODE_RESET, MODE_RUN)

VERSION = 5
KEPT = (P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR)


class FakeMotor:

    def __init__(self, sp, motor_id=0x7F, vbus=48.1, stale=False, kt=None, keep=True):
        self.sp, self.id, self.vbus, self.stale = sp, motor_id, vbus, stale
        self.kt = dict(kt or {})
        self.keep = keep
        self.angle, self.vel, self.tau = 0.123, 0.0, 0.0
        self.start = self.angle
        self.enabled = False
        self.out = b""
        self.cmd = (0.123, 0.0, 0.0, 0.0, 0.0)
        self.t = time.monotonic()
        self.timeout = 0
        self.timeout_at_enable = []
        self.limit_cur = None
        # Values a power-up might hold, unlike the ones the test writes.
        self.kept = {P_RUN_MODE: b"\x02\0\0\0", P_LIMIT_TORQUE: struct.pack("<f", 36.0),
                     P_LIMIT_CUR: struct.pack("<f", 23.0)}

    def _value(self, idx):
        # Four value bytes for a type 17 read that is answered.
        if idx == P_CAN_TIMEOUT:
            return struct.pack("<I", self.timeout)
        if idx in self.kept:
            return self.kept[idx]
        if idx in self.kt:
            k = self.kt[idx]
            if isinstance(k, str) and k.startswith("int:"):
                return struct.pack("<i", int(k[4:]))
            if isinstance(k, str) and k.startswith("i16:"):
                return struct.pack("<h", int(k[4:])) + b"\x00\x00"
            return struct.pack("<f", k)
        return struct.pack("<f", {P_VBUS: self.vbus, P_MECH_POS: self.angle}.get(idx, 0.0))

    def write(self, b):
        sp = self.sp
        can_id, d = at_decode(b)
        typ, mid = (can_id >> 24) & 0x1F, can_id & 0xFF
        if mid != self.id:
            if typ == T_GET_ID and mid == 5:   # stray frame for scan()
                self._reply((T_FEEDBACK << 24) | (0x33 << 8) | HOST_ID, b"\0" * 8)
            return
        self._step()
        if typ == T_GET_ID:
            self._reply((T_GET_ID << 24) | (self.id << 8) | 0xFE, b"\x11" * 8)
        elif typ == T_ENABLE:
            self.enabled = True
            self.timeout_at_enable.append(self.timeout)
            self._fb()
        elif typ == T_STOP:
            if self.stale and self.enabled:
                self._fb()
            self.enabled = False
            self.cmd = (self.angle, 0, 0, 0, 0)
            self._fb()
        elif typ == T_CONTROL:
            t_ff = u2f((can_id >> 8) & 0xFFFF, -sp.t_max, sp.t_max)
            a, v, kp, kd = struct.unpack(">HHHH", d)
            self.cmd = (u2f(a, -sp.a_max, sp.a_max), u2f(v, -sp.v_max, sp.v_max),
                        u2f(kp, 0, sp.kp_max), u2f(kd, 0, sp.kd_max), t_ff)
            self._fb()
        elif typ == T_READ:
            idx = struct.unpack("<H", d[0:2])[0]
            k = self.kt.get(idx, 0.0) if idx in self.kt else 0.0
            if idx in self.kt and k is None:
                return   # no answer
            if idx in self.kt and k == "wrong":
                return self._fb()
            st = 1 if idx in self.kt and k == "refuse" else 0
            val = struct.pack("<f", 0.0) if st else self._value(idx)
            self._reply((T_READ << 24) | (st << 16) | (self.id << 8) | HOST_ID,
                        d[0:4] + val)
        elif typ == T_WRITE:
            idx = struct.unpack("<H", d[0:2])[0]
            if idx == P_CAN_TIMEOUT:
                self.timeout = struct.unpack("<I", d[4:8])[0]
            elif idx in KEPT and self.keep:
                self.kept[idx] = bytes(d[4:8])
                if idx == P_LIMIT_CUR:
                    self.limit_cur = struct.unpack("<f", d[4:8])[0]
            self._fb()

    def _step(self):
        now = time.monotonic()
        dt, self.t = min(now - self.t, 0.05), now
        if self.enabled:
            a, v, kp, kd, tff = self.cmd
            self.tau = kp * (a - self.angle) + kd * (v - self.vel) + tff
            # v5: the scale is there only in a hold (kp 0), not in the move.
            if kp == 0 and self.angle > self.start + 0.227 and self.tau > 0:
                self.vel = 0.0
            else:
                self.vel += (self.tau - 0.5 * self.vel) / 0.05 * dt
                self.vel = max(min(self.vel, 3), -3)
                self.angle += self.vel * dt
        else:
            self.tau, self.vel = 0.0, 0.0

    def _fb(self):
        sp = self.sp
        mode = MODE_RUN if self.enabled else MODE_RESET
        cid = (T_FEEDBACK << 24) | (mode << 22) | (self.id << 8) | HOST_ID
        d = struct.pack(">HHHH", f2u(self.angle, -sp.a_max, sp.a_max),
                        f2u(self.vel, -sp.v_max, sp.v_max),
                        f2u(self.tau, -sp.t_max, sp.t_max), 305)
        self._reply(cid, d)

    def _reply(self, cid, d):
        self.out += at_encode(cid, d)

    def read(self, n):
        b, self.out = self.out[:n], self.out[n:]
        return b

    def reset_input_buffer(self):
        if not self.stale:   # stale: the late frame arrives after the clear
            self.out = b""

    def close(self):
        pass
