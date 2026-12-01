"""Cut artwork into jigsaw pieces and animate the last pieces flying into place.

Used by render_pv.py for the reel opener: the art is on screen from frame 0 (most pieces already
placed, so the product is recognisable at once), and the remaining pieces glide in from the table
below and snap into their holes, finishing the puzzle.
"""
import random
import numpy as np
from PIL import Image, ImageFilter


def _labels(w, h, cols, rows, seed):
    """Per-pixel piece index with round tabs/blanks on every inner edge."""
    rng = random.Random(seed)
    cw, ch = w / cols, h / rows
    ys, xs = np.mgrid[0:h, 0:w]
    lab = (np.minimum((ys / ch).astype(int), rows - 1) * cols + np.minimum((xs / cw).astype(int), cols - 1))
    r = 0.2 * min(cw, ch)
    # vertical inner edges (between col c-1 and c)
    for row in range(rows):
        for c in range(1, cols):
            s = rng.choice((-1, 1))  # +1: tab belongs to the left piece, sticking right
            cx, cy = c * cw + s * 0.75 * r, (row + 0.5) * ch
            m = (xs - cx) ** 2 + (ys - cy) ** 2 <= r * r
            lab[m] = row * cols + (c - 1 if s > 0 else c)
    for row in range(1, rows):
        for c in range(cols):
            s = rng.choice((-1, 1))  # +1: tab belongs to the upper piece, sticking down
            cx, cy = (c + 0.5) * cw, row * ch + s * 0.75 * r
            m = (xs - cx) ** 2 + (ys - cy) ** 2 <= r * r
            lab[m] = (row - 1 if s > 0 else row) * cols + c
    return lab


class Jigsaw:
    def __init__(self, art, cols=None, rows=None, missing=0.4, seed=7):
        art = art.convert("RGB")
        w, h = art.size
        if cols is None:
            cols = 8 if w >= h else 6
            rows = max(3, round(cols * h / w))
        self.size = (w, h)
        lab = _labels(w, h, cols, rows, seed)
        a = np.asarray(art)
        # seams: darken pixels on a label boundary so the cut shows like a real puzzle
        edge = np.zeros_like(lab, bool)
        edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
        edge[1:, :] |= lab[1:, :] != lab[:-1, :]
        em = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
        seam = np.asarray(em).astype(np.float32)[..., None] / 255.0
        shaded = (a * (1 - 0.35 * seam)).astype(np.uint8)
        self.assembled = Image.fromarray(shaded)
        rng = random.Random(seed + 1)
        n = cols * rows
        # edge pieces stay put, interior pieces are the ones that fly in (keeps the outline intact)
        inner = [k for k in range(n) if 0 < k // cols < rows - 1 and 0 < k % cols < cols - 1]
        rng.shuffle(inner)
        self.moving = sorted(inner[:max(1, round(n * missing))])
        self.pieces = {}
        hole = np.zeros((h, w), bool)
        for k in self.moving:
            m = lab == k
            hole |= m
            yy, xx = np.where(m)
            y0, y1, x0, x1 = yy.min(), yy.max() + 1, xx.min(), xx.max() + 1
            rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
            rgba[..., :3] = shaded[y0:y1, x0:x1]
            rgba[..., 3] = m[y0:y1, x0:x1] * 255
            self.pieces[k] = (Image.fromarray(rgba), (x0, y0))
        base = shaded.copy()
        base[hole] = (base[hole] * 0.18 + np.array([20, 24, 28]) * 0.82).astype(np.uint8)
        self.with_holes = Image.fromarray(base)
        # flight plan: start below the frame, scattered, rotated
        self.plan = {}
        for i, k in enumerate(self.moving):
            self.plan[k] = dict(dx=rng.uniform(-0.6, 0.6) * w, dy=rng.uniform(0.75, 1.25) * h,
                                rot=rng.uniform(-70, 70), order=i)

    def board(self, t, t0, t1):
        """The art at time t: holes before their piece lands, assembled once all pieces are in.
        Returns (image, flying) where flying = [(piece_rgba, (x, y))] in art coordinates still
        in the air (drawn on top by the caller so they can leave the frame)."""
        n = len(self.moving)
        if t >= t1:
            return self.assembled, []
        img = self.with_holes.copy()
        flying = []
        span = (t1 - t0)
        fly = span * 0.42
        for k in self.moving:
            pl = self.plan[k]
            start = t0 + (span - fly) * pl["order"] / max(1, n - 1)
            s = (t - start) / fly
            pc, (x0, y0) = self.pieces[k]
            if s >= 1:
                img.paste(pc, (x0, y0), pc)
                continue
            if s <= 0:
                continue
            e = 1 - (1 - s) ** 3
            ang = pl["rot"] * (1 - e)
            sc = 1.12 - 0.12 * e
            p2 = pc.resize((max(1, round(pc.width * sc)), max(1, round(pc.height * sc))), Image.BILINEAR)
            p2 = p2.rotate(ang, expand=True, resample=Image.BICUBIC)
            cx = x0 + pc.width / 2 + pl["dx"] * (1 - e)
            cy = y0 + pc.height / 2 + pl["dy"] * (1 - e)
            flying.append((p2, (round(cx - p2.width / 2), round(cy - p2.height / 2))))
        return img, flying
