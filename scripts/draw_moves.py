#!/usr/bin/env python3
"""Original vector exercise loops used when no exact licensed asset exists.

Every frame is drawn locally with Pillow, so the resulting GIF/PNG data URIs are
original project assets (MIT, same as the repository code). Nothing is fetched.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 240, 180
S = 3
BG = "#fbfaf6"
INK = "#191a17"
ACCENT = "#963a1c"
MUTED = "#666a61"
LINE = "#ded8cc"

FONT_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FONT_BOLD_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def font(size: int, bold: bool = False):
    key = (size, bold)
    if key not in _FONT_CACHE:
        path = FONT_BOLD_PATH if bold else FONT_PATH
        try:
            _FONT_CACHE[key] = ImageFont.truetype(str(path), size * S)
        except OSError:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (W * S, H * S), BG)
    draw = ImageDraw.Draw(image)
    return image, draw


def finish(image: Image.Image) -> Image.Image:
    return image.resize((W, H), Image.Resampling.LANCZOS)


def pxy(point: tuple[float, float]) -> tuple[float, float]:
    return point[0] * S, point[1] * S


def line(draw, points, color=INK, width=2) -> None:
    pts = [pxy(p) for p in points]
    draw.line(pts, fill=color, width=max(1, int(width * S)), joint="curve")


def circle(draw, center, radius, fill=BG, outline=INK, width=2) -> None:
    cx, cy = center
    box = (pxy((cx - radius, cy - radius)), pxy((cx + radius, cy + radius)))
    draw.ellipse(box, fill=fill, outline=outline, width=max(1, int(width * S)))


def dot(draw, center, radius=2.5, fill=ACCENT) -> None:
    circle(draw, center, radius, fill=fill, outline=fill, width=1)


def label(draw, xy, text, size=10, color=ACCENT, bold=True) -> None:
    draw.text(pxy(xy), text, font=font(size, bold), fill=color, anchor="la")


def ground(draw, y=155, x0=18, x1=222) -> None:
    line(draw, [(x0, y), (x1, y)], color=LINE, width=1)


def curve(draw, start, control, end, color=INK, width=2, steps=18) -> None:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u * u * start[0] + 2 * u * t * control[0] + t * t * end[0]
        y = u * u * start[1] + 2 * u * t * control[1] + t * t * end[1]
        pts.append((x, y))
    line(draw, pts, color=color, width=width)


def head(draw, center, radius=9) -> None:
    circle(draw, center, radius, fill=BG, outline=INK, width=2)


def torso(draw, a, b, color=INK) -> None:
    line(draw, [a, b], color=color, width=3)


def pushup_body(draw, dip: float, tempo: str | None = None, pyramid: bool = False) -> None:
    ground(draw)
    shoulder = (96, 80 + dip * 22)
    hip = (150, 92 + dip * 9)
    ankle = (206, 142)
    elbow = (100, 116 + dip * 12)
    hand = (92, 151)
    knee = (180, 122)
    head(draw, (80, 79 + dip * 20), 9)
    torso(draw, shoulder, hip)
    line(draw, [hip, knee, ankle], width=3)
    line(draw, [shoulder, elbow, hand], color=ACCENT, width=3)
    dot(draw, shoulder, 2, INK)
    dot(draw, elbow, 2, ACCENT)
    if tempo:
        label(draw, (18, 18), tempo, 11)
    if pyramid:
        label(draw, (18, 18), "8  →  10  →  MAX−2", 10)
        for i, h in enumerate((10, 16, 22)):
            x = 22 + i * 26
            line(draw, [(x, 48), (x, 48 - h)], color=ACCENT, width=3)


def wall_body(draw, progress: float) -> None:
    ground(draw)
    line(draw, [(190, 20), (190, 155)], color=LINE, width=2)
    hand_y = 98 - progress * 38
    foot_y = 150 - progress * 26
    shoulder = (156, hand_y + 8)
    hip = (132, foot_y - 16)
    head(draw, (140, hand_y + 4), 9)
    torso(draw, shoulder, hip)
    line(draw, [shoulder, (182, hand_y)], color=ACCENT, width=3)
    line(draw, [hip, (118, foot_y)], color=ACCENT, width=3)
    line(draw, [(118, foot_y), (100, 155)], color=INK, width=3)
    label(draw, (18, 18), "SLIDE → WALK", 11)


def prone_body(draw, arms, note: str) -> None:
    ground(draw, 158)
    head(draw, (120, 32), 9)
    torso(draw, (120, 44), (120, 122))
    line(draw, [(120, 122), (108, 156)], width=3)
    line(draw, [(120, 122), (132, 156)], width=3)
    for a, b in arms:
        line(draw, [a, b], color=ACCENT, width=3)
        dot(draw, b, 3, ACCENT)
    label(draw, (16, 18), note, 11)


def quadruped(draw, lifted="none", note="", arched=None) -> None:
    ground(draw)
    hand_l = (78, 150)
    hand_r = (100, 150)
    knee_l = (138, 150)
    knee_r = (158, 150)
    shoulder = (104, 100)
    hip = (150, 100)
    if arched is not None:
        shoulder = (104, 100 - arched * 6)
        hip = (150, 100 - arched * 6)
        curve(draw, shoulder, (128, 100 + arched * 28), hip, color=INK, width=3)
    else:
        torso(draw, shoulder, hip)
    head(draw, (84, 96), 9)
    if lifted == "right":
        line(draw, [shoulder, (64, 118), (44, 112)], color=ACCENT, width=3)
        line(draw, [hip, (176, 112), (196, 96)], color=ACCENT, width=3)
        line(draw, [shoulder, hand_r], width=2)
        line(draw, [hip, knee_l], width=2)
    elif lifted == "left":
        line(draw, [shoulder, hand_l], width=2)
        line(draw, [hip, knee_r], width=2)
        line(draw, [shoulder, (66, 112), (46, 96)], color=ACCENT, width=3)
        line(draw, [hip, (174, 114), (194, 108)], color=ACCENT, width=3)
    else:
        line(draw, [shoulder, hand_l], width=2)
        line(draw, [shoulder, hand_r], width=2)
        line(draw, [hip, knee_l], width=2)
        line(draw, [hip, knee_r], width=2)
    if note:
        label(draw, (16, 18), note, 11)


def front_person(draw, arm_angle=None, hip_shift=0.0, note="") -> None:
    ground(draw)
    head(draw, (120, 38), 9)
    torso(draw, (120, 50), (120 + hip_shift * 8, 112))
    line(draw, [(120 + hip_shift * 8, 112), (92, 152)], width=3)
    line(draw, [(120 + hip_shift * 8, 112), (148, 152)], width=3)
    if arm_angle is not None:
        shoulder = (120, 58)
        rad = math.radians(arm_angle)
        end = (shoulder[0] + math.cos(rad) * 42, shoulder[1] + math.sin(rad) * 42)
        line(draw, [shoulder, end], color=ACCENT, width=3)
        dot(draw, end, 3, ACCENT)
        for off in (0, 90, 180, 270):
            r = math.radians(off)
            x = shoulder[0] + math.cos(r) * 42
            y = shoulder[1] + math.sin(r) * 42
            dot(draw, (x, y), 1.4, LINE)
    if note:
        label(draw, (16, 18), note, 11)


def frames_from(values, fn) -> list[Image.Image]:
    out = []
    for value in values:
        image, draw = canvas()
        fn(value, draw)
        out.append(finish(image))
    return out


def _slow(values, draw):
    dip = [0.0, 1.0, 1.0, 0.0][values]
    tempo = ["TURUN 4s", "TAHAN 1s", "TAHAN 1s", "NAIK 1s"][values]
    pushup_body(draw, dip, tempo)


def _pyramid(values, draw):
    pushup_body(draw, [0.2, 0.6, 1.0, 0.4][values], pyramid=True)


def _wall(values, draw):
    wall_body(draw, [0.0, 0.4, 0.8, 1.0][values])


def _ytw(values, draw):
    sets = [
        ([[(120, 52), (84, 20)], [(120, 52), (156, 20)]], "Y"),
        ([[(120, 52), (52, 52)], [(120, 52), (188, 52)]], "T"),
        ([[(120, 52), (84, 80)], [(84, 80), (64, 48)]], "W"),
        ([[(120, 52), (156, 80)], [(156, 80), (176, 48)]], "W"),
    ]
    arms, note = sets[values]
    prone_body(draw, arms, note)


def _prone_y(values, draw):
    lift = [0, 4, 6, 2][values]
    prone_body(draw, [
        ((120, 52), (84, 20 - lift)),
        ((120, 52), (156, 20 - lift)),
    ], "Y RAISE")


def _snow(values, draw):
    spread = [0.0, 0.55, 1.0, 0.55][values]
    left = (54 + spread * 30, 106 - spread * 86)
    right = (186 - spread * 30, 106 - spread * 86)
    prone_body(draw, [
        ((120, 52), (84, 82)),
        ((84, 82), left),
        ((120, 52), (156, 82)),
        ((156, 82), right),
    ], "SNOW ANGEL")


def _bird(values, draw):
    states = [("right", "KANAN"), ("none", ""), ("left", "KIRI"), ("none", "")]
    lifted, note = states[values]
    quadruped(draw, lifted=lifted, note=note)


def _catcow(values, draw):
    arch = [1, 0, -1, 0][values]
    quadruped(draw, arched=arch, note=["CAT", "", "COW", ""][values])


def _child(values, draw):
    ground(draw)
    breathe = [0, 2, 3, 1][values]
    head(draw, (78, 112 + breathe), 9)
    torso(draw, (92, 100 + breathe), (148, 108))
    line(draw, [(148, 108), (168, 148)], width=3)
    line(draw, [(168, 148), (204, 148)], width=3)
    line(draw, [(92, 104 + breathe), (46, 148)], color=ACCENT, width=3)
    label(draw, (16, 18), "CHILD POSE", 11)


def _arm(values, draw):
    front_person(draw, arm_angle=[210, 300, 30, 120][values], note="ARM CIRCLE")


def _hip(values, draw):
    front_person(draw, hip_shift=[0, 1, 0, -1][values], note="HIP CIRCLE")


def _table(values, draw):
    ground(draw)
    line(draw, [(36, 58), (206, 58)], color=LINE, width=3)
    line(draw, [(46, 58), (46, 150)], color=LINE, width=2)
    line(draw, [(196, 58), (196, 150)], color=LINE, width=2)
    pull = [0, 7, 12, 4][values]
    shoulder = (94, 92 - pull)
    hip = (146, 108 - pull // 2)
    head(draw, (76, 86 - pull), 9)
    torso(draw, shoulder, hip)
    line(draw, [hip, (196, 142)], width=3)
    line(draw, [shoulder, (58, 64)], color=ACCENT, width=3)
    label(draw, (16, 18), "TABLE ROW", 11)


def _plank(values, draw):
    ground(draw)
    dip = [0, 2, 0, 1][values]
    elbow = (74, 148)
    shoulder = (94, 104 - dip)
    hip = (150, 106 - dip)
    heel = (208, 140)
    head(draw, (76, 102 - dip), 9)
    torso(draw, shoulder, hip)
    line(draw, [hip, heel], width=3)
    line(draw, [shoulder, elbow], color=ACCENT, width=3)
    label(draw, (16, 18), "PLANK", 11)


def _plank_tap(values, draw):
    ground(draw)
    shoulder = (100, 104)
    hip = (158, 106)
    head(draw, (82, 102), 9)
    torso(draw, shoulder, hip)
    line(draw, [hip, (214, 142)], width=3)
    line(draw, [shoulder, (80, 148)], width=3)
    ends = [(126, 92), (118, 78), (108, 112), (118, 78)]
    end = ends[values]
    line(draw, [shoulder, (114, 82), end], color=ACCENT, width=3)
    dot(draw, end, 3, ACCENT)
    label(draw, (16, 18), "SHOULDER TAP", 10)


def _hollow(values, draw):
    ground(draw, 160)
    rock = [0, 2, 0, -2][values]
    head(draw, (62, 112 + rock), 9)
    torso(draw, (74, 116 + rock), (126, 120))
    line(draw, [(126, 120), (176, 88 + rock)], width=3)
    line(draw, [(74, 112 + rock), (38, 88 + rock)], color=ACCENT, width=3)
    label(draw, (16, 18), "HOLLOW HOLD", 11)


def _squat(values, draw):
    ground(draw)
    depth = [0.0, 0.55, 1.0, 0.25][values]
    hip = (120, 82 + depth * 34)
    knee = (120, 106 + depth * 18)
    head(draw, (120, 52 + depth * 28), 9)
    torso(draw, (120, 64 + depth * 26), hip)
    line(draw, [(hip), (92, knee[1])], width=3)
    line(draw, [(hip), (148, knee[1])], width=3)
    line(draw, [(92, knee[1]), (96, 152)], width=3)
    line(draw, [(148, knee[1]), (144, 152)], width=3)
    line(draw, [(120, 70 + depth * 20), (164, 82 + depth * 12)], color=ACCENT, width=3)
    label(draw, (14, 16), "3s ↓ · 1s · 1s ↑", 10)


def _rdl(values, draw):
    ground(draw)
    hinge = [0.0, 0.5, 1.0, 0.4][values]
    shoulder = (104 + hinge * 12, 86 + hinge * 26)
    hip = (146, 100)
    head(draw, (88 + hinge * 18, 82 + hinge * 24), 9)
    torso(draw, shoulder, hip)
    line(draw, [hip, (150, 152)], color=ACCENT, width=3)
    line(draw, [hip, (176, 104 + hinge * 26)], width=3)
    line(draw, [shoulder, (96 + hinge * 16, 130 + hinge * 16)], color=ACCENT, width=3)
    label(draw, (14, 18), "TANPA BEBAN", 10)


def _hip_flexor(values, draw):
    ground(draw)
    push = [0, 5, 9, 3][values]
    head(draw, (116, 52), 9)
    torso(draw, (118, 64), (128 + push, 106))
    line(draw, [(128 + push, 106), (118, 148)], width=3)
    line(draw, [(118, 148), (78, 148)], width=3)
    line(draw, [(128 + push, 106), (168, 148)], color=ACCENT, width=3)
    line(draw, [(168, 148), (206, 148)], color=ACCENT, width=3)
    line(draw, [(118, 68), (92, 38)], color=ACCENT, width=2)
    label(draw, (16, 18), "HIP FLEXOR", 11)


DRAWERS = {
    "slow": _slow,
    "pyramid": _pyramid,
    "wall": _wall,
    "ytw": _ytw,
    "prone-y": _prone_y,
    "snow": _snow,
    "bird": _bird,
    "catcow": _catcow,
    "child": _child,
    "arm": _arm,
    "hip": _hip,
    "table": _table,
    "plank": _plank,
    "tap": _plank_tap,
    "hollow": _hollow,
    "squat": _squat,
    "rdl": _rdl,
    "flexor": _hip_flexor,
}

_CACHE: dict[str, list[Image.Image]] = {}


def custom_frames(name: str) -> list[Image.Image]:
    if name not in _CACHE:
        drawer = DRAWERS[name]
        _CACHE[name] = frames_from(range(4), drawer)
    return _CACHE[name]
