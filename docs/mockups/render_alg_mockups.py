#!/usr/bin/env python3
"""Preview selected algorithm frames on the real CRT backgrounds at skin size."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from gen_ui_assets import build_page1, build_page2, render_alg_frame


def crt_crop(build_page):
    page, spec = build_page()
    strip = next(s for s in spec["strips"] if s["id"].startswith("alg_crt"))
    x, y = strip["cx"] - strip["w"] // 2, strip["cy"] - strip["h"] // 2
    return page.crop((x, y, x + strip["w"], y + strip["h"]))


def save_preview(frame, algorithm, name, mini=False):
    image = frame.convert("RGBA")
    image.alpha_composite(render_alg_frame(algorithm, *frame.size, mini=mini))
    image.convert("RGB").save(Path(__file__).resolve().with_name(name), optimize=True)


if __name__ == "__main__":
    hero, mini = crt_crop(build_page1), crt_crop(build_page2)
    save_preview(hero, 2, "alg-2-hero.png")
    save_preview(hero, 5, "alg-5-hero.png")
    save_preview(mini, 5, "alg-5-mini.png", mini=True)
