#!/usr/bin/env python3
"""Fail when an app has no icon of its own, its Android icon has no themed version, or a round mask cuts that off."""

import argparse
import hashlib
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID = "{http://schemas.android.com/apk/res/android}"
LAYERS = ("background", "foreground", "monochrome")
PLACEHOLDER = "ic_launcher_placeholder"
DESKTOP_ICON = "desktopApp/src/main/resources/icon.png"
DESKTOP_ICON_SIZE = 256
DESKTOP_PLACEHOLDER_SHA256 = "4faeccb7d966c0bbcabb9c31d32c8d1a4c63c98d865b4e9d909b5ea29dfd4bbc"
# A launcher shows the middle 72 of an adaptive icon's 108 units, at worst as a circle:
# https://developer.android.com/develop/ui/compose/system/icon_design_adaptive
LAYER_SIZE = 108
VISIBLE_RADIUS = 36
CURVE_STEPS = 16
NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
# The two flags of an arc may be written without a separator.
ARC = re.compile(r"[\s,]*".join(f"({part})" for part in (NUMBER, NUMBER, NUMBER, "[01]", "[01]", NUMBER, NUMBER)))
PATH_ARGUMENTS = {"M": 2, "L": 2, "T": 2, "H": 1, "V": 1, "S": 4, "Q": 4, "C": 6, "A": 7, "Z": 0}


def arc_points(start: complex, radii: tuple[float, float], rotation: float, large: float, sweep: float,
               end: complex) -> list[complex]:
    """Points on an SVG elliptical arc (https://www.w3.org/TR/SVG2/implnote.html#ArcConversionEndpointToCenter)."""
    rx, ry = (abs(radius) for radius in radii)
    if start == end or not rx or not ry:
        return [end]
    turn = complex(math.cos(math.radians(rotation)), math.sin(math.radians(rotation)))
    half = (start - end) / 2 / turn
    scale = max(1.0, math.hypot(half.real / rx, half.imag / ry))
    rx, ry = rx * scale, ry * scale
    unit = complex(half.real / rx, half.imag / ry)
    offset = math.sqrt(max(0.0, 1 / abs(unit) ** 2 - 1)) * (-1 if bool(large) == bool(sweep) else 1)
    centre = unit * -1j * offset
    first, last = unit - centre, -unit - centre
    angle, span = math.atan2(first.imag, first.real), math.atan2(last.imag, last.real) - math.atan2(first.imag, first.real)
    if sweep and span < 0:
        span += 2 * math.pi
    elif not sweep and span > 0:
        span -= 2 * math.pi
    middle = (start + end) / 2 + complex(centre.real * rx, centre.imag * ry) * turn
    steps = [angle + span * step / CURVE_STEPS for step in range(1, CURVE_STEPS + 1)]
    return [middle + complex(rx * math.cos(at), ry * math.sin(at)) * turn for at in steps]


def path_points(data: str) -> list[complex]:
    points: list[complex] = []
    at = begin = control = 0j
    previous = ""
    for letter, text in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", data):
        command, base_is_current = letter.upper(), letter.islower()
        found = [part for arc in ARC.findall(text) for part in arc] if command == "A" else re.findall(NUMBER, text)
        numbers = [float(number) for number in found]
        size = PATH_ARGUMENTS[command]
        for index in range(0, max(len(numbers), 1), size or 1):
            values = numbers[index:index + size]
            base = at if base_is_current else 0j
            if command == "Z":
                at = begin
            elif command == "H":
                at = complex(values[0] + base.real, at.imag)
            elif command == "V":
                at = complex(at.real, values[0] + base.imag)
            elif command == "A":
                end = base + complex(values[5], values[6])
                points += arc_points(at, (values[0], values[1]), values[2], values[3], values[4], end)
                at = end
            else:
                pairs = [base + complex(x, y) for x, y in zip(values[::2], values[1::2])]
                reflected = 2 * at - control if previous in ("CS" if command == "S" else "QT") else at
                if command in "ST":
                    pairs.insert(0, reflected)
                if command in "CSQT":
                    curve = [at, *pairs]
                    for step in range(1, CURVE_STEPS + 1):
                        level, t = curve, step / CURVE_STEPS
                        while len(level) > 1:
                            level = [a + (b - a) * t for a, b in zip(level, level[1:])]
                        points.append(level[0])
                    control = pairs[-2]
                at = pairs[-1]
                if command == "M" and index == 0:
                    begin = at
            points.append(at)
            previous = command
    return points


