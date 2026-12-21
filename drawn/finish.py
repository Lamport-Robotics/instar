#!/usr/bin/env python3
"""Finish a render: a light vignette, fine film grain (which also keeps the dark backdrop from banding
when it goes down to 8 bits), then a JPEG.

    python finish.py out/f_stand/hero.png out/final/instar-body-hero.jpg
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main() -> int:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    im = Image.open(src)
    a = np.asarray(im).astype(np.float32)
    a = a[..., :3] / (65535.0 if a.max() > 255 else 255.0)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)) / np.sqrt(2.0)
    a *= (1.0 - 0.22 * np.clip(r, 0, 1) ** 2.4)[..., None]
    rng = np.random.default_rng(7)
    g = rng.normal(0.0, 1.0, (h, w)).astype(np.float32)
    lum = a.mean(-1)
    a += (g * (0.010 + 0.012 * np.sqrt(np.clip(lum, 0, 1))))[..., None]
    out = (np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(dst, quality=93, subsampling=0)
    print(dst, f"{w}x{h}", f"{dst.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
