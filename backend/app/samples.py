"""Generates crisp architectural office interior sketches for built-in presets."""

from __future__ import annotations

from base64 import b64encode
from io import BytesIO
from functools import lru_cache
from PIL import Image, ImageDraw

from .schemas import SamplePreset

WIDTH = 960
HEIGHT = 540
INK = (36, 40, 46)
SOFT_INK = (128, 134, 144)
FAINT_INK = (198, 202, 208)
BG = (250, 250, 248)


def _new_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    # Subtle architectural drafting grid
    for x in range(0, WIDTH, 48):
        draw.line([(x, 0), (x, HEIGHT)], fill=(242, 243, 240), width=1)
    for y in range(0, HEIGHT, 48):
        draw.line([(0, y), (WIDTH, y)], fill=(242, 243, 240), width=1)
    return img, draw


def _draw_plant(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    pw = int(26 * scale)
    ph = int(34 * scale)
    draw.polygon(
        [(cx - pw, cy), (cx + pw, cy), (cx + int(pw * 0.78), cy + ph), (cx - int(pw * 0.78), cy + ph)],
        outline=INK,
        fill=(242, 244, 240),
        width=2,
    )
    leaves = [
        (-28, -42), (-16, -64), (0, -72), (18, -62), (30, -40), (-34, -22), (34, -20)
    ]
    for lx, ly in leaves:
        ex = cx + int(lx * scale)
        ey = cy + int(ly * scale)
        draw.line([(cx, cy), (ex, ey)], fill=INK, width=2)
        draw.ellipse(
            [ex - int(11 * scale), ey - int(6 * scale), ex + int(11 * scale), ey + int(6 * scale)],
            outline=INK,
            fill=(246, 248, 245),
            width=2,
        )


def _draw_chair(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    w = int(22 * scale)
    h = int(42 * scale)
    # Backrest
    draw.rounded_rectangle(
        [cx - w, cy - h, cx + w, cy - int(6 * scale)],
        radius=int(6 * scale),
        outline=INK,
        fill=(245, 246, 244),
        width=2,
    )
    # Seat
    draw.polygon(
        [(cx - w - 4, cy), (cx + w + 4, cy), (cx + w, cy + 10), (cx - w, cy + 10)],
        outline=INK,
        fill=(238, 240, 238),
        width=2,
    )
    # Stem & base
    draw.line([(cx, cy + 10), (cx, cy + int(34 * scale))], fill=INK, width=2)
    draw.line([(cx - w, cy + int(38 * scale)), (cx + w, cy + int(38 * scale))], fill=INK, width=2)


def _draw_skyline(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int) -> None:
    buildings = [
        (0.06, 0.42, 0.12),
        (0.18, 0.25, 0.09),
        (0.28, 0.34, 0.11),
        (0.41, 0.18, 0.10),
        (0.54, 0.30, 0.12),
        (0.68, 0.22, 0.09),
        (0.79, 0.38, 0.13),
    ]
    w = x1 - x0
    h = y1 - y0
    horizon = y0 + int(h * 0.78)
    draw.line([(x0, horizon), (x1, horizon)], fill=SOFT_INK, width=1)
    for bx, bh, bw in buildings:
        rx0 = x0 + int(bx * w)
        rx1 = rx0 + int(bw * w)
        ry0 = horizon - int(bh * h)
        draw.rectangle([rx0, ry0, rx1, horizon], outline=SOFT_INK, width=1)


def _draw_room_shell(draw: ImageDraw.ImageDraw, vx: int = 500, vy: int = 245) -> None:
    # Back wall
    draw.rectangle([250, 125, 760, 330], outline=INK, width=2)
    # Perspective ceiling/wall/floor lines
    draw.line([(0, 10), (250, 125)], fill=INK, width=2)
    draw.line([(WIDTH, 20), (760, 125)], fill=INK, width=2)
    draw.line([(0, 495), (250, 330)], fill=INK, width=2)
    draw.line([(WIDTH, 490), (760, 330)], fill=INK, width=2)

    # Ceiling acoustic slats & linear light coves
    for t in [0.22, 0.48, 0.76]:
        lx0 = int(90 + t * 210)
        rx0 = int(860 - t * 140)
        y_top = int(28 + t * 88)
        draw.rectangle([lx0, y_top, rx0, y_top + 10], outline=INK, fill=(255, 255, 255), width=2)
    for sx in range(80, 900, 38):
        draw.line([(sx, 0), (250 + int((sx - 80) * 0.62), 125)], fill=FAINT_INK, width=1)

    # Panoramic back/right skyline window
    draw.rectangle([505, 148, 742, 285], outline=INK, width=2)
    for mx in [565, 625, 685]:
        draw.line([(mx, 148), (mx, 285)], fill=INK, width=2)
    draw.line([(505, 245), (742, 245)], fill=INK, width=1)
    _draw_skyline(draw, 507, 150, 740, 283)

    # Right perspective side window
    draw.polygon([(780, 118), (945, 58), (945, 360), (780, 322)], outline=INK, width=2)
    draw.line([(862, 88), (862, 341)], fill=INK, width=2)


def _sample_open_plan_studio() -> Image.Image:
    img, draw = _new_canvas()
    _draw_room_shell(draw)

    # Left glass-walled conference room
    draw.polygon([(38, 60), (242, 132), (242, 332), (38, 430)], outline=INK, fill=(246, 248, 250), width=3)
    for mx in [105, 174]:
        t = (mx - 38) / (242 - 38)
        draw.line([(mx, int(60 + t * 72)), (mx, int(430 - t * 98))], fill=INK, width=2)
    # Conference table inside glass room
    draw.polygon([(85, 315), (215, 288), (235, 305), (105, 338)], outline=SOFT_INK, width=2)

    # Central ergonomic workstation bench
    draw.polygon([(140, 355), (490, 295), (565, 322), (240, 405)], outline=INK, fill=(252, 252, 250), width=3)
    draw.polygon([(140, 355), (240, 405), (240, 470), (140, 415)], outline=INK, fill=(243, 244, 242), width=2)
    draw.polygon([(240, 405), (565, 322), (565, 362), (240, 470)], outline=INK, fill=(248, 248, 246), width=2)
    # Acoustic desk divider
    draw.polygon([(215, 330), (505, 278), (505, 305), (215, 358)], outline=INK, fill=(238, 240, 238), width=2)

    # Monitors along bench
    for mx, my, mw, mh in [(248, 286, 46, 36), (342, 272, 40, 32), (425, 260, 34, 28)]:
        draw.rectangle([mx, my, mx + mw, my + mh], outline=INK, fill=(240, 242, 244), width=2)
        draw.line([(mx + mw // 2, my + mh), (mx + mw // 2, my + mh + 12)], fill=INK, width=2)

    # Foreground and midground ergonomic chairs
    _draw_chair(draw, 305, 398, 1.12)
    _draw_chair(draw, 412, 368, 0.92)
    _draw_chair(draw, 495, 344, 0.76)

    # Lounge armchairs in rear-right collaboration corner
    for ax, ay in [(610, 310), (700, 310)]:
        draw.rounded_rectangle([ax - 22, ay - 22, ax + 22, ay + 14], radius=6, outline=INK, fill=(246, 246, 244), width=2)
    draw.ellipse([644, 308, 668, 320], outline=INK, width=2)

    # Perimeter potted office plants
    _draw_plant(draw, 54, 412, 1.25)
    _draw_plant(draw, 895, 392, 1.2)
    _draw_plant(draw, 770, 320, 0.72)

    return img


def _sample_executive_boardroom() -> Image.Image:
    img, draw = _new_canvas()
    _draw_room_shell(draw)

    # Fluted acoustic back wall panels
    for px in range(262, 495, 16):
        draw.line([(px, 130), (px, 326)], fill=SOFT_INK, width=1)
    # Wall-mounted presentation display
    draw.rectangle([300, 168, 462, 256], outline=INK, fill=(244, 246, 248), width=3)
    draw.rectangle([310, 178, 452, 246], outline=SOFT_INK, width=1)

    # Long perspective boardroom table
    draw.polygon([(255, 392), (435, 312), (615, 312), (765, 405)], outline=INK, fill=(252, 252, 250), width=3)
    draw.polygon([(255, 392), (765, 405), (765, 422), (255, 412)], outline=INK, fill=(238, 240, 238), width=2)
    # Table pedestal bases
    draw.rectangle([380, 412, 422, 470], outline=INK, width=2)
    draw.rectangle([590, 412, 632, 470], outline=INK, width=2)

    # Overhead sculptural linear pendant fixture
    draw.polygon([(350, 160), (620, 160), (665, 185), (305, 185)], outline=INK, fill=(255, 255, 255), width=2)
    draw.line([(390, 100), (390, 160)], fill=SOFT_INK, width=2)
    draw.line([(580, 100), (580, 160)], fill=SOFT_INK, width=2)

    # Chairs around boardroom table
    for cx, cy, sc in [(245, 382, 0.95), (320, 344, 0.82), (400, 318, 0.7), (645, 322, 0.72), (725, 355, 0.86), (785, 395, 1.0)]:
        _draw_chair(draw, cx, cy, sc)

    _draw_plant(draw, 95, 410, 1.2)
    _draw_plant(draw, 875, 408, 1.15)
    return img


def _sample_biophilic_lounge() -> Image.Image:
    img, draw = _new_canvas()
    _draw_room_shell(draw)

    # Living plant feature wall on left
    draw.polygon([(22, 48), (238, 130), (238, 330), (22, 435)], outline=INK, fill=(243, 246, 242), width=2)
    for row_y in range(120, 340, 48):
        for col_x in range(52, 220, 42):
            draw.ellipse([col_x - 14, row_y - 10, col_x + 14, row_y + 10], outline=SOFT_INK, width=1)

    # Curved collaborative sofa booth
    draw.arc([230, 290, 620, 440], start=175, end=365, fill=INK, width=3)
    draw.arc([250, 318, 600, 445], start=180, end=360, fill=INK, width=2)
    draw.line([(230, 365), (250, 385)], fill=INK, width=2)
    draw.line([(620, 365), (600, 385)], fill=INK, width=2)

    # Round coffee & collaboration tables
    draw.ellipse([365, 388, 495, 432], outline=INK, fill=(252, 252, 250), width=3)
    draw.line([(430, 432), (430, 476)], fill=INK, width=3)
    draw.ellipse([402, 472, 458, 484], outline=INK, width=2)

    # Side café table & stools on right
    draw.ellipse([660, 346, 755, 376], outline=INK, fill=(252, 252, 250), width=2)
    draw.line([(708, 376), (708, 430)], fill=INK, width=2)
    _draw_chair(draw, 648, 378, 0.78)
    _draw_chair(draw, 770, 382, 0.82)

    # Hanging ceiling planters
    for px, py in [(290, 118), (440, 108), (600, 118)]:
        draw.line([(px, 28), (px, py)], fill=SOFT_INK, width=1)
        draw.arc([px - 22, py, px + 22, py + 24], start=0, end=180, fill=INK, width=2)
        draw.ellipse([px - 24, py - 10, px + 24, py + 10], outline=INK, fill=(246, 248, 245), width=2)

    _draw_plant(draw, 85, 418, 1.3)
    _draw_plant(draw, 875, 405, 1.25)
    return img


def _sample_focus_pods_atrium() -> Image.Image:
    img, draw = _new_canvas()
    _draw_room_shell(draw)

    # Acoustic glass focus pods on right
    for idx, (x0, y0, x1, y1) in enumerate([(555, 198, 690, 355), (710, 178, 868, 388)]):
        draw.rounded_rectangle([x0, y0, x1, y1], radius=10, outline=INK, fill=(246, 248, 250), width=3)
        draw.rounded_rectangle([x0 + 16, y0 + 22, x1 - 16, y1 - 14], radius=6, outline=SOFT_INK, width=2)
        # Tiny desk inside pod
        mid_x = (x0 + x1) // 2
        draw.line([(x0 + 22, y1 - 55), (x1 - 22, y1 - 55)], fill=INK, width=2)
        _draw_chair(draw, mid_x, y1 - 45, 0.65 + idx * 0.1)

    # Left hot-desking communal table
    draw.polygon([(60, 395), (295, 305), (395, 325), (175, 445)], outline=INK, fill=(252, 252, 250), width=3)
    draw.polygon([(60, 395), (175, 445), (175, 488), (60, 435)], outline=INK, width=2)
    draw.rectangle([185, 292, 228, 324], outline=INK, fill=(242, 244, 246), width=2)
    draw.rectangle([258, 272, 295, 300], outline=INK, fill=(242, 244, 246), width=2)
    _draw_chair(draw, 290, 392, 0.96)
    _draw_chair(draw, 355, 356, 0.82)

    _draw_plant(draw, 470, 330, 0.88)
    _draw_plant(draw, 910, 412, 1.15)
    return img


def _image_to_data_url(img: Image.Image) -> str:
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


@lru_cache(maxsize=1)
def get_sample_presets() -> list[SamplePreset]:
    generators = [
        (
            "open-plan-studio",
            "Open-Plan Tech Studio",
            "Workstations & Glass Bays",
            "Perspective office floorplate with dual-monitor benching, glass conference room, and perimeter lounge.",
            "modern-oak-glass",
            "golden-hour",
            _sample_open_plan_studio,
        ),
        (
            "executive-boardroom",
            "Glass Executive Boardroom",
            "Corporate Presentation Suite",
            "Full-length corporate boardroom table, acoustic fluted wall, presentation display, and skyline glazing.",
            "executive-marble",
            "warm-evening",
            _sample_executive_boardroom,
        ),
        (
            "biophilic-lounge",
            "Biophilic Collaborative Lounge",
            "Wellness & Social Hub",
            "Curved acoustic booth seating, living green feature wall, hanging planters, and café huddle zone.",
            "biophilic-studio",
            "natural-daylight",
            _sample_biophilic_lounge,
        ),
        (
            "focus-pods-atrium",
            "Nordic Focus Pods & Atrium",
            "Hybrid Acoustic Pods",
            "Modular glass phone/focus pods paired with communal hot-desking tables under linear skylights.",
            "nordic-minimalist",
            "soft-studio",
            _sample_focus_pods_atrium,
        ),
    ]

    presets: list[SamplePreset] = []
    for sid, title, category, desc, style, lighting, fn in generators:
        img = fn()
        presets.append(
            SamplePreset(
                id=sid,
                title=title,
                category=category,
                description=desc,
                recommended_style=style,
                recommended_lighting=lighting,
                sketch_data_url=_image_to_data_url(img),
            )
        )
    return presets
