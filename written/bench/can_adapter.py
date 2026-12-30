"""CANable (or any python-can adapter) for the RobStride bench code. Version 3.

robstride_bench.py was written for RobStride's own USB to CAN adapter,
which takes "AT" serial frames (from open projects, not the maker). A
CANable does not speak AT frames: it ships with slcan firmware and can take
candleLight firmware instead (canable.io/getting-started.html). This file
lets the same bench code talk through python-can. It looks to
robstride_bench like a serial port carrying AT frames: each AT frame it is
given becomes one 29-bit CAN frame, and each CAN frame that comes back is
turned into one AT frame. Nothing in the motor protocol changes here.

v3 (review of v2, 29 Dec):
- slcan: before python-can opens the port, this file asks the device on it
  for its version ("V"), with pyserial, and writes the answer to the log.
  No answer in 1 s stops the run with "is this the CANable?". The stock
  CANable firmware answers V and nothing else (normaldotcom/canable-fw,
  src/slcan.c, README, as read at Lamport for the review); what its line
  looks like was not seen, so any printable line is taken and logged, and
  the person reads it. OPEN: a real CANable's V line. What C and V do to a
  device that is not a CANable is not known. C is sent first so the
  channel is closed, the state python-can's own open starts from.
- A clear that meets a bad frame now logs and counts what it had already
  thrown away before it stops the run.
- The closing line says "handed to python-can", not "sent". On slcan the
  firmware repeats an unacknowledged frame and queues up to 28 more
  (inc/can.h, src/can.c, per the review), so a frame handed over is not a
  frame on the wire. On a dead bus the run still ends by a missing reply.
- Self test: a recording bus that refuses any frame not 29-bit with 8
  bytes, and checks of the arguments the bus is opened with (slcan at
  1 Mbps, socketcan with none). The pretend bus used by --fake-can now
  fires its fault after the motor has answered twice, not in the scan, and
  also refuses a frame that is not 29-bit with 8 bytes.

NEEDS: python-can (pip install python-can); pyserial too for slcan.
- slcan (stock CANable firmware): --adapter slcan --port /dev/ttyACM0
  (Linux), /dev/cu.usbmodemXXXX (Mac), COMx (Windows). Check the port name:
  RobStride's own adapter and the servo adapter are serial ports too. Bit
  rate set here to 1 Mbps, the RobStride manuals' rate; python-can sends
  "S8" for it and waits 2 s after opening (_SLEEP_AFTER_SERIAL_OPEN).
- candleLight firmware on Linux: the CANable is can0. Bring it up first:
    sudo ip link set can0 up type can bitrate 1000000
  then --adapter socketcan --port can0. robstride_bench reads the bit rate
  back and stops if it is not 1 Mbps. Frames left in can0's queue after a
  run stay there until acknowledged or the link is taken down:
    sudo ip link set can0 down
OPEN: which firmware the CANable ordered for me arrives with.

ERROR FRAMES. slcan: python-can's reader makes none, so wiring, termination
or bit rate faults look like silence, and a missing reply stops the run.
socketcan: python-can asks for every error class unless told not to
(ignore_rx_error_frames False by default, socketcan.py, per the review),
so they arrive, and one stops the run. Any frame that is not 29-bit, is a
remote frame, or has other than 8 data bytes also stops the run.
On slcan a clear can end with a frame still half arrived; the next read
sees it, and the bench code's own reply checks judge it.
The stub below is for dry runs and never touches hardware.
"""
import time

