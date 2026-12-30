"""Torque constant check, motor limits written and read back, file version
check, adapter checks and run header for robstride_bench.py. Version 5.
Frames sent from here, all with the motor disabled: the reads of the
torque constant, and the writes and reads of run_mode, limit_torque and
limit_cur.
v5 (30 Dec): NEEDS robstride_fake 5, whose pretend scale no longer stops
the move (bench v13 checks the angle the move reaches). Nothing else.
v4 (30 Dec): NEEDS can_adapter 3, the version that asks an slcan port for
its version before opening it.
v3 (review of v2, 29 Dec):
- When one index agrees, NOTHING at the other index stops the test: a far
  float, nan, inf or a whole number of any size is logged as another
  parameter. The fence still only goes down. A reply of another type
  still stops, because then replies and questions are out of step.
- run_mode, limit_torque and limit_cur are read back after they are
  written. A value that differs, no reply or a refusal STOPS before any
  enable: the second fence counts only if the motor holds it.
- Kept as it is, with its reason: the 10 % window. A parameter that holds
  1.0 at one index passes for the constant. The cost is the 4 A fence in
  place of 5 A and a stop given up; no limit is loosened. Narrower than
  10 % and a real motor a little off its page would stop every run.
- NEEDS stays an exact match: a newer pretend motor or adapter file can
  change what a dry run shows, so it should be tried with this one first.
v2: one index agreeing is enough; whole numbers known from their bytes;
file versions checked; slcan rate compared; socketcan must be UP at 1 Mbps.
"""
import json
import math
import platform
import struct
import subprocess

from robstride_bench import Stop, log, P_RUN_MODE, P_LIMIT_TORQUE, P_LIMIT_CUR

VERSION = 5
# The file versions this code was written and tried with.
NEEDS = {"robstride_fake": 5, "can_adapter": 3}

# A torque constant read as a float is taken as one only in this range.
# 1.09 (RS06), the RS03's and RS00's are all well inside.
KT_PLAUSIBLE = (0.01, 100.0)


def kt_reading(idx, raw, sp):
    """Sort one reply: unknown, other, agree, far or odd (nan, inf)."""
    if raw is None:
        return "unknown", None
    f = struct.unpack("<f", raw)[0]
    i32 = struct.unpack("<i", raw)[0]
    if i32 == 0:
        return "unknown", 0.0      # the manual's default column says 0
    if -32768 <= i32 <= 32767:
        # Upper two bytes 0000 or ffff: a whole number (int16 or int32),
        # not a float. Read as a float it would be a denormal or nan.
        log("0x%04X holds a whole number (%d), not a torque constant" % (idx, i32))
        return "other", i32
    if not math.isfinite(f):
        return "odd", f            # also an int32 below -32768
    if not KT_PLAUSIBLE[0] <= abs(f) <= KT_PLAUSIBLE[1]:
        log("0x%04X holds something other than a torque constant here" % idx)
        return "other", f
    if abs(f / sp.kt_expected - 1.0) <= sp.kt_tol:
        return "agree", f
    return "far", f


def current_fence(m, sp):
    # Motor disabled here. Every index is read and logged before deciding.
    if not sp.kt_params:
        return sp.current_limit
    raws = []
    for idx in sp.kt_params:
        raw = m.try_read_raw(idx)
        if raw is not None:
            log("0x%04X bytes %s: float %r, int16 %d, int32 %d"
                % (idx, raw.hex(), struct.unpack("<f", raw)[0],
                   struct.unpack("<h", raw[:2])[0], struct.unpack("<i", raw)[0]))
        raws.append((idx, raw))
    got = [(idx,) + kt_reading(idx, raw, sp) for idx, raw in raws]
    agree = [g for g in got if g[1] == "agree"]
    bad = [g for g in got if g[1] in ("far", "odd")]
    if agree:
        idx, _, kt = agree[0]
        for fidx, _, f in bad:
            # The index that agrees wins; the other copy of the manual names
            # a different parameter there. The fence still only goes down.
            log("0x%04X reads %r, far from %.2f, but 0x%04X agrees: taken "
                "as another parameter at 0x%04X" % (fidx, f, sp.kt_expected, idx, fidx))
        log("torque constant at 0x%04X %.4f N m/A agrees with %.2f (%+.1f%%): fence %.1f A"
            % (idx, kt, sp.kt_expected, (kt / sp.kt_expected - 1) * 100,
               sp.current_limit_kt_ok))
        return sp.current_limit_kt_ok
    for idx, kind, f in bad:
        if kind == "odd":
            raise Stop("0x%04X reads %r, not a number I understand, and no index "
                       "agrees. Motor left disabled. Report this log." % (idx, f))
        raise Stop("0x%04X reads %.4f N m/A, %+.1f%% from the manual's %.2f "
                   "(allowed +-%.1f%%), and no index agrees. Motor left "
                   "disabled. Report this log."
                   % (idx, f, (f / sp.kt_expected - 1) * 100, sp.kt_expected,
                      sp.kt_tol * 100))
    log("torque constant not found at %s: current fence stays %.1f A"
        % (", ".join("0x%04X" % i for i in sp.kt_params), sp.current_limit))
    return sp.current_limit


