"""CANable (or any python-can adapter) for the RobStride bench code. Version 1.

robstride_bench.py was written for RobStride's own USB to CAN adapter,
which takes "AT" serial frames (from open projects, not the maker). The
adapter on my order list is a CANable. A CANable does not speak AT frames:
it ships with slcan firmware and can take candleLight firmware instead
(canable.io/getting-started.html). AT bytes sent to it would be garbage.
This file lets the same bench code talk through python-can. It looks to
robstride_bench like a serial port carrying AT frames: each AT frame it is
given becomes one 29-bit CAN frame, and each CAN frame that comes back is
turned into one AT frame. Nothing in the motor protocol changes here.

NEEDS: python-can (pip install python-can); pyserial too for slcan.
- slcan (stock CANable firmware): --adapter slcan --port /dev/ttyACM0
  (Linux; it may also be /dev/ttyUSBx; COMx on Windows). Bit rate set
  here to 1 Mbps, the RobStride manuals' rate.
- candleLight firmware on Linux: the CANable is can0. Bring it up first:
    sudo ip link set can0 up type can bitrate 1000000
  then --adapter socketcan --port can0. The bit rate is set by that
  command, not by this file.
OPEN: which firmware the CANable ordered for me arrives with. canable.io
says CANables ship with slcan; a clone may differ. Try slcan first; if no
/dev/ttyACM device appears but can0 does, it is candleLight.
Termination: the motor end needs 120 ohm across CAN H and L, and so does
the adapter end. Whether the CANable fitted has its own is OPEN: check
before the run (about 60 ohm between H and L with both ends, power off).

Any frame I do not understand stops the run: an error frame, a frame that
is not 29-bit, a remote frame, or one with fewer than 8 data bytes.
Python-can and the stub below are the only code here; the stub is for dry
runs and never touches hardware.
"""
import time

BITRATE = 1000000          # RobStride manuals: CAN 1 Mbps
POLL_S = 0.01              # one wait per read; robstride_bench sets the reply timeout


class CanPort:
    """Serial-port look-alike over a python-can bus."""

    def __init__(self, bus, msg_cls):
        self.bus, self.Msg = bus, msg_cls
        self.inbuf = b""

    def write(self, b):
        from robstride_bench import at_decode
        can_id, d = at_decode(b)
        self.bus.send(self.Msg(arbitration_id=can_id, data=bytes(d),
                               is_extended_id=True))

    def _take(self, m):
        from robstride_bench import at_encode, Stop
        if getattr(m, "is_error_frame", False):
            raise Stop("adapter reports a CAN error frame (wiring, termination "
                       "or bit rate?)")
        if not m.is_extended_id or getattr(m, "is_remote_frame", False):
            raise Stop("frame I do not understand: id 0x%X extended %s"
                       % (m.arbitration_id, m.is_extended_id))
        if len(m.data) != 8:
            raise Stop("frame with %d data bytes, expected 8" % len(m.data))
        self.inbuf += at_encode(m.arbitration_id, bytes(m.data))

    def read(self, n):
        if not self.inbuf:
            m = self.bus.recv(timeout=POLL_S)
            if m is not None:
                self._take(m)
        b, self.inbuf = self.inbuf[:n], self.inbuf[n:]
        return b

    def reset_input_buffer(self):
        self.inbuf = b""
        end = time.monotonic() + 0.05     # never spin forever on a busy bus
        while time.monotonic() < end and self.bus.recv(timeout=0) is not None:
            pass

    def close(self):
        self.bus.shutdown()


def open_port(kind, channel):
    from robstride_bench import Stop
    try:
        import can   # python-can
    except ImportError:
        raise Stop("python-can is not installed (pip install python-can); "
                   "nothing was sent")
    if kind == "slcan":
        bus = can.Bus(interface="slcan", channel=channel, bitrate=BITRATE)
    elif kind == "socketcan":
        bus = can.Bus(interface="socketcan", channel=channel)
    else:
        raise ValueError("unknown adapter kind %r" % kind)
    return CanPort(bus, can.Message)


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
    frame), 'short' (a 6-byte frame), to test that each stops the run."""

    def __init__(self, fake_motor, fault=None):
        self.m, self.fault, self.sent = fake_motor, fault, 0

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
        return StubMsg(cid, d)

    def shutdown(self):
        self.m.close()


def stub_port(fake_motor, fault=None):
    return CanPort(StubBus(fake_motor, fault), StubMsg)