VERSION = 3
BITRATE = 1000000          # RobStride manuals: CAN 1 Mbps
POLL_S = 0.01              # one wait per read; robstride_bench sets the reply timeout
CLEAR_S = 0.05             # longest a clear drains a busy bus
DROP_LINES = 10            # frames listed one by one per clear, then a count
PROBE_BAUD = 115200        # the rate python-can's slcan opens the port at
PROBE_S = 1.0              # how long to wait for the answer to V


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
        if len(d) != 8:
            raise _stop("AT frame with %d data bytes; nothing sent" % len(d))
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

    def _log_gone(self, gone, part, busy):
        for cid, d in gone[:DROP_LINES]:
            _log("dropped at clear: can id 0x%08X data %s" % (cid, bytes(d).hex()))
        if len(gone) > DROP_LINES:
            _log("dropped at clear: %d more frames" % (len(gone) - DROP_LINES))
        if part:
            _log("dropped at clear: %d bytes of a part frame" % part)
        if busy:
            _log("bus still busy after %.2f s of clearing" % CLEAR_S)
        self.dropped += len(gone)

    def reset_input_buffer(self):
        # Every frame thrown away is logged, also when the clear ends the run.
        from robstride_bench import at_decode
        gone = []
        while len(self.inbuf) >= 17:
            gone.append(at_decode(self.inbuf[:17]))
            self.inbuf = self.inbuf[17:]
        part = len(self.inbuf)
        self.inbuf = b""
        end = time.monotonic() + CLEAR_S     # never spin forever on a busy bus
        busy = False
        try:
            while True:
                if time.monotonic() >= end:
                    busy = True
                    break
                m = self._recv(0)
                if m is None:
                    break
                self._check(m)       # an error frame stops the run here too
                gone.append((m.arbitration_id, bytes(m.data)))
        finally:
            self._log_gone(gone, part, busy)

    def close(self):
        _log("can adapter %s: handed to python-can %d frames (not proof they "
             "reached the wire), received %d, dropped at clears %d"
             % (self.kind, self.sent, self.received, self.dropped))
        try:
            self.bus.shutdown()
        except Exception as e:
            _log("CAN shutdown failed: %s: %s" % (type(e).__name__, e))


def probe_slcan(channel, serial_mod=None):
    """Ask the device on the port for its version before anything else.
    Sends only the text C (close channel) and V (version). Returns the line."""
    if serial_mod is None:
        try:
            import serial as serial_mod     # pyserial
        except ImportError:
            raise _stop("pyserial is not installed (pip install pyserial); "
                        "nothing was sent")
    try:
        s = serial_mod.Serial(channel, PROBE_BAUD, timeout=0.05)
    except Exception as e:
        raise _stop("could not open %r to ask its version: %s: %s. Nothing was sent."
                    % (channel, type(e).__name__, e))
    try:
        s.write(b"C\r")
        time.sleep(0.05)
        s.reset_input_buffer()
        s.write(b"V\r")
        buf, end = b"", time.monotonic() + PROBE_S
        while time.monotonic() < end and b"\r" not in buf and b"\n" not in buf:
            buf += s.read(64)
    except Exception as e:
        raise _stop("asking %r its version failed: %s: %s" % (channel, type(e).__name__, e))
    finally:
        try:
            s.close()
        except Exception:
            pass
    line = buf.replace(b"\r", b"\n").split(b"\n")[0].strip()
    if not line:
        raise _stop("no answer to V on %r in %.1f s: is this the CANable? Check "
                    "the port name. No CAN frame was sent." % (channel, PROBE_S))
    try:
        text = line.decode("ascii")
    except UnicodeDecodeError:
        raise _stop("answer to V on %r is not text (%s): is this the CANable? "
                    "No CAN frame was sent." % (channel, line[:32].hex()))
    if not text.isprintable():
        raise _stop("answer to V on %r is not printable: %r. No CAN frame was sent."
                    % (channel, text[:40]))
    _log("device on %s answers V with: %s  (read it: it should name a CANable "
         "or slcan firmware)" % (channel, text[:80]))
    return text