def write_limits(m, sp, fence):
    # MIT mode and the motor's own limits, while disabled, each read back.
    # A type 18 write is answered with feedback, which says nothing of the
    # value, so only the read back shows the motor took it.
    for idx, name, val, fmt in ((P_RUN_MODE, "run_mode", 0, "<b"),
                                (P_LIMIT_TORQUE, "limit_torque", sp.torque_limit, "<f"),
                                (P_LIMIT_CUR, "limit_cur", fence, "<f")):
        m.write_param(idx, val, fmt)
        m.bus.clear()
        try:
            got = m.read_param(idx, fmt)
        except Stop as e:
            raise Stop("%s written, but its read back failed (%s). Motor left "
                       "disabled. Report this log." % (name, e))
        if (got != val) if fmt == "<b" else not (abs(got - val) <= 1e-4):
            raise Stop("%s reads back %r, wrote %r. Motor left disabled. "
                       "Report this log." % (name, got, val))
        log("wrote and read back %s %r" % (name, got))


def file_version(name):
    # VERSION of a file beside this one; None if missing or without one.
    try:
        mod = __import__(name)
    except ImportError:
        return None
    return getattr(mod, "VERSION", None)


def check_versions(args, sp, bench_version):
    # Stop if a file beside this one is not the version it was tried with.
    # Returns the run header line. No host name, no paths.
    need = dict(NEEDS)
    if args.real:
        need.pop("robstride_fake")
    if not (args.adapter in ("slcan", "socketcan")):
        need.pop("can_adapter")
    found = {}
    for name, want in need.items():
        got = file_version(name)
        found[name] = got
        if got != want:
            raise Stop("%s.py is version %s, this code needs version %d. Put "
                       "the matching files in the folder. Nothing was sent."
                       % (name, "missing or unnumbered" if got is None else got, want))
    bmin = getattr(sp, "bench_min", None)
    if bmin is not None and bench_version < bmin:
        raise Stop("%s file needs robstride_bench.py version %d or later, found %d"
                   % (sp.name, bmin, bench_version))
    try:
        import can
        canv = can.__version__
    except Exception:
        canv = "not installed"
    parts = ["bench v%d" % bench_version, "checks v%d" % VERSION,
             "%s file v%s" % (sp.name, sp.version)]
    parts += ["%s v%s" % (n, v) for n, v in found.items()]
    return ("run: %s, python %s, %s, python-can %s"
            % (", ".join(parts), platform.python_version(), platform.system(), canv))


def socketcan_link(ifname):
    # (bit rate, up) from iproute2's JSON; None for what ip does not say.
    try:
        out = subprocess.run(["ip", "-details", "-json", "link", "show", ifname],
                             capture_output=True, text=True, timeout=5).stdout
        d = json.loads(out)[0]
    except Exception:
        return None, None
    try:
        br = int(d["linkinfo"]["info_data"]["bittiming"]["bitrate"])
    except Exception:
        br = None
    flags = d.get("flags")
    up = ("UP" in flags) if isinstance(flags, list) else None
    return br, up


def adapter_checks(args, bitrate):
    # Before the bus is opened. Every doubt stops; nothing has been sent yet.
    if args.adapter == "socketcan":
        br, up = socketcan_link(args.port)
        log("socketcan %s: bit rate %s, up %s" % (args.port, br, up))
        if not up:
            raise Stop("%s is not reported UP by ip (%s). Bring it up with "
                       "'sudo ip link set %s up type can bitrate %d'. Nothing was sent."
                       % (args.port, up, args.port, bitrate))
        if br != bitrate:
            raise Stop("%s bit rate is %s by ip, the motor needs %d. Nothing was sent."
                       % (args.port, br, bitrate))
    elif args.adapter == "slcan":
        import can_adapter
        log("slcan bit rate can_adapter.py opens with: %d" % can_adapter.BITRATE)
        if can_adapter.BITRATE != bitrate:
            raise Stop("can_adapter.py opens slcan at %d, the bench needs %d. "
                       "Nothing was sent." % (can_adapter.BITRATE, bitrate))


def fake_kt(text):
    # Dry run reply at a torque constant index: a number (also nan, inf),
    # none, refuse, wrong, int:N (four signed bytes) or i16:N (two bytes,
    # upper bytes 0).
    k = text.lower()
    if k == "none":
        return None
    if k in ("refuse", "wrong") or k.startswith("int:") or k.startswith("i16:"):
        return k
    return float(k)
