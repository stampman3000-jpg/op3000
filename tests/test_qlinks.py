import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
QLINKS = ROOT / "plugins" / "op_arcade" / "skins" / "Q-Links.json"
TUI = QLINKS.with_name("TUI.json")
COLUMNS = ((13, 9, 5, 1), (14, 10, 6, 2), (15, 11, 7, 3), (16, 12, 8, 4))
SLOTS = {f"Q-Link {i}" for i in range(1, 17)}


class QLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qlinks = json.loads(QLINKS.read_text(encoding="utf-8"))

    def test_program_banks(self):
        links = self.qlinks["Program Mode Q-Links"]
        self.assertEqual(set(links), SLOTS)
        banks = [[links[f"Q-Link {slot}"] for slot in column] for column in COLUMNS]
        self.assertEqual(banks, [
            [1, 2, 3, 5],
            [6, 7, 8, 9],
            [13, 14, 15, 16],
            [10, 11, 53, 0],
        ])

    def test_screen_banks(self):
        screen = self.qlinks["Screen Mode Q-Links"]["map"]
        self.assertEqual([(entry["Tab"], entry["SubTab"]) for entry in screen],
                         [(1, 1), (2, 1), (2, 2), (3, 1), (3, 2), (4, 1)])
        volume_pages = {(3, 1), (3, 2), (4, 1)}
        for entry in screen:
            page = (entry["Tab"], entry["SubTab"])
            with self.subTest(page=page):
                links = entry["Q-Links"]
                self.assertEqual(entry["Bank Direction"], "Column")
                self.assertEqual(set(links), SLOTS)
                self.assertEqual({slot for slot, param in links.items() if param == 0},
                                 {"Q-Link 4"} if page in volume_pages else set())
                self.assertTrue(all(0 <= param <= 67 or 72 <= param <= 84 or 86 <= param <= 101
                                    for param in links.values()))

    def test_operator_envelopes_on_screen_knobs_and_qlinks(self):
        tabs = json.loads(TUI.read_text(encoding="utf-8"))["pageData"]["tabs"]
        op_tabs = [tab for tab in tabs if tab["fnKeyIndex"] == 1]
        self.assertEqual(len(op_tabs), 2)
        screen = self.qlinks["Screen Mode Q-Links"]["map"]

        for page, tab in enumerate(op_tabs):
            links = screen[1 + page]["Q-Links"]
            for op, column in ((2 * page, COLUMNS[1]), (2 * page + 1, COLUMNS[3])):
                self.assertEqual([links[f"Q-Link {slot}"] for slot in column],
                                 list(range(86 + 4 * op, 90 + 4 * op)))

            widgets = tab["componentDefinition"]["componentsData"]
            by_name = {w["componentData"]["name"]: w for w in widgets}
            for op in range(4):
                for offset, key in enumerate(("ar", "d1r", "sl", "rr")):
                    binding = by_name[f"op{op + 1}_{key}"]["handle remapping"]["map"]
                    self.assertEqual(binding, [{"key": "Data", "value": f"Parameter {86 + 4 * op + offset}"}])


if __name__ == "__main__":
    unittest.main()
