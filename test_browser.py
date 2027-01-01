"""Optional cross-runtime checks. Building or playing needs no Node install."""

import json
import random
import shutil
import subprocess
import unittest

from game import Game, Phase
from pack import WEB, pack, rules


def fixture(name, controls):
    game = Game(name)
    game.press("space")
    rows = []
    for digit in controls:
        y, x = divmod(int(digit), 3)
        game._record_step(x - 1, y - 1)
        rows.append([*game.position, *game.heading, game.hull, game.shield,
                     game.collected, game.score, game.phase.name.lower()])
        if game.phase != Phase.PLAYING:
            break
    return dict(course=name, controls=controls, rows=rows)


class BrowserTests(unittest.TestCase):
    def test_build_is_repeatable(self):
        page = pack()
        self.assertEqual(page, pack())
        self.assertIn("script-src 'sha256-", page)
        self.assertNotIn("<script src=", page)

    @unittest.skipUnless(shutil.which("node"), "Optional browser engine checks require Node")
    def test_simulation_matches_python(self):
        config = rules()
        cases = []
        rng = random.Random(872)
        for name, course in config["courses"].items():
            cases.append(fixture(name, course["flight"].strip().split(":")[2]))
            cases.append(fixture(name, "4" * config["deadline"]))
            for _ in range(5):
                controls = "".join(str(rng.randrange(9)) * 60 for _ in range(60))
                cases.append(fixture(name, controls))
        data = json.dumps(dict(config=config, cases=cases))
        subprocess.run([shutil.which("node"), str(WEB / "test-flight.cjs")],
                       input=data, text=True, check=True, timeout=20)