def farthest_point(node: ET.Element, place=lambda point: point, scale: float = 1.0) -> float:
    """How far the drawing reaches from the centre of the layer."""
    def number(name: str, default: float = 0.0) -> float:
        return float(node.get(ANDROID + name, default))

    if node.tag == "path":
        if "@android:color/transparent" == node.get(f"{ANDROID}fillColor") and not number("strokeWidth"):
            return 0.0
        reach = number("strokeWidth") / 2 * scale
        centre = complex(LAYER_SIZE, LAYER_SIZE) / 2
        return max((abs(place(point) - centre) + reach for point in path_points(node.get(f"{ANDROID}pathData"))), default=0.0)
    if node.tag == "group":
        pivot = complex(number("pivotX"), number("pivotY"))
        move = complex(number("translateX"), number("translateY"))
        size = (number("scaleX", 1), number("scaleY", 1))
        turn = math.radians(number("rotation"))
        outer = place

        def place(point: complex) -> complex:
            local = point - pivot
            local = complex(local.real * size[0], local.imag * size[1]) * complex(math.cos(turn), math.sin(turn))
            return outer(local + pivot + move)

        scale *= max(map(abs, size))
    return max((farthest_point(child, place, scale) for child in node), default=0.0)


def drawable_reach(resources: Path, node: ET.Element, left: float, top: float, width: float, height: float) -> float:
    """How far a drawable placed in this box of the layer reaches from the centre of the layer."""
    if node.tag == "vector":
        across = width / float(node.get(f"{ANDROID}viewportWidth"))
        down = height / float(node.get(f"{ANDROID}viewportHeight"))
        return farthest_point(node, lambda point: complex(left + point.real * across, top + point.imag * down), max(across, down))
    if node.tag == "inset":
        def side(name: str) -> float:
            value = node.get(f"{ANDROID}inset{name}", node.get(f"{ANDROID}inset", "0"))
            number = float(re.match(NUMBER, value)[0])
            return number / 100 * (width if name in ("Left", "Right") else height) if value.endswith("%") else number

        left, top, width, height = (left + side("Left"), top + side("Top"),
                                    width - side("Left") - side("Right"), height - side("Top") - side("Bottom"))
    drawables = list(node)
    kind, _, name = (node.get(f"{ANDROID}drawable") or "").removeprefix("@").partition("/")
    if name:
        drawables += [ET.parse(path).getroot() for path in resources.glob(f"{kind}*/{name}.xml")]
    return max((drawable_reach(resources, drawable, left, top, width, height) for drawable in drawables), default=0.0)


def cut_off(resources: Path, icon: ET.Element) -> str | None:
    for layer in ("foreground", "monochrome"):
        reach = drawable_reach(resources, icon.find(layer), 0, 0, LAYER_SIZE, LAYER_SIZE)
        if reach > VISIBLE_RADIUS:
            return f"the {layer} reaches {reach:.1f} units from the centre, and a round icon shows {VISIBLE_RADIUS}"
    return None


def icon_problem(manifest: Path) -> str | None:
    icon = ET.parse(manifest).getroot().find("application").get(f"{ANDROID}icon")
    if icon is None:
        return "no android:icon, so Android shows its default robot"
    kind, name = icon.removeprefix("@").split("/")
    missing = None
    for path in sorted(manifest.parent.glob(f"res/{kind}*/{name}.xml")):
        root = ET.parse(path).getroot()
        if root.tag != "adaptive-icon":
            continue
        if any(PLACEHOLDER in value for layer in root.iter() for value in layer.attrib.values()):
            return "still the template's placeholder icon"
        missing = [layer for layer in LAYERS if root.find(layer) is None]
        if not missing:
            return cut_off(manifest.parent / "res", root)
    if missing is None:
        return f"{icon} is not an adaptive icon"
    return f"{icon} has no {' or '.join(missing)} layer"


def desktop_icon_problem(icon: Path) -> str | None:
    if not icon.is_file():
        return "missing, so the desktop app has no icon"
    picture = icon.read_bytes()
    size = DESKTOP_ICON_SIZE.to_bytes(4)
    if not picture.startswith(b"\x89PNG\r\n\x1a\n") or picture[16:24] != size + size:
        return f"not a PNG of {DESKTOP_ICON_SIZE} x {DESKTOP_ICON_SIZE} pixels"
    if hashlib.sha256(picture).hexdigest() == DESKTOP_PLACEHOLDER_SHA256:
        return "still the template's placeholder icon"
    return None


def app_manifests(project: Path) -> list[Path]:
    """The main manifest of every module that builds an app."""
    found = []
    for build in (*project.rglob("build.gradle.kts"), *project.rglob("build.gradle")):
        manifest = build.parent / "src/main/AndroidManifest.xml"
        if manifest.is_file() and "applicationId" in build.read_text(encoding="utf-8"):
            found.append(manifest)
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    project = parser.parse_args().project
    manifests = app_manifests(project)
    if not manifests:
        raise SystemExit(f"{project}: no Android app module found")
    problems = [(path, problem) for path in manifests if (problem := icon_problem(path))]
    if (project / "desktopApp").is_dir() and (problem := desktop_icon_problem(project / DESKTOP_ICON)):
        problems.append((project / DESKTOP_ICON, problem))
    for path, problem in problems:
        print(f"{path.relative_to(project)}: {problem}", file=sys.stderr)
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
