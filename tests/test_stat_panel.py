"""print_player_stats.luau under the luau CLI: the recap and the weapon table."""
import re
import unittest

from profiles import STAT_PROFILE
from support import CONSOLE_TABLES, needs_luau, players_lua, run_script


def stat_rows(output):
    """{display name: [kills, ..., type]} for each weapon table row."""
    rows = {}
    for line in output.splitlines():
        m = re.match(r"^(\S.{0,19}?)\s+([\d,]+)\s+[\d,]+\s", line)
        if m:
            rows.setdefault(m.group(1), []).append((int(m.group(2).replace(",", "")), line.split()[-1]))
    return rows


@needs_luau
class TestStatPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.players = players_lua(STAT_PROFILE)

    def test_renamed_guns_merge_under_their_old_names(self):
        rows = stat_rows(run_script("print_player_stats.luau", self.players, settings=CONSOLE_TABLES))
        self.assertEqual(rows["Vector"], [(950, "SMG")])  # Vector + SCALAR
        self.assertEqual(rows["SA58"], [(443, ".308")])   # SA58 + SG58; the caliber shown as a caliber
        self.assertNotIn("SCALAR", rows)
        self.assertNotIn("SG58", rows)

    def test_lookup_by_old_or_new_id_and_filters(self):
        after = ("shared.print_player_stats('Tester', nil, 'scalar')\n"
                 "shared.print_player_stats('Tester', nil, 'SA58')\n"
                 "shared.print_player_stats('Tester', 'SMG')\n"
                 "shared.print_player_stats('Tester', '.308')\n"
                 "shared.print_player_stats('Tester', nil, 'Nope')")
        output = run_script("print_player_stats.luau", self.players, settings=CONSOLE_TABLES, after=after)
        rows = stat_rows(output)
        self.assertEqual(len(rows["Vector"]), 3)  # full report, target 'scalar', filter SMG
        self.assertEqual(len(rows["SA58"]), 3)    # full report, target 'SA58', filter '.308' (as shown) = "308"
        self.assertEqual(len(rows["M4A1"]), 1)    # only the full report
        self.assertIn('No weapon stats for "Nope". That is not a gun this script knows', output)

    def test_level_85_and_collection_dict_support(self):
        after = """
local L = require("x/modules/level_data.luau")
local A = require("x/modules/stats_aggregator.luau")
local l84, need = L.get_level(4678001)
local l85, need85 = L.get_level(4803001)
local p, pl = L.get_prestige(4803000)
local c = A.collection({
    player = { owned_weapons = { M4A1 = true, PARAGON = true } },
    weapon = {
        M4A1 = { owned_attachments = { a = true, b = false, c = true },
                 owned_tape_designs = { "d1" }, owned_tape_generators = { g1 = true, g2 = true }, tape_slots = 3 },
        PARAGON = { tape_slots = 1 },
    },
})
print(string.format("LVL %d %d %d %d %d %d COL %d %d %d %d %d",
    l84, need, l85, need85, p, pl, c.weapons, c.attachments, c.tape_designs, c.tape_generators, c.tape_slots))"""
        output = run_script("print_player_stats.luau", self.players, after=after)
        self.assertIn("LVL 84 125000 85 0 1 0 COL 2 2 1 2 4", output)

    def test_tape_row_shown_only_when_nonzero(self):
        plain = run_script("print_player_stats.luau", self.players, settings=CONSOLE_TABLES)
        self.assertNotIn("Tape Designs:", plain)
        tape_profile = """{
          player = { total_kills = 1 },
          weapon = { M4A1 = { kills = 1, owned_tape_designs = { "d1" }, owned_tape_generators = { "g1" }, tape_slots = 2 } },
        }"""
        with_tape = run_script("print_player_stats.luau", players_lua(tape_profile), settings=CONSOLE_TABLES)
        self.assertIn("Tape Designs:", with_tape)
        self.assertIn("Tape Generators:", with_tape)
        self.assertIn("Tape Slots:", with_tape)


@needs_luau
class TestFormatters(unittest.TestCase):
    def test_padding_counts_characters_not_bytes(self):
        # "3”" is 2 characters but 4 bytes; padding by bytes would leave the column short.
        after = """local F = require("x/modules/formatters.luau")
print("[" .. F.pad_right("3\\u{201D}", 5) .. "]", F.text_width("3\\u{201D}"), "[" .. F.center_text("\\u{201D}", 5) .. "]")"""
        output = run_script("print_player_stats.luau", players_lua(STAT_PROFILE), after=after)
        self.assertIn("[3”   ]\t2\t[  ”]", output)


if __name__ == "__main__":
    unittest.main()
