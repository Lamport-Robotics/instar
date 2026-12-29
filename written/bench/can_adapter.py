"""CANable (or any python-can adapter) for the RobStride bench code. Version 2.

robstride_bench.py was written for RobStride's own USB to CAN adapter,
which takes "AT" serial frames (from open projects, not the maker). A
CANable does not speak AT frames: it ships with slcan firmware and can take
candleLight firmware instead (canable.io/getting-started.html). This file
lets the same bench code talk through python-can. It looks to
robstride_bench like a serial port carrying AT frames: each AT frame it is
given becomes one 29-bit CAN frame, and each CAN frame that comes back is
turned into one AT frame. Nothing in the motor protocol changes here.

v2 (review of v1): VERSION for the run header. Frames thrown away when the
bench code clears the input are now logged (id and data, the first 10 of
each clear, then a count), and counted for the closing line. Any error
while opening, sending or reading becomes a Stop with its text, so the run
ends in STOPPED and the bench code's stop path runs. The header no longer
says error frames stop the run on slcan: they cannot arrive there.

NEEDS: python-can (pip install python-can); pyserial too for slcan.
- slcan (stock CANable firmware): --adapter slcan --port /dev/ttyACM0
  (Linux), /dev/cu.usbmodemXXXX (Mac), COMx (Windows). Bit rate set here to
  1 Mbps, the RobStride manuals' rate; python-can sends "S8" for it. Its
  slcan code waits 2 s after opening the serial port before it is ready
  (python-can slcan.py, _SLEEP_AFTER_SERIAL_OPEN), so a pause there is
  normal.
- candleLight firmware on Linux: the CANable is can0. Bring it up first:
    sudo ip link set can0 up type can bitrate 1000000
  then --adapter socketcan --port can0. robstride_bench reads the bit rate
  back and stops if it is not 1 Mbps.
OPEN: which firmware the CANable ordered for me arrives with. canable.io
says CANables ship with slcan; a clone may differ. If no /dev/ttyACM device
appears but can0 does, it is candleLight.

ERROR FRAMES. python-can's slcan reader (slcan.py, _recv_internal, read
29 Dec 2026 at python-can.readthedocs.io, stable) has no path that makes an
error frame: on slcan, wrong wiring, no termination or a wrong bit rate all
look like silence, and silence is a missing reply, which stops the run.
On socketcan, error frames reach a program only if it asks for them with
an error filter; python-can's default was not checked. OPEN. So on either
adapter the run must not count on seeing one. If one does arrive, it stops.
Any other frame I do not understand also stops the run: a frame that is
not 29-bit, a remote frame, or one with other than 8 data bytes.
The stub below is for dry runs and never touches hardware.
"""
import time

VERSION = 2
BITRATE = 1000000          # RobStride manuals: CAN 1 Mbps
POLL_S = 0.01              # one wait per read; robstride_bench sets the reply timeout
CLEAR_S = 0.05             # longest a clear drains a busy bus
DROP_LINES = 10            # frames listed one by one per clear, then a count


def _log(msg):
    from robstride_bench import log
    log(msg)


def _stop(msg):
    from robstride_bench import Stop
    return Stop(msg)


