"""Writes pin_coupon.scad from sim/pin_coupon.py, version 10 or later.

Version 2 answers the v10 review of the writer:
- the whole text is built before any file is opened, so a pin_coupon.py
  that lacks a figure leaves no empty print file;
- the print file goes beside this script, not into the folder the command
  is run from;
- when a check fails, or the text cannot be built, an older pin_coupon.scad
  beside this script is deleted, so the folder never holds a print file
  that the checks beside it do not pass;
- the first line no longer names a version typed here; it names the file
  the figures came from and the ring height used.
It runs the checks first and writes nothing if any fails.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pin_coupon.scad")
sys.path.insert(0, HERE)  # read the checks beside this file, not elsewhere

from pin_coupon import *  # noqa: F401,F403  figures and checks, one source
from pin_coupon import check


def bar(name, upright, y0):
    s = [f"// {name}"]
    if upright:
        s.append(f"translate([0,{y0},0]) rotate([90,0,0]) difference() {{")
    else:
        s.append(f"translate([0,{y0},0]) difference() {{")
    s.append("  union() {")
    for x0, x1, L in sections():
        s.append(f"    translate([{x0},0,0]) cube([{x1 - x0},{L},{BAR_H}]);")
    s.append("  }")
    for i, d in enumerate(holes()):
        x = hole_x(i)
        L = PRESS_L if i < len(PRESS) else RUN_L
        s.append(f"  translate([{x},-1,{BAR_H/2}]) rotate([-90,0,0]) "
                 f"cylinder(d={d},h={L+2});")
        cnt = marks(i)
        ny = -1 if not upright else L - NOTCH
        for k in range(cnt):
            nx = x - (cnt - 1) * NOTCH + k * 2 * NOTCH - NOTCH / 2
            s.append(f"  translate([{nx:.2f},{ny},{BAR_H-NOTCH}]) "
                     f"cube([{NOTCH},{NOTCH+1},{NOTCH+1}]);")
    s.append("}")
    return s


def ring_scad(c, od, idia, h, label):
    return [f"// {label}",
            f"translate([{c[0]:.2f},{c[1]:.2f},0]) difference() {{",
            f"  cylinder(d={od},h={h});",
            f"  translate([0,0,-1]) cylinder(d={idia},h={round(h + 2, 4)});",
            "}"]


def tab_scad():
    y0 = tab_y0()
    s = ["// tab plate: guide pin tab of forearm v10, printed flat, 2.6 mm,",
         "// loaded (dimpled) face up",
         f"translate([0,{y0},0]) difference() {{", "  union() {",
         f"    cube([{tab_len():.2f},{TAB_BASE},{TAB_T}]);"]
    for x, d in zip(tab_xs(), TAB_HOLES):
        s.append(f"    translate([{x:.2f},{TAB_BASE - 0.01},0]) "
                 f"cube([{tongue_w(d):.2f},{tongue_len(d) + 0.01:.2f},{TAB_T}]);")
    s.append("  }")
    for i, (cx, d) in enumerate(zip(hole_cx(), TAB_HOLES)):
        cy = TAB_BASE + hole_from_base(d)
        s.append(f"  translate([{cx:.3f},{cy:.3f},-1]) "
                 f"cylinder(d={d},h={TAB_T + 2});")
        n = i + 1
        span = n * TAB_MARK + (n - 1) * TAB_MARK_GAP
        for k in range(n):
            mx = cx - span / 2 + k * (TAB_MARK + TAB_MARK_GAP)
            s.append(f"  translate([{mx:.2f},{TAB_BASE / 2 - TAB_MARK / 2},"
                     f"{TAB_T - TAB_MARK_DEPTH}]) "
                     f"cube([{TAB_MARK},{TAB_MARK},{TAB_MARK_DEPTH + 1}]);")
    s.append("}")
    s += ring_scad(washer_c(), WASHER_OD, WASHER_ID, WASHER_T,
                   "washer: sets the loop 0.6 mm off the plate")
    s += ring_scad(ring_c(), RING_OD, RING_ID, RING_H,
                   f"stop ring: the press cap stops on it, pin {RING_H} out")
    c = cap_c()
    s += ["// press cap: on the pin's end; the jaw meets only this",
          f"translate([{c[0]:.2f},{c[1]:.2f},0]) cylinder(d={CAP_D},h={CAP_T});"]
    bx, h = back_x0(), BACK_W / 2
    s += ["// backing block: under the tongue while pressing, pin end in hole",
          f"translate([{bx:.2f},{y0},0]) difference() {{",
          f"  cube([{BACK_W},{BACK_W},{BACK_T}]);",
          f"  translate([{h},{h},-1]) cylinder(d={BACK_HOLE},h={BACK_T + 2});",
          "}"]
    return s


def scad():
    out = ["// pin_coupon.scad, written by sim/pin_coupon_scad.py v2 from the"
           f" figures of pin_coupon.py beside it (stop ring {RING_H} mm)",
           "$fn=96;"]
    labels = {"bar A": "bar A: hole axis horizontal, printed flat",
              "bar B": "bar B: hole axis vertical, stands on a mouth face"}
    for name, upright, y0 in bar_places():
        out += bar(labels[name], upright, y0)
    y0 = block_y0()
    out += ["// pocket block for T-16067, stands on its back face, mouths up",
            f"translate([0,{y0},{BLOCK_W}]) rotate([-90,0,0]) difference() {{",
            f"  cube([{pocket_len()},{BLOCK_W},{BAR_H}]);"]
    for i, p in enumerate(POCKETS):
        x = pocket_x(i)
        zc = BAR_H / 2
        out += [
            f"  translate([{x},-1,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={PIN_D+0.15},h={BLOCK_W+2});",
            f"  translate([{x},-0.01,{zc}]) rotate([-90,0,0]) "
            f"cylinder(d={p},h={POCKET_DEPTH});"]
        for sx in slot_xs():
            out.append(f"  translate([{x+sx-LEG_SLOT/2:.2f},-0.01,{zc}]) "
                       f"cube([{LEG_SLOT},{LEG_SLOT_L+0.01},{BAR_H}]);")
        for mx in mark_xs(i):
            out.append(f"  translate([{mx:.2f},{MARK_Y},-1]) "
                       f"cube([{MARK},{MARK},{MARK_DEPTH+1}]);")
    out.append("}")
    out += tab_scad()
    return "\n".join(out) + "\n"


def drop_old(why):
    """Delete a print file the checks beside it no longer stand behind."""
    if os.path.exists(OUT):
        os.remove(OUT)
        why += " An older pin_coupon.scad beside this file was deleted."
    print(why)
    raise SystemExit(1)


if __name__ == "__main__":
    bad = check()
    if bad:
        drop_old("FAIL, no print file: " + "; ".join(bad))
    try:
        text = scad()  # built whole before any file is opened
    except (NameError, AttributeError, TypeError) as e:
        drop_old("FAIL, no print file: pin_coupon.py beside this file is too "
                 f"old or lacks a figure ({e}). It must be version 10 or later.")
    tmp = OUT + ".part"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, OUT)  # never a half-written print file under the real name
    print(f"pin_coupon.scad written to {HERE}")
