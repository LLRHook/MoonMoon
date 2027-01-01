"""Build one offline game from the desktop courses and local web sources."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

from game import (BOTTOM, CENTER, COURSES, Game, HZ, LEFT, MOON_RADIUS, ORBITS,
                  RIGHT, ROUND_TICKS, SHIELD_TICKS, SHIP_RADIUS, SPAWN, SPEED,
                  STAR_RADIUS, TOP)
from benchmark import fly_course

WEB = Path(__file__).resolve().parent / "web"


def rules():
    courses = {}
    for key, (name, route) in COURSES.items():
        pilot = Game(key)
        pilot.press("space")
        fly_course(pilot)
        courses[key] = dict(name=name, route=route, flight=pilot.export_win(), score=pilot.score)
    return dict(courses=courses, hz=HZ, deadline=ROUND_TICKS, shield=SHIELD_TICKS,
                speed=SPEED, spawn=SPAWN, center=CENTER, orbits=ORBITS,
                bounds=[LEFT, TOP, RIGHT, BOTTOM],
                moon=MOON_RADIUS, ship=SHIP_RADIUS, star=STAR_RADIUS)


def digest(text):
    value = hashlib.sha256(text.encode()).digest()
    return "'sha256-" + base64.b64encode(value).decode() + "'"


def pack():
    def read(name):
        return (WEB / name).read_text(encoding="utf-8")

    config = "const rules = " + json.dumps(rules(), separators=(",", ":")) + ";\n"
    code = config + "\n".join(map(read, ["flight.js", "display.js", "arcade.js"]))
    css = read("game.css")
    if "</script" in code.lower() or "</style" in css.lower():
        raise ValueError("Unexpected closing tag")
    html = (read("template.html")
            .replace("{{scripts}}", digest(code)).replace("{{styles}}", digest(css))
            .replace("{{css}}", css).replace("{{code}}", code))
    if "{{" in html:
        raise ValueError("Unexpanded template")
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the portable version of MoonMoon.")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html":
        parser.error("Choose a new .html file.")
    with args.output.open("x", encoding="utf-8", newline="\n") as target:
        target.write(pack())
