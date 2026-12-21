"""Turns the frames render.py --alive wrote into what the home page loads.

    python alive_pack.py out/alive ../instar/web/public/alive

Each head frame gets soft edges so it sits on the body without a seam. Each lit frame gets the glow a
lens throws in a camera, and becomes a picture of light alone: colour where there is light, clear where
there is none. Two sizes are written, the full one and a half one for small screens.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
info = json.loads((SRC / "alive.json").read_text())
EDGE = 30                                              # pixels over which a head frame fades into the body
BLOOM = ((4, 0.7), (14, 0.65), (44, 0.7))             # blur radius and weight, at full size


def ramp(w: int, h: int, top: bool) -> np.ndarray:
    """1 inside, falling to 0 at the left, right and bottom edges, and at the top if asked."""
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / EDGE
    y = np.arange(h)[::-1] / EDGE
    if top:
        y = np.minimum(y, np.arange(h) / EDGE)
    m = np.minimum(np.clip(x, 0, 1)[None, :], np.clip(y, 0, 1)[:, None])
    return m * m * (3 - 2 * m)


def save(im: Image.Image, name: str, q: int) -> int:
    n = 0
    for size, k in (("2x", 1.0), ("1x", 0.5)):
        (OUT / size).mkdir(parents=True, exist_ok=True)
        out = im if k == 1.0 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        out.save(OUT / size / name, "WEBP", quality=q, method=6, alpha_quality=92)
        n += (OUT / size / name).stat().st_size
    return n


total = save(Image.open(SRC / "base.png").convert("RGBA"), "base.webp", 90)
for i in range(info["frames"]):
    if not (SRC / f"g{i:02d}.png").exists():            # a render still running: pack what there is
        continue
    h = np.asarray(Image.open(SRC / f"h{i:02d}.png").convert("RGBA"), dtype=np.float32) / 255.0
    h[..., 3] *= ramp(h.shape[1], h.shape[0], top=False)
    total += save(Image.fromarray((h * 255 + 0.5).astype(np.uint8), "RGBA"), f"h{i:02d}.webp", 88)

    g = np.asarray(Image.open(SRC / f"g{i:02d}.png").convert("RGB"), dtype=np.float32) / 255.0
    g = np.clip(g + sum(w * np.stack([gaussian_filter(g[..., c], r) for c in range(3)], -1) for r, w in BLOOM), 0, 1)
    a = g.max(-1)
    rgb = np.where(a[..., None] > 1e-4, g / np.maximum(a[..., None], 1e-4), 0.0)
    a = np.clip((a - 0.012) / (1 - 0.012), 0, 1) * ramp(g.shape[1], g.shape[0], top=True)   # the floor of the render is not light
    total += save(Image.fromarray((np.dstack([rgb, a]) * 255 + 0.5).astype(np.uint8), "RGBA"), f"g{i:02d}.webp", 82)

(OUT / "alive.json").write_text(json.dumps(info))
print(f"{info['frames']} angles, {total / 1e6:.2f} MB in both sizes, to {OUT}")