def open_port(kind, channel, serial_mod=None):
    try:
        import can   # python-can
    except ImportError:
        raise _stop("python-can is not installed (pip install python-can); "
                    "nothing was sent")
    if kind not in ("slcan", "socketcan"):
        raise _stop("unknown adapter kind %r; nothing was sent" % kind)
    if kind == "slcan":
        probe_slcan(channel, serial_mod)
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
    frame), 'short' (a 6-byte frame), to test that each stops the run. The
    fault comes after the motor has answered twice, so after the scan.
    A real slcan adapter never gives 'error'; it is here for socketcan.
    Like a recording bus, it refuses a frame that is not 29-bit with 8 bytes."""

    def __init__(self, fake_motor, fault=None):
        self.m, self.fault, self.sent, self.given = fake_motor, fault, 0, 0

    def send(self, msg):
        from robstride_bench import at_encode
        if not msg.is_extended_id or len(msg.data) != 8:
            raise ValueError("stub bus: frame not 29-bit with 8 bytes")
        self.m.write(at_encode(msg.arbitration_id, msg.data))
        self.sent += 1

    def recv(self, timeout=None):
        from robstride_bench import at_decode
        if self.fault and self.given >= 2:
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

    def check(label, good, detail=""):
        nonlocal ok
        ok &= bool(good)
        print("%s %s %s" % ("ok  " if good else "FAIL", label, detail))

    def expect_stop(label, fn, word):
        try:
            fn()
            check(label, False, ": no Stop")
        except Stop as e:
            check(label, word in str(e), ": %s" % e)

    class FakeSerial:
        """A serial port that answers V with a set reply, and records writes."""
        reply, opened, written = b"", [], []

        def __init__(self, port, baud, timeout=None):
            FakeSerial.opened.append((port, baud))
            self.out = b""

        def write(self, b):
            FakeSerial.written.append(b)
            if b == b"V\r":
                self.out = FakeSerial.reply

        def reset_input_buffer(self):
            self.out = b""

        def read(self, n):
            b, self.out = self.out[:n], self.out[n:]
            return b

        def close(self):
            pass
    ser = types.ModuleType("serial")
    ser.Serial = FakeSerial

    opened = []

    class InitErr(Exception):
        pass

    def bad_bus(**kw):
        raise InitErr("port busy")

    def rec_bus(**kw):
        opened.append(kw)
        return RecBus()

    class RecBus:
        """Records each frame and refuses one that is not 29-bit with 8 bytes."""
        def __init__(self):
            self.frames = []

        def send(self, m):
            if not m.is_extended_id or len(m.data) != 8:
                raise ValueError("not 29-bit 8-byte")
            self.frames.append(m)

        def recv(self, timeout=None):
            return None

        def shutdown(self):
            pass

    fake = types.ModuleType("can")
    fake.Message = StubMsg
    sys.modules["can"] = fake

    fake.Bus = bad_bus
    FakeSerial.reply = b"vSomething\r"
    expect_stop("init error", lambda: open_port("slcan", "/dev/none", ser), "could not open")
    expect_stop("unknown kind", lambda: open_port("pcan", "x", ser), "unknown adapter")

    fake.Bus = rec_bus
    FakeSerial.reply, FakeSerial.written = b"", []
    expect_stop("silent port", lambda: open_port("slcan", "/dev/x", ser), "no answer to V")
    check("silent port: only C and V written", FakeSerial.written == [b"C\r", b"V\r"],
          repr(FakeSerial.written))
    check("silent port: bus never opened", opened == [])
    FakeSerial.reply = b"\xff\xfe\x00\r"
    expect_stop("binary answer", lambda: open_port("slcan", "/dev/x", ser), "not text")
    FakeSerial.reply = b"canable fw test\r"
    p = open_port("slcan", "/dev/x", ser)
    check("slcan opened at 1 Mbps", opened[-1] == dict(interface="slcan",
          channel="/dev/x", bitrate=1000000), repr(opened[-1]))
    check("probe at 115200", FakeSerial.opened[-1] == ("/dev/x", 115200))
    p.write(at_encode(0x02007FFD, b"\1" * 8))
    m = p.bus.frames[-1]
    check("frame 29-bit, 8 bytes, id kept", m.is_extended_id and len(m.data) == 8
          and m.arbitration_id == 0x02007FFD)
    n = len(FakeSerial.opened)
    open_port("socketcan", "can0", ser)
    check("socketcan opened without bit rate", opened[-1] == dict(interface="socketcan",
          channel="can0"), repr(opened[-1]))
    check("socketcan not probed", len(FakeSerial.opened) == n)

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
    check("drop count", p.dropped == 13 and p.inbuf == b"", "%d (want 13)" % p.dropped)
    p2 = CanPort(Bus2([StubMsg(0, b"\0" * 8, is_error_frame=True)]), StubMsg)
    expect_stop("error frame at clear", p2.reset_input_buffer, "error frame")
    good3 = [StubMsg(0x02007FFD, b"\4" * 8) for _ in range(3)]
    for bad in (StubMsg(0, b"\0" * 8, is_error_frame=True),
                StubMsg(0x123, b"\0" * 8, is_extended_id=False),
                StubMsg(0x02007F00, b"\0" * 6)):
        p3 = CanPort(Bus2(good3 + [bad]), StubMsg)
        p3.inbuf = at_encode(0x02007FFD, b"\5" * 8)
        try:
            p3.reset_input_buffer()
            check("bad frame mid clear", False, ": no Stop")
        except Stop:
            check("bad frame mid clear: 4 counted", p3.dropped == 4, "%d" % p3.dropped)
    print("all checks pass" if ok else "SOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    _selftest()
