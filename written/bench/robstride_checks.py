"""Torque constant check, run header and dry run helpers for
robstride_bench.py. Version 1. Moved out of robstride_bench.py at its
version 7 so that file stays under the length I can save. The only frames
sent from here are the reads of the torque constant, motor disabled.
"""
import json
import math
import platform
import struct
import subprocess

from robstride_bench import Stop, log

# A torque constant read as a float is taken as one only in this range.
# 1.09 (RS06), the RS03's and RS00's are all well inside; an int read as a
# float is below 1e-38.
KT_PLAUSIBLE = (0.01, 100.0)


def kt_reading(idx, raw, sp):
    """Sort one reply: ('unknown'|'other'|'agree', value) or raise Stop."""
    if raw is None:
        return "unknown", None
    f = struct.unpack("<f", raw)[0]
    if f == 0:
        return "unknown", 0.0      # the manual's default column says 0
    if not math.isfinite(f):
        raise Stop("0x%04X reads %r (bytes %s), not a number I understand. "
                   "Motor left disabled. Report this log." % (idx, f, raw.hex()))
    if not KT_PLAUSIBLE[0] <= abs(f) <= KT_PLAUSIBLE[1]:
        log("0x%04X holds something other than a torque constant here" % idx)
        return "other", f
    off = f / sp.kt_expected - 1.0
    if abs(off) <= sp.kt_tol:
        return "agree", f
    raise Stop("0x%04X reads %.4f N m/A, %+.1f%% from the manual's %.2f "
               "(allowed +-%.1f%%), bytes %s. Motor left disabled. Report this log."
               % (idx, f, off * 100, sp.kt_expected, sp.kt_tol * 100, raw.hex()))


def current_fence(m, sp):
    # Motor disabled here. Every index is read and logged before deciding.
    if not sp.kt_params:
        return sp.current_limit
    raws = []
    for idx in sp.kt_params:   # read and log every index before judging any
        raw = m.try_read_raw(idx)
        if raw is not None:
            log("0x%04X bytes %s: float %r, int16 %d, uint32 %d"
                % (idx, raw.hex(), struct.unpack("<f", raw)[0],
                   struct.unpack("<h", raw[:2])[0], struct.unpack("<I", raw)[0]))
        raws.append((idx, raw))
    got = [(idx,) + kt_reading(idx, raw, sp) for idx, raw in raws]
    agree = [g for g in got if g[1] == "agree"]
    if agree:
        idx, _, kt = agree[0]
        log("torque constant at 0x%04X %.4f N m/A agrees with %.2f (%+.1f%%): fence %.1f A"
            % (idx, kt, sp.kt_expected, (kt / sp.kt_expected - 1) * 100,
               sp.current_limit_kt_ok))
        return sp.current_limit_kt_ok
    log("torque constant not found at %s: current fence stays %.1f A"
        % (", ".join("0x%04X" % i for i in sp.kt_params), sp.current_limit))
    return sp.current_limit


def run_header(args, sp, bench_version):
    # What a reader of the log needs to repeat the run. No host name, no paths.
    try:
        import can_adapter
        cav = "v%s" % getattr(can_adapter, "VERSION", "1 (no VERSION)")
    except Exception:
        cav = "not loaded"
    try:
        import can
        canv = can.__version__
    except Exception:
        canv = "not installed"
    return ("run: bench v%s, checks v1, %s file v%s, can_adapter %s, fake %s, "
            "python %s, %s, python-can %s"
            % (bench_version, sp.name, sp.version, cav,
               "unused" if args.real else "v2", platform.python_version(),
               platform.system(), canv))


def socketcan_bitrate(ifname):
    # The bit rate the interface was brought up with, from iproute2's JSON.
    # None if ip is missing or does not say; the caller then logs unknown.
    try:
        out = subprocess.run(["ip", "-details", "-json", "link", "show", ifname],
                             capture_output=True, text=True, timeout=5).stdout
        return int(json.loads(out)[0]["linkinfo"]["info_data"]["bittiming"]["bitrate"])
    except Exception:
        return None


def fake_kt(text):
    # Dry run reply at a torque constant index: a number (also nan, inf),
    # none, refuse, wrong, or int:N for a whole number in the four bytes.
    k = text.lower()
    if k == "none":
        return None
    if k in ("refuse", "wrong") or k.startswith("int:"):
        return k
    return float(k)
