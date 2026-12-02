"""PuzzleVybe renderer: 3-slide Instagram carousel (1080x1350) + 9:16 video per puzzle.

Usage: python3 render_pv.py content.json out
Reuses drawing helpers from the ApexLit render.py (set RENDER_PY_DIR or keep it next to this file).
"""
import json, os, subprocess, sys
sys.path.insert(0, os.environ.get("RENDER_PY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apexlit")))
from render import hexc, wrap, text_block, tracked, shadowed, ease, audio_args  # noqa: E402
from PIL import Image, ImageDraw, ImageFont
from jigsaw import Jigsaw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
F = "/usr/share/fonts/truetype/google-fonts"
FPS = 30
# Brand colours sampled from the PuzzleVybe shop banner.
T = {"bg": "#0e2530", "panel": "#127a73", "fg": "#ffffff", "accent": "#ffc93c", "pink": "#ef3b6e",
     "teal": "#1fb3a6", "mat": "#fbf8f2"}

T_PANEL, T_TEAL = T["panel"], T["teal"]


def pf(kind, size):
    return ImageFont.truetype(f"{F}/Poppins-{kind}.ttf", size)


def load(path):
    return Image.open(os.path.join(HERE, path)).convert("RGB")


def square_photo(path, size, art=None):
    """A size x size photo. Square photos are used as is; anything else (or a missing photo,
    which falls back to the art) is shown framed on the brand background so nothing is
    stretched or cut off."""
    im = load(path) if path else art
    if abs(im.width / im.height - 1) < 0.06:
        return im.resize((size, size), Image.LANCZOS)
    c = Image.new("RGBA", (size, size), hexc(T["panel"]))
    fr = framed(im, round(size * 0.86))
    if fr.height > size * 0.9:
        fr = fr.resize((round(fr.width * size * 0.9 / fr.height), round(size * 0.9)), Image.LANCZOS)
    c.alpha_composite(fr.convert("RGBA"), ((size - fr.width) // 2, (size - fr.height) // 2))
    return c.convert("RGB")


def fit_w(im, w):
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def framed(art, w, mat=26, edge=6):
    """Artwork in a thin dark frame with a cream mat, like a finished, framed puzzle."""
    a = fit_w(art, w - 2 * (mat + edge))
    fr = Image.new("RGBA", (w, a.height + 2 * (mat + edge)), hexc("#1b1b1f"))
    ImageDraw.Draw(fr).rectangle([edge, edge, fr.width - edge - 1, fr.height - edge - 1], fill=hexc(T["mat"]))
    fr.paste(a, (edge + mat, edge + mat))
    return fr


def stripes(d, W, y=0, h=14):
    for i, c in enumerate([T["teal"], T["pink"], T["accent"]]):
        d.rectangle([i * W // 3, y, (i + 1) * W // 3, y + h], fill=hexc(c))


def pill(d, x, y, text, fnt, bgc, fgc, pad=(28, 14), align="left", width=0):
    tw = d.textlength(text, font=fnt)
    w, h = tw + 2 * pad[0], fnt.size + 2 * pad[1] + 4
    if align == "center":
        x = x + (width - w) / 2
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=bgc)
    d.text((x + pad[0], y + pad[1] - 2), text, font=fnt, fill=fgc)
    return x, y, x + w, y + h


def wordmark(d, x, y, size, color, align="left", width=0, text="PuzzleVybe"):
    f = pf("Bold", size)
    t = text
    if align == "center":
        x = x + (width - d.textlength(t, font=f)) / 2
    d.text((x, y), t, font=f, fill=color)


# ---------------- carousel ----------------
def slide1(p, sale, out):
    W, H, M = 1080, 1350, 72
    c = Image.new("RGBA", (W, H), hexc(T["bg"]))
    d = ImageDraw.Draw(c)
    stripes(d, W)
    tracked(d, (M, 70), p["imprint_label"], pf("Medium", 26), hexc(T["teal"]), track=4)
    site = p.get("site_label", "PUZZLEVYBE.COM")
    sf = pf("Bold", 26)
    tracked(d, (W - M - d.textlength(site, font=sf) - 4 * len(site), 70), site, sf, hexc(T["accent"]), track=4)
    if p["type"] == "problem_solution":
        y = text_block(d, (M, 112), p["feed_problem"], pf("Bold", 62), hexc(T["fg"]), W - 2 * M, spacing=1.15)
        d.rectangle([M, y + 22, M + 40, y + 27], fill=hexc(T["accent"]))
        y = text_block(d, (M + 58, y + 2), p["feed_answer"], pf("Medium", 34), hexc(T["accent"]), W - 2 * M - 58,
                       spacing=1.3)
    else:
        y = text_block(d, (M, 112), p["feed_hook"], pf("Bold", 62), hexc(T["fg"]), W - 2 * M, spacing=1.15)
    fr = framed(load(p["art"]), W - 2 * M + 20)
    fy = int(y + max(44, (H - 160 - y - fr.height) / 2))
    d.rectangle([0, fy + fr.height * 0.45, W, H], fill=hexc(T["panel"]))
    shadowed(c, fr, ((W - fr.width) // 2, fy), radius=26)
    by = H - 118
    pill(d, M, by, sale["label"], pf("Bold", 28), hexc(T["pink"]), hexc("#ffffff"))
    f2, f3 = pf("Bold", 36), pf("Regular", 26)
    was = p.get("price_was", "")
    price = p.get("price", "")
    px = W - M - d.textlength(price, font=f2)
    d.text((px, by + 2), price, font=f2, fill=hexc(T["fg"]))
    free = p.get("free_shipping", "FREE SHIPPING" in sale.get("label", "").upper())
    sub = "  ·  ".join(x for x in [f"was {was}" if was else "", "free shipping" if free else ""] if x)
    d.text((W - M - d.textlength(sub, font=f3), by + 48), sub, font=f3, fill=hexc(T["fg"]))
    c.convert("RGB").save(out, quality=92)


def photo_slide(photo, caption, sub, out, site="PUZZLEVYBE.COM", art=None):
    W, H = 1080, 1350
    c = Image.new("RGBA", (W, H), hexc(T["bg"]))
    ph = square_photo(photo, W, art)
    c.paste(ph, (0, 0))
    d = ImageDraw.Draw(c)
    stripes(d, W, y=W, h=10)
    text_block(d, (72, W + 50), caption, pf("Bold", 44), hexc(T["fg"]), W - 144, spacing=1.2)
    tracked(d, (72, H - 70), sub, pf("Medium", 24), hexc(T["accent"]), track=4)
    sf = pf("Bold", 24)
    tracked(d, (W - 72 - d.textlength(site, font=sf) - 4 * len(site), H - 70), site, sf, hexc(T["fg"]), track=4)
    c.convert("RGB").save(out, quality=92)


# ---------------- video ----------------
def video(p, sale, out):
    W, H = 1080, 1920
    v = p["video_frames"]
    bg, fg, acc = hexc(T["bg"]), hexc(T["fg"]), hexc(T["accent"])
    art = load(p["art"])
    hands = square_photo(p.get("hands") or p.get("table"), W, art)
    fr_big = framed(art, 1000)
    fr_small = framed(art, 860)

    def base():
        im = Image.new("RGBA", (W, H), bg)
        d = ImageDraw.Draw(im)
        stripes(d, W, h=16)
        return im, d

    def big_text(text, sub=None, label=True):
        def seg(s):
            im, d = base()
            a = ease(s / 0.5)
            dy = int(30 * (1 - a))
            if label:
                tracked(d, (0, 500), p["imprint_label"], pf("Medium", 32), hexc(T["teal"])[:3] + (int(255 * a),),
                        track=6, align="center", width=W)
            y = text_block(d, (80, 640 + dy), text, pf("Bold", 104), fg[:3] + (int(255 * a),), W - 160,
                           align="center", spacing=1.1)
            if sub:
                a2 = ease((s - 0.5) / 0.5)
                text_block(d, (110, y + 50), sub, pf("Regular", 46), acc[:3] + (int(255 * a2),), W - 220,
                           align="center", spacing=1.3)
            return im
        return seg

    def seg_why(s):
        im, d = base()
        a = ease(s / 0.5)
        d.rectangle([W // 2 - 40, 700, W // 2 + 40, 707], fill=hexc(T["pink"])[:3] + (int(255 * a),))
        text_block(d, (100, 780), v["why"], pf("Bold", 76), acc[:3] + (int(255 * a),), W - 200,
                   align="center", spacing=1.2)
        return im

    def seg_hands(s, dur):
        im, d = base()
        z = 1.0 + 0.10 * (s / dur)
        ph = hands.resize((round(W * z), round(W * z)), Image.BILINEAR)
        off = (ph.width - W) // 2
        im.paste(ph.crop((off, off, off + W, off + W)), (0, 420))
        label = v.get("answer_label", "PIECE BY PIECE")
        tracked(d, (0, 230), label, pf("Bold", 40), acc, track=8, align="center", width=W)
        text_block(d, (60, 290), p["title"], pf("Bold", 70), fg, W - 120, align="center")
        return im

    def seg_art(s):
        im, d = base()
        d.rectangle([0, 0, W, 760], fill=hexc(T["panel"]))
        z = 1.0 + 0.04 * min(1, s / 3.2)
        fr = fr_big.resize((round(fr_big.width * z), round(fr_big.height * z)), Image.BILINEAR)
        shadowed(im, fr, ((W - fr.width) // 2, 200), radius=30)
        y = 200 + fr_big.height + 120
        for i, pt in enumerate(v["points"]):
            a = ease((s - 0.3 - i * 0.5) / 0.45)
            dx = int(60 * (1 - a))
            col = [T["teal"], T["pink"], T["accent"]][i % 3]
            d.rounded_rectangle([110 + dx, y + 20, 134 + dx, y + 44], 6, fill=hexc(col)[:3] + (int(255 * a),))
            d.text((165 + dx, y - 4), pt, font=pf("Medium", 60), fill=fg[:3] + (int(255 * a),))
            y += 130
        return im

    def seg_cta(s):
        im, d = base()
        a = ease(s / 0.5)
        d.rectangle([0, 0, W, 700], fill=hexc(T["panel"]))
        shadowed(im, fr_small, ((W - fr_small.width) // 2, 180), radius=26)
        y = 180 + fr_small.height + 70
        text_block(d, (80, y), v["cta"], pf("Bold", 72), fg[:3] + (int(255 * a),), W - 160, align="center")
        y += 110
        if p.get("price"):
            pf2, pf3 = pf("Bold", 60), pf("Regular", 40)
            was = f"  was {p['price_was']}" if p.get("price_was") else ""
            tw = d.textlength(p["price"], font=pf2) + d.textlength(was, font=pf3)
            x0 = (W - tw) / 2
            d.text((x0, y - 6), p["price"], font=pf2, fill=acc[:3] + (int(255 * a),))
            if was:
                xw = x0 + d.textlength(p["price"], font=pf2)
                d.text((xw, y + 12), was, font=pf3, fill=fg[:3] + (int(200 * a),))
                sx = xw + d.textlength("  was ", font=pf3)
                d.line([sx, y + 38, xw + d.textlength(was, font=pf3), y + 38], fill=fg[:3] + (int(200 * a),), width=3)
            y += 100
        pill(d, 0, y, sale["label"], pf("Bold", 40), hexc(T["pink"])[:3] + (int(255 * a),),
             (255, 255, 255, int(255 * a)), align="center", width=W)
        y += 120
        pill(d, 0, y, p.get("cta_button", "Link in bio"), pf("Bold", 44), acc[:3] + (int(255 * a),), bg[:3] + (int(255 * a),),
             pad=(44, 18), align="center", width=W)
        wordmark(d, 0, y + 150, 46, fg[:3] + (int(255 * a),), align="center", width=W,
                 text=p.get("site_label_video", "puzzlevybe.com"))
        return im

    # Product-first opening: the framed puzzle art is on screen from frame 0 with the hook above it.
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    of, sf = pf("Bold", 88), pf("Regular", 44)
    TOP = 210

    def text_h(text, sub=None):
        h = len(wrap(d0, text, of, W - 140)) * int(of.size * 1.1)
        if sub:
            h += 34 + len(wrap(d0, sub, sf, W - 220)) * int(sf.size * 1.3)
        return h

    if p["type"] == "problem_solution":
        texts = [(v["problem"], None), (v["why"], None)]
    else:
        texts = [(v["hook"], v.get("hook_sub"))]
    art_top = TOP + 56 + max(text_h(a, b) for a, b in texts) + 60
    fr_open = framed(art, 1040)
    if art_top + fr_open.height > 1560:
        fr_open = framed(art, max(700, round(1040 * (1560 - art_top) / fr_open.height)))
    art_top += max(0, (1560 - art_top - fr_open.height) // 2 - 40)
    OPEN_TOTAL = 3.6 if len(texts) == 1 else 5.4
    # The opener finishes the puzzle on screen: most pieces are in from frame 0 (the art reads at
    # once), and the rest fly up from the table and snap into place.
    INSET = 32  # framed(): mat 26 + edge 6
    js = Jigsaw(fit_w(art, fr_open.width - 2 * INSET), missing=0.34)
    fr_blank = fr_open.copy()
    J0, J1 = 0.15, OPEN_TOTAL - 0.45

    def seg_open(text, sub, t_off):
        def seg(s):
            im, d = base()
            T = t_off + s
            d.rectangle([0, art_top + int(fr_open.height * 0.45), W, H], fill=hexc(T_PANEL))
            board, flying = js.board(T, J0, J1)
            fr = fr_blank.copy()
            fr.paste(board, (INSET, INSET))
            # small settle when the last piece lands
            k = (T - J1) / 0.35
            z = 1.0 + (0.025 * (1 - abs(2 * k - 1)) if 0 <= k <= 1 else 0)
            if z != 1.0:
                fr = fr.resize((round(fr.width * z), round(fr.height * z)), Image.BILINEAR)
            fx, fy = (W - fr.width) // 2, art_top - (fr.height - fr_open.height) // 2
            shadowed(im, fr, (fx, fy), radius=30)
            for pc, (px, py) in flying:
                sh = Image.new("RGBA", pc.size, (0, 0, 0, 0))
                sh.putalpha(pc.getchannel("A").point(lambda a: a * 0.45))
                im.alpha_composite(sh, (fx + INSET + px + 8, fy + INSET + py + 14))
                im.alpha_composite(pc, (fx + INSET + px, fy + INSET + py))
            d = ImageDraw.Draw(im)
            tracked(d, (0, TOP), p["imprint_label"], pf("Medium", 30), hexc(T_TEAL), track=6, align="center",
                    width=W)
            y = text_block(d, (70, TOP + 56), text, of, fg, W - 140, align="center", spacing=1.1)
            if sub:
                text_block(d, (110, y + 34), sub, sf, acc, W - 220, align="center", spacing=1.3)
            return im
        return seg

    if p["type"] == "problem_solution":
        segs = [(3.2, seg_open(v["problem"], None, 0.0)), (2.2, seg_open(v["why"], None, 3.2)),
                (3.0, lambda s: seg_hands(s, 3.0)), (3.0, seg_art), (3.0, seg_cta)]
    else:
        segs = [(OPEN_TOTAL, seg_open(v["hook"], v.get("hook_sub"), 0.0)), (3.0, lambda s: seg_hands(s, 3.0)),
                (3.0, seg_art), (3.0, seg_cta)]
    XF = 0.4
    starts, t0 = [], 0.0
    for dur, _ in segs:
        starts.append(t0)
        t0 += dur
    a_in, a_out = audio_args(p, t0)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-"] + a_in + a_out + ["-shortest",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(int(t0 * FPS)):
        tt = f / FPS
        i = max(k for k, st in enumerate(starts) if st <= tt)
        frame = segs[i][1](tt - starts[i])
        if i + 1 < len(segs) and tt > starts[i + 1] - XF:
            frame = Image.blend(frame, segs[i + 1][1](0), (tt - (starts[i + 1] - XF)) / XF)
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()


def render_post(p, sale, out_dir, with_video=True):
    slide1(p, sale, f"{out_dir}/{p['id']}-1.jpg")
    photo_slide(p.get("hands") or p.get("table"), p["slide2"], "PIECE BY PIECE", f"{out_dir}/{p['id']}-2.jpg",
                site=p.get("site_label", "PUZZLEVYBE.COM"), art=load(p["art"]))
    photo_slide(p.get("table"), p["slide3"], "FROM PUZZLE TO WALL ART", f"{out_dir}/{p['id']}-3.jpg",
                site=p.get("site_label", "PUZZLEVYBE.COM"), art=load(p["art"]))
    if with_video:
        video(p, sale, f"{out_dir}/{p['id']}-reel.mp4")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "content.json")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out")
    os.makedirs(out_dir, exist_ok=True)
    data = json.load(open(src))
    for p in data["posts"]:
        render_post(p, data["sale"], out_dir, with_video="--no-video" not in sys.argv)
        print("done", p["id"])
