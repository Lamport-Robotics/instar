"""Camera check for my depth camera, the Intel RealSense D435i.

What it needs: Python 3.8+, pyrealsense2 (pip install pyrealsense2) for a real run,
the camera on a USB 3 port with its own cable, nothing else. No motor, no supply.
The camera may lie on a desk facing a wall or a box 0.5 to 2 m away.

What it does, in order: list the cameras it sees, print each one's name, serial,
firmware and USB type; stream depth at 848x480 30 fps for 3 s and print the
distance at the centre of the picture; read the IMU (accel and gyro) for 2 s and
print the mean gravity, which should be near 9.8 m/s^2 when the camera is still.
It writes everything it prints to camera_check.log so it can be sent back whole.

Version 2: the depth part and the IMU part are tried separately. If the camera
refuses one (for example depth on a USB 2 port), the error is logged and the
other is still read. The run ends with code 0 only if both gave values.

Dry run is the default and uses a pretend camera. Pass --real for the camera.
--fake-fail depth|imu makes the pretend camera refuse that part, to test the above.
Sources: pyrealsense2 2.56 API notes (tessl registry, context-device.md) for
query_devices and camera_info. Stream settings: 848x480 depth and the
accel/gyro streams are the ones I believe the D435i offers; if the camera
refuses them, the program prints the error. It does not guess others.
"""
import sys, time, math, argparse

LOG = open("camera_check.log", "w")
def say(s):
    print(s); LOG.write(s + "\n"); LOG.flush()

class FakeRS:
    # Pretend camera for the dry run. Returns fixed, plausible values.
    def __init__(self, fail=None):
        self.fail = fail
    def devices(self):
        return [dict(name="Pretend D435I", serial="000000000000", firmware="0.0.0.0", usb="3.2")]
    def depth_centre(self, seconds):
        if self.fail == "depth": raise RuntimeError("pretend: couldn't resolve depth request")
        return [1.000 + 0.002 * math.sin(i) for i in range(int(seconds * 30))]
    def imu(self, seconds):
        if self.fail == "imu": raise RuntimeError("pretend: couldn't resolve motion request")
        return [(0.0, -9.81, 0.05)] * int(seconds * 200), [(0.0, 0.0, 0.0)] * int(seconds * 200)

class RealRS:
    def __init__(self):
        import pyrealsense2 as rs
        self.rs = rs
    def devices(self):
        rs = self.rs; out = []
        for d in rs.context().query_devices():
            def g(k):
                try: return d.get_info(k)
                except Exception: return "unknown"
            out.append(dict(name=g(rs.camera_info.name), serial=g(rs.camera_info.serial_number),
                            firmware=g(rs.camera_info.firmware_version), usb=g(rs.camera_info.usb_type_descriptor)))
        return out
    def depth_centre(self, seconds):
        rs = self.rs; p = rs.pipeline(); c = rs.config()
        c.enable_stream(rs.stream.depth, 848, 480, rs.format.z16, 30)
        p.start(c); vals = []
        try:
            t0 = time.time()
            while time.time() - t0 < seconds:
                f = p.wait_for_frames(2000).get_depth_frame()
                if f: vals.append(f.get_distance(424, 240))
        finally:
            p.stop()
        return vals
    def imu(self, seconds):
        rs = self.rs; p = rs.pipeline(); c = rs.config()
        c.enable_stream(rs.stream.accel); c.enable_stream(rs.stream.gyro)
        p.start(c); acc, gyr = [], []
        try:
            t0 = time.time()
            while time.time() - t0 < seconds:
                for f in p.wait_for_frames(2000):
                    m = f.as_motion_frame().get_motion_data()
                    (acc if f.get_profile().stream_type() == rs.stream.accel else gyr).append((m.x, m.y, m.z))
        finally:
            p.stop()
        return acc, gyr

def mean(v): return [sum(x[i] for x in v) / len(v) for i in range(3)] if v else None

def check_depth(cam):
    # Separate so a refused depth stream does not stop the IMU reading (review of v1).
    try:
        dv = [x for x in cam.depth_centre(3.0) if x > 0]
    except Exception as e:
        say("depth: REFUSED %s: %s" % (type(e).__name__, e)); return False
    if dv:
        say("depth at centre: %d frames with a value, mean %.3f m, min %.3f m, max %.3f m" % (len(dv), sum(dv)/len(dv), min(dv), max(dv)))
        return True
    say("depth at centre: no valid value in 3 s"); return False

def check_imu(cam):
    try:
        acc, gyr = cam.imu(2.0)
    except Exception as e:
        say("imu: REFUSED %s: %s" % (type(e).__name__, e)); return False
    ma, mg = mean(acc), mean(gyr)
    if ma:
        say("accel mean (%.3f, %.3f, %.3f) m/s^2, size %.3f m/s^2, %d samples" % (*ma, math.sqrt(sum(x*x for x in ma)), len(acc)))
    else:
        say("accel: no samples")
    if mg:
        say("gyro mean (%.4f, %.4f, %.4f) rad/s, %d samples" % (*mg, len(gyr)))
    else:
        say("gyro: no samples")
    return bool(ma and mg)

def main():
    a = argparse.ArgumentParser(); a.add_argument("--real", action="store_true")
    a.add_argument("--fake-fail", choices=["depth", "imu"], default=None)
    args = a.parse_args()
    say("MODE " + ("REAL camera" if args.real else "DRY RUN, pretend camera"))
    try:
        cam = RealRS() if args.real else FakeRS(args.fake_fail)
        devs = cam.devices()
        say("cameras found: %d" % len(devs))
        for d in devs:
            say("  name %(name)s  serial %(serial)s  firmware %(firmware)s  usb %(usb)s" % d)
        if not devs:
            say("STOP: no camera seen"); return 1
        if not str(devs[0]["usb"]).startswith("3"):
            say("NOTE: USB type is not 3.x; depth at 848x480 may be refused")
        ok_d = check_depth(cam)
        ok_i = check_imu(cam)
        say("RESULT depth %s, imu %s" % ("ok" if ok_d else "FAILED", "ok" if ok_i else "FAILED"))
        say("DONE"); return 0 if (ok_d and ok_i) else 1
    except KeyboardInterrupt:
        say("STOP: Ctrl-C"); return 1
    except Exception as e:
        say("STOP: %s: %s" % (type(e).__name__, e)); return 1

if __name__ == "__main__":
    sys.exit(main())
