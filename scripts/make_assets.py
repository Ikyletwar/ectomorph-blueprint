"""Generate the animated assets used by README.md.

Requires Pillow: python3 -m pip install pillow
Run from anywhere: python3 scripts/make_assets.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

DARK = (27, 29, 26)
DARK_2 = (36, 39, 34)
CREAM = (247, 245, 239)
MUTED = (155, 158, 149)
ACCENT = (233, 165, 121)
ACCENT_DEEP = (150, 58, 28)
SAGE = (122, 164, 132)
LINE = (59, 62, 56)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_ITALIC = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ease(t):
    return t * t * (3 - 2 * t)


def save_gif(frames, path, duration=70):
    quantized = [f.quantize(colors=128) for f in frames]
    quantized[0].save(
        path,
        save_all=True,
        append_images=quantized[1:],
        duration=duration,
        loop=0,
        optimize=True,
        disposal=2,
    )


def hero_frames():
    w, h = 720, 210
    n = 40
    frames = []
    f_title = font(SERIF, 54)
    f_sub = font(SERIF_ITALIC, 30)
    f_small = font(SANS_BOLD, 13)
    f_tiny = font(SANS, 12)

    for i in range(n):
        t = i / n
        img = Image.new("RGB", (w, h), DARK)
        d = ImageDraw.Draw(img)

        # Grid + moving scan line.
        for x in range(24, w, 36):
            d.line([(x, 18), (x, h - 18)], fill=LINE, width=1)
        for y in range(24, h, 36):
            d.line([(24, y), (w - 24, y)], fill=LINE, width=1)
        sx = int(-120 + ease(t) * (w + 240))
        d.line([(sx, 12), (sx - 60, h - 12)], fill=(62, 52, 43), width=2)

        d.text((34, 20), "PROGRESS > PERFECTION  /  BODYWEIGHT ONLY", font=f_small, fill=MUTED)

        # Title with a slow accent pulse.
        glow = 0.5 + 0.5 * __import__("math").sin(t * __import__("math").tau)
        d.text((32, 46), "ECTOMORPH", font=f_title, fill=CREAM)
        d.text((34, 108), "blueprint", font=f_sub, fill=lerp(ACCENT_DEEP, ACCENT, glow))
        d.text((332, 122), "5 HARI  ·  <30 MENIT  ·  4 MINGGU", font=f_small, fill=MUTED)

        # Rotating ring on the right.
        cx, cy, r = 638, 92, 40
        d.arc([cx - r, cy - r, cx + r, cy + r], start=0, end=360, fill=LINE, width=4)
        a = (t * 360) % 360
        d.arc([cx - r, cy - r, cx + r, cy + r], start=a, end=a + 110, fill=ACCENT, width=4)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=CREAM)
        d.text((cx - 16, cy + 48), "RIR 2–3", font=f_tiny, fill=MUTED)

        # Loading bar: fills, then resets on loop.
        bx0, by0, bx1, by1 = 34, 174, 686, 190
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=8, outline=LINE, width=2)
        fill_w = int((bx1 - bx0 - 8) * ease(min(t * 1.05, 1.0)))
        if fill_w > 4:
            d.rounded_rectangle([bx0 + 4, by0 + 4, bx0 + 4 + fill_w, by1 - 4], radius=5, fill=ACCENT_DEEP)
        dot_x = bx0 + 4 + fill_w
        d.ellipse([dot_x - 5, by0 - 1, dot_x + 5, by1 + 1], fill=ACCENT)

        frames.append(img)
    return frames


def week_frames():
    w, h = 660, 168
    n = 32
    frames = []
    f_head = font(SANS_BOLD, 16)
    f_num = font(SERIF, 34)
    f_label = font(SANS, 13)
    labels = ["FONDASI", "TAMBAH REP", "TEMPO", "DELOAD"]
    colors = [ACCENT_DEEP, ACCENT, SAGE, MUTED]

    for i in range(n):
        t = i / n
        img = Image.new("RGB", (w, h), DARK_2)
        d = ImageDraw.Draw(img)
        d.text((20, 12), "SIKLUS 4 MINGGU  ·  MINGGU 4 = PULIH, BUKAN MUNDUR", font=f_head, fill=CREAM)

        active = min(int(t * 4), 3)
        for c in range(4):
            x = 20 + c * 158
            y0, y1 = 46, 148
            d.rounded_rectangle([x, y0, x + 142, y1], radius=12, fill=DARK, outline=LINE, width=2)
            fill_t = max(0.0, min(1.0, (t * 4) - c))
            if c == 3:
                # Deload bar dips, then returns to a healthy level.
                level = 0.85 - 0.55 * __import__("math").sin(fill_t * __import__("math").pi)
            else:
                level = 0.18 + 0.72 * ease(fill_t)
            bar_w = int(126 * level)
            d.rounded_rectangle([x + 8, y1 - 22, x + 8 + max(bar_w, 4), y1 - 10], radius=5, fill=colors[c])
            d.text((x + 12, y0 + 12), "0%d" % (c + 1), font=f_num, fill=CREAM if c == active else MUTED)
            d.text((x + 12, y0 + 54), labels[c], font=f_label, fill=MUTED)
            if c == active:
                d.ellipse([x + 126, y0 + 10, x + 134, y0 + 18], fill=ACCENT)

        # Sweep indicator across the top.
        sx = int(20 + ease(t) * (w - 40))
        d.line([(sx, 38), (min(sx + 26, w - 20), 38)], fill=ACCENT, width=2)
        frames.append(img)
    return frames


if __name__ == "__main__":
    save_gif(hero_frames(), ASSETS / "hero-loop.gif", duration=75)
    save_gif(week_frames(), ASSETS / "week-cycle.gif", duration=85)
    for p in sorted(ASSETS.glob("*.gif")):
        print(f"{p.name}: {p.stat().st_size / 1024:.0f} KiB")
