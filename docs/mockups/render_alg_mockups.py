#!/usr/bin/env python3
"""Render audit diagrams on the real CRT backgrounds at their skin frame sizes."""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from gen_ui_assets import VFD_AMBER, VFD_MINT, build_page1, build_page2, load_font

SCALE = 3
MINT = VFD_MINT
CORAL = (255, 123, 102, 255)
AMBER = VFD_AMBER
GLASS = (11, 32, 30, 255)
INK = (39, 17, 16, 255)


def render_frame(algorithm, frame, mini=False):
    width, height = frame.size
    overlay = Image.new("RGBA", (width * SCALE, height * SCALE))
    draw = ImageDraw.Draw(overlay)
    node_w, node_h = (24, 12) if mini else (36, 20)
    out_x = width - (23 if mini else 25)

    def xy(point):
        return tuple(round(value * SCALE) for value in point)

    def rectangle(box, radius, fill, outline=None):
        draw.rounded_rectangle(xy(box), radius=radius * SCALE, fill=fill,
                               outline=outline, width=round(1.25 * SCALE))

    def label(point, text, size, color, anchor="mm"):
        draw.text(xy(point), text, font=load_font(size * SCALE), fill=color, anchor=anchor)

    def trace(points, color, arrow=False):
        draw.line([xy(p) for p in points], fill=color, width=round((1.4 if mini else 1.8) * SCALE), joint="curve")
        if not arrow:
            return
        x, y = points[-1]
        prev_x, prev_y = points[-2]
        dx = (x > prev_x) - (x < prev_x)
        dy = (y > prev_y) - (y < prev_y)
        length, half = (4, 2.4) if mini else (6, 3.5)
        bx, by = x - length * dx, y - length * dy
        draw.polygon([xy(p) for p in [(x, y), (bx - half * dy, by + half * dx),
                                      (bx + half * dy, by - half * dx)]], fill=color)

    def junction(x, y, color):
        draw.ellipse(xy((x - 2, y - 2, x + 2, y + 2)), fill=color)

    def node(x, y, number, carrier):
        box = (x - node_w / 2, y - node_h / 2, x + node_w / 2, y + node_h / 2)
        rectangle(box, 2 if mini else 3, CORAL if carrier else GLASS, None if carrier else MINT)
        label((x, y - 0.5), str(number), 12 if mini else 17, INK if carrier else MINT)

    def sum_node(x, y, color):
        r = 5 if mini else 7
        draw.ellipse(xy((x - r, y - r, x + r, y + r)), fill=GLASS, outline=color, width=SCALE)
        arm = 2 if mini else 3
        trace([(x - arm, y), (x + arm, y)], color)
        trace([(x, y - arm), (x, y + arm)], color)

    def feedback(x, y):
        left, right = x - node_w / 2, x + node_w / 2
        over_y = y - (17 if mini else 21)
        bend = 8 if mini else 10
        trace([(right, y), (right + bend, y), (right + bend, over_y),
               (left - bend, over_y), (left - bend, y), (left, y)], AMBER, arrow=True)
        rectangle((x - 8, over_y - 5, x + 8, over_y + 5), 2, GLASS)
        label((x, over_y), "FB", 8 if mini else 9, AMBER)

    label((12 if mini else 17, 24 if mini else 25), f"ALG {algorithm}", 15 if mini else 21, MINT, "lm")
    if not mini:
        trace([(96, 13), (96, 77)], (66, 112, 104, 175))
        rectangle((18, 45, 29, 53), 2, GLASS, MINT)
        label((36, 49), "MOD", 10, MINT, "lm")
        rectangle((18, 62, 29, 70), 2, CORAL)
        label((36, 66), "CARRIER", 10, CORAL, "lm")

    half_w = node_w / 2
    if algorithm == 2:
        x, upper, lower = 148, 30, 68
        middle_x, join_x, out_y, carrier_x = 235, 308, 49, 376
        trace([(x + half_w, upper), (join_x, upper), (join_x, out_y - 7)], MINT, arrow=True)
        trace([(x + half_w, lower), (middle_x - half_w, lower)], MINT, arrow=True)
        trace([(middle_x + half_w, lower), (join_x, lower), (join_x, out_y + 7)], MINT, arrow=True)
        trace([(join_x + 7, out_y), (carrier_x - half_w, out_y)], MINT, arrow=True)
        trace([(carrier_x + half_w, out_y), (out_x - 15, out_y)], CORAL, arrow=True)
        feedback(x, upper)
        node(x, upper, 1, False)
        node(x, lower, 2, False)
        node(middle_x, lower, 3, False)
        sum_node(join_x, out_y, MINT)
        node(carrier_x, out_y, 4, True)
    elif algorithm == 5:
        x, out_y = (105, 24) if mini else (148, 45)
        split_x, carrier_x, bus_x, join_x = (166, 222, 267, 289) if mini else (220, 299, 365, 395)
        rows = (8, 24, 40) if mini else (17, 45, 73)
        trace([(x + half_w, out_y), (split_x, out_y)], MINT)
        for number, row in zip((2, 3, 4), rows):
            trace([(split_x, out_y), (split_x, row), (carrier_x - half_w, row)], MINT, arrow=True)
            trace([(carrier_x + half_w, row), (bus_x, row), (bus_x, out_y)], CORAL)
            node(carrier_x, row, number, True)
        junction(split_x, out_y, MINT)
        junction(bus_x, out_y, CORAL)
        r = 5 if mini else 7
        trace([(bus_x, out_y), (join_x - r, out_y)], CORAL)
        sum_node(join_x, out_y, CORAL)
        trace([(join_x + r, out_y), (out_x - 15, out_y)], CORAL, arrow=True)
        feedback(x, out_y)
        node(x, out_y, 1, False)
    else:
        raise ValueError(f"No audit layout for algorithm {algorithm}")

    rectangle((out_x - 14, out_y - 7, out_x + 14, out_y + 7), 3, INK, CORAL)
    label((out_x, out_y), "OUT", 9 if mini else 10, CORAL)
    result = frame.convert("RGBA")
    glow = overlay.filter(ImageFilter.GaussianBlur(1.1 * SCALE))
    result.alpha_composite(glow.resize(frame.size, Image.Resampling.LANCZOS))
    result.alpha_composite(overlay.resize(frame.size, Image.Resampling.LANCZOS))
    return result.convert("RGB")


def crt_crop(build_page):
    page, spec = build_page()
    strip = next(s for s in spec["strips"] if s["id"].startswith("alg_crt"))
    x, y = strip["cx"] - strip["w"] // 2, strip["cy"] - strip["h"] // 2
    return page.crop((x, y, x + strip["w"], y + strip["h"]))


if __name__ == "__main__":
    output = Path(__file__).resolve().parent
    hero, mini = crt_crop(build_page1), crt_crop(build_page2)
    render_frame(2, hero).save(output / "alg-2-hero.png", optimize=True)
    render_frame(5, hero).save(output / "alg-5-hero.png", optimize=True)
    render_frame(5, mini, mini=True).save(output / "alg-5-mini.png", optimize=True)