class CanPort:
    """Serial-port look-alike over a python-can bus."""

    def __init__(self, bus, msg_cls, kind="stub"):
        self.bus, self.Msg, self.kind = bus, msg_cls, kind
        self.inbuf = b""
        self.sent = self.received = self.dropped = 0

    def write(self, b):
        from robstride_bench import at_decode
        can_id, d = at_decode(b)
        try:
            self.bus.send(self.Msg(arbitration_id=can_id, data=bytes(d),
                                   is_extended_id=True))
        except Exception as e:
            raise _stop("CAN send of id 0x%08X failed: %s: %s"
                        % (can_id, type(e).__name__, e))
        self.sent += 1

    def _recv(self, timeout):
        try:
            return self.bus.recv(timeout=timeout)
        except Exception as e:
            raise _stop("CAN read failed: %s: %s" % (type(e).__name__, e))

    def _check(self, m):
        # Raise on anything that is not a plain 29-bit 8-byte data frame.
        if getattr(m, "is_error_frame", False):
            raise _stop("adapter reports a CAN error frame (wiring, termination "
                        "or bit rate?)")
        if not m.is_extended_id or getattr(m, "is_remote_frame", False):
            raise _stop("frame I do not understand: id 0x%X extended %s"
                        % (m.arbitration_id, m.is_extended_id))
        if len(m.data) != 8:
            raise _stop("frame with %d data bytes, expected 8" % len(m.data))
        self.received += 1

    def _take(self, m):
        from robstride_bench import at_encode
        self._check(m)
        self.inbuf += at_encode(m.arbitration_id, bytes(m.data))

    def read(self, n):
        if not self.inbuf:
            m = self._recv(POLL_S)
            if m is not None:
                self._take(m)
        b, self.inbuf = self.inbuf[:n], self.inbuf[n:]
        return b

    def reset_input_buffer(self):
        # Every frame thrown away is logged, so a late or stray reply is seen.
        from robstride_bench import at_decode
        gone = []
        while len(self.inbuf) >= 17:
            gone.append(at_decode(self.inbuf[:17]))
            self.inbuf = self.inbuf[17:]
        part = len(self.inbuf)
        self.inbuf = b""
        end = time.monotonic() + CLEAR_S     # never spin forever on a busy bus
        busy = False
        while True:
            if time.monotonic() >= end:
                busy = True
                break
            m = self._recv(0)
            if m is None:
                break
            self._check(m)       # an error frame stops the run here too
            gone.append((m.arbitration_id, bytes(m.data)))
        for cid, d in gone[:DROP_LINES]:
            _log("dropped at clear: can id 0x%08X data %s" % (cid, bytes(d).hex()))
        if len(gone) > DROP_LINES:
            _log("dropped at clear: %d more frames" % (len(gone) - DROP_LINES))
        if part:
            _log("dropped at clear: %d bytes of a part frame" % part)
        if busy:
            _log("bus still busy after %.2f s of clearing" % CLEAR_S)
        self.dropped += len(gone)

    def close(self):
        _log("can adapter %s: sent %d frames, received %d, dropped at clears %d"
             % (self.kind, self.sent, self.received, self.dropped))
        try:
            self.bus.shutdown()
        except Exception as e:
            _log("CAN shutdown failed: %s: %s" % (type(e).__name__, e))


def open_port(kind, channel):
    try:
        import can   # python-can
    except ImportError:
        raise _stop("python-can is not installed (pip install python-can); "
                    "nothing was sent")
    if kind not in ("slcan", "socketcan"):
        raise _stop("unknown adapter kind %r; nothing was sent" % kind)
    try:
        if kind == "slcan":
            bus = can.Bus(interface="slcan", channel=channel, bitrate=BITRATE)
        else:
            bus = can.Bus(interface="socketcan", channel=channel)
    except Exception as e:
        # CanInitializationError (port missing or busy), CanInterfaceNotImplementedError
        # (no pyserial), ValueError (bad channel), OSError: all end the run.
        raise _stop("could not open %s on %r: %s: %s. Nothing was sent."
                    % (kind, channel, type(e).__name__, e))
    _log("opened %s on %s%s" % (kind, channel,
         ", 1 Mbps; this reader never reports error frames" if kind == "slcan" else ""))
    return CanPort(bus, can.Message, kind)


# ---- Dry run only: a pretend python-can bus in front of the pretend motor ----
class StubMsg:
    def __init__(self, arbitration_id, data, is_extended_id=True,
                 is_error_frame=False, is_remote_frame=False):
        self.arbitration_id, self.data = arbitration_id, bytes(data)
        self.is_extended_id = is_extended_id
        self.is_error_frame, self.is_remote_frame = is_error_frame, is_remote_frame


