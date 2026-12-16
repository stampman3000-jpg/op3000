#!/usr/bin/env python3
"""Build OP3000's MPC desktop layouts (GUI-Popout.json & GUI-ProgramEdit.json) and sized art."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(os.environ["MPC_SDK"]) / "tools"))
from gui_builder import Layout
import presets as sdk

PROJECT = Path(__file__).resolve().parents[1] / "plugins/op_arcade"

PAGES = {
    "Arcade": (
        ("FM Engine", (1, 2, 3, 4)),
        ("Tone & LFO", (5, 10, 11, 12)),
        ("Macro Env & Detune", (6, 7, 8, 9)),
        ("PSG & Arcade FX", (13, 14, 15, 16)),
    ),
    "OP 1-2": (
        ("OP 1 [FB] Pitch & Level", (17, 20, 18, 19)),
        ("OP 1 Envelope", (86, 87, 88, 89)),
        ("OP 2 Pitch & Level", (25, 28, 26, 27)),
        ("OP 2 Envelope", (90, 91, 92, 93)),
    ),
    "OP 3-4": (
        ("OP 3 Pitch & Level", (33, 36, 34, 35)),
        ("OP 3 Envelope", (94, 95, 96, 97)),
        ("OP 4 [OUT] Pitch & Level", (41, 44, 42, 43)),
        ("OP 4 Envelope", (98, 99, 100, 101)),
    ),
    "Hybrid / Mod": (
        ("Dual-Chip Hybrid", (53, 54, 55, 58)),
        ("Noise & PSG Sub", (56, 57, 59, 60)),
        ("Performance & LFO", (61, 62, 63, 64)),
        ("Operator AM Enable", (49, 50, 51, 52)),
    ),
    "Filter & Delay": (
        ("Analog VCF", (72, 73, 74, 75)),
        ("Drive & Mod", (76, 77, 78, 79)),
        ("Filter Envelope", (80, 81, 82, 83)),
        ("LFO & Stereo Delay", (84, 65, 66, 67)),
    ),
}

PROGRAM = (
    ("FM Engine", (1, 2, 3, 5)),
    ("Filter", (73, 74, 78)),
    ("Envelope & Detune", (6, 7, 8, 9)),
    ("Mix & FX", (13, 15, 0)),
)

BIPOLAR = {5, 6, 7, 8, 55, 78}
BOOLS = {49, 50, 51, 52}
ACCENT = "ffdca430"
CELL = 232
INSET = 16
GUTTER = 16


def section(layout, title, params, x, y, height):
    width = len(params) * CELL + 2 * INSET
    content = layout.text(title, INSET, 6, width - 2 * INSET, 44, layout.TEXT, layout.heading, "SemiBold")
    content += layout.rect(INSET, 48, width - 2 * INSET, 2, layout.rule_colour)
    for column, param in enumerate(params):
        left = INSET + column * CELL
        cell_width = CELL - 8
        pinfo = layout.params[param]
        if param in BOOLS or pinfo.get("kind") == "bool":
            content += layout.toggle_cell(param, left, 60, w=cell_width)
        elif pinfo.get("choices"):
            content += layout.combo_cell(param, left, 60, w=cell_width)
        else:
            kind = "knob_bi" if param in BIPOLAR else "knob_uni"
            content += layout.knob_cell(param, left, 60, kind, w=cell_width)
    return layout.group(content, x, y, width, height, name=title, colour=layout.panel_colour)


def draw(panel, registry):
    layout = Layout(
        str(PROJECT / "build/params.json"),
        accent=ACCENT,
        text="ffece6dc",
        dim="ffb5aea4",
        background="ff1a191b",
        panel="ff262428",
        rule="ff524446",
        kit={"theme": "amber", "accent": ACCENT},
    )
    for dump, param in zip(layout.params, registry["params"], strict=True):
        dump.update({key: param[key] for key in ("kind", "choices", "min", "max")})

    margin = 28
    left_width = 4 * CELL + 2 * INSET
    right_width = (3 if panel else 4) * CELL + 2 * INSET
    width = 2 * margin + left_width + right_width + GUTTER
    height = 718 if panel else 742

    root = layout.text("OP3000", margin, 14, 240, 64, layout.TITLE, layout.accent, "Bold")
    if not panel:
        root += layout.tabs("page", list(PAGES), 276, 18, w=236)
        # Master Volume always reachable in the top-right header
        vol_x = width - margin - 260
        root += layout.text("VOL", vol_x, 24, 80, 44, layout.TEXT, layout.dim, "SemiBold")
        root += layout.knob(0, vol_x + 84, 10, "knob_small_uni")
        root += layout.value(0, vol_x + 164, 24, 96, 44)
    root += layout.rect(margin, 86, width - 2 * margin, 3, layout.rule_colour)

    pages = {"Program Edit": PROGRAM} if panel else PAGES
    row_h = 296
    row_step = 308
    for index, (page, sections) in enumerate(pages.items()):
        content = []
        for cell, (title, params) in enumerate(sections):
            row, column = divmod(cell, 2)
            x = column * (left_width + GUTTER)
            content += section(layout, title, params, x, row * row_step, row_h)
        root += layout.group(
            content,
            margin,
            100,
            width - 2 * margin,
            height - 100,
            when=None if panel else layout.on_tab("page", index),
            name=page,
        )

    skin = "GUI-ProgramEdit.json" if panel else "GUI-Popout.json"
    layout.save(str(PROJECT / "skins" / skin), "OP3000", root, width, height)


if __name__ == "__main__":
    registry = sdk.describe(str(PROJECT), sdk.load_manifest(PROJECT))
    draw(False, registry)
    draw(True, registry)