class StubBus:
    """Turns CAN frames into the AT bytes the pretend motor reads, and back.
    fault: None, 'error' (an error frame comes back once), 'std' (an 11-bit
    frame), 'short' (a 6-byte frame), to test that each stops the run.
    A real slcan adapter never gives 'error'; it is here for socketcan."""

    def __init__(self, fake_motor, fault=None):
        self.m, self.fault, self.sent, self.given = fake_motor, fault, 0, 0

    def send(self, msg):
        from robstride_bench import at_encode
        self.m.write(at_encode(msg.arbitration_id, msg.data))
        self.sent += 1

    def recv(self, timeout=None):
        from robstride_bench import at_decode
        if self.fault and self.sent > 3:
            f, self.fault = self.fault, None
            if f == "error":
                return StubMsg(0, b"\0" * 8, is_error_frame=True)
            if f == "std":
                return StubMsg(0x123, b"\0" * 8, is_extended_id=False)
            if f == "short":
                return StubMsg(0x02007F00, b"\0" * 6)
        b = self.m.read(17)
        if len(b) < 17:
            if timeout:
                time.sleep(min(timeout, 0.001))
            return None
        cid, d = at_decode(b)
        self.given += 1
        return StubMsg(cid, d)

    def shutdown(self):
        self.m.close()


def stub_port(fake_motor, fault=None):
    return CanPort(StubBus(fake_motor, fault), StubMsg, "stub")


# ---- Self test: python3 can_adapter.py. No hardware, no python-can needed ----
def _selftest():
    import sys
    import types
    from robstride_bench import Stop, at_encode
    ok = True

    def expect_stop(label, fn, word):
        nonlocal ok
        try:
            fn()
            print("FAIL %s: no Stop" % label)
            ok = False
        except Stop as e:
            good = word in str(e)
            ok &= good
            print("%s %s: %s" % ("ok  " if good else "FAIL", label, e))

    class InitErr(Exception):
        pass

    def bad_bus(**kw):
        raise InitErr("port busy")
    fake = types.ModuleType("can")
    fake.Bus, fake.Message = bad_bus, StubMsg
    sys.modules["can"] = fake
    expect_stop("init error", lambda: open_port("slcan", "/dev/none"), "could not open")
    expect_stop("unknown kind", lambda: open_port("pcan", "x"), "unknown adapter")

    class Bus2:
        def __init__(self, frames, fail_send=False, fail_recv=False):
            self.frames, self.fs, self.fr = list(frames), fail_send, fail_recv

        def send(self, m):
            if self.fs:
                raise OSError("No buffer space available")

        def recv(self, timeout=None):
            if self.fr:
                raise OSError("device gone")
            return self.frames.pop(0) if self.frames else None

        def shutdown(self):
            pass

    f = at_encode(0x02007FFD, b"\1" * 8)
    expect_stop("send error", lambda: CanPort(Bus2([], fail_send=True), StubMsg).write(f), "send")
    expect_stop("read error", lambda: CanPort(Bus2([], fail_recv=True), StubMsg).read(17), "read failed")
    p = CanPort(Bus2([StubMsg(0x02007FFD, b"\2" * 8) for _ in range(12)]), StubMsg)
    p.inbuf = at_encode(0x02007FFD, b"\3" * 8) + b"AT"
    p.reset_input_buffer()
    good = p.dropped == 13 and p.inbuf == b""
    ok &= good
    print("%s drop count: %d (want 13)" % ("ok  " if good else "FAIL", p.dropped))
    p2 = CanPort(Bus2([StubMsg(0, b"\0" * 8, is_error_frame=True)]), StubMsg)
    expect_stop("error frame at clear", p2.reset_input_buffer, "error frame")
    print("all checks pass" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    _selftest()
