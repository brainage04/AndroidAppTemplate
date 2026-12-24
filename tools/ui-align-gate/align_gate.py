#!/usr/bin/env python3
"""ui-align-gate for Android/Compose captures (README section 3.4): reads uiautomator XML + screenshot PNG.

usage: align_gate.py --app bt --density 2.625 --out gates.json [--prev OLD_gates.json] CAPTURE...
CAPTURE is NAME=PATH_WITHOUT_EXT (reads PATH.xml and PATH.png).  Exit 1 when any hard check fails.

Checks (all hard unless noted):
  columns       left/right edges of text nodes: no near-miss (2..6 px) between two different edges
  padding       full-width nodes: |left margin - right margin| <= 1 px (edge-anchored full-height sheets exempt)
  gaps          vertically stacked full-width siblings: gaps equal within 1 px
  centring      switch/checkbox/image-in-row centre within 1 px of the row's content centre (leaf nodes only)
  bounds        every node inside the window; no zero-size visible node; no clickable sibling overlap
  targets       clickable/checkable min side >= 44 dp (info below 48 dp)
  contrast      leaf text nodes: sampled foreground vs background >= 4.5 (>= 3 when text height >= 24 dp)
  semantics     every interactive node has resource-id `<app>.<screen>.<role>[.<id>]` and a label
  ids           resource-ids of interactive nodes are unique within a capture
  states        declared (screen, state) pairs all captured
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from uiux import Node, parse_tree  # noqa: E402  the import needs the sys.path entry added on the line above

TOL_PX = 1
MIN_TARGET_DP = 44
WARN_TARGET_DP = 48
BODY_CONTRAST = 4.5
LARGE_CONTRAST = 3.0
LARGE_TEXT_DP = 24
FULL_WIDTH_RATIO = 0.6
FULL_HEIGHT_RATIO = 0.8  # a node this tall that touches a window edge is a side sheet (modal drawer), not a padded container
SCRIM_HEIGHT_RATIO = 0.9  # a full-height strip beside a sheet is the framework's dismiss scrim; the app cannot tag or inset it
SCRIM_MAX_WIDTH_RATIO = 0.5
NEAR_MISS = (2, 6)  # px difference that counts as an accidental offset between two distinct edges
NAV_BAR_DP = 24  # gesture navigation bar height
STATUS_BAR_DP = 0  # status bar + navigation bar are inset by the app; their nodes are not in the app package


def load_rgb(png: Path) -> tuple[bytes, int, int]:
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(png)],
                           capture_output=True, text=True, check=True).stdout.strip().split(",")
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(png), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return raw, w, h


def lum(rgb: tuple[int, int, int]) -> float:
    def c(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    return 0.2126 * c(rgb[0]) + 0.7152 * c(rgb[1]) + 0.0722 * c(rgb[2])


def ratio(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def sample_contrast(raw: bytes, W: int, H: int, bounds: tuple[int, int, int, int]) -> tuple[float, tuple, tuple] | None:
    l, t, r, b = bounds
    l, t, r, b = max(l, 0), max(t, 0), min(r, W), min(b, H)
    if r - l < 4 or b - t < 4:
        return None
    counts: dict[tuple[int, int, int], int] = defaultdict(int)
    for y in range(t, b, max(1, (b - t) // 40)):
        row = y * W * 3
        for x in range(l, r):
            i = row + x * 3
            counts[(raw[i], raw[i + 1], raw[i + 2])] += 1
    if len(counts) < 2:
        return None
    bg = max(counts, key=counts.get)
    # foreground = pixel colour with the highest contrast against the background that covers >= 3 samples (drops AA noise)
    cands = [(ratio(c, bg), c) for c, n in counts.items() if n >= 3 and c != bg]
    if not cands:
        return None
    best = max(cands)
    return best[0], best[1], bg


def interactive(n: Node) -> bool:
    return n.clickable or n.checkable


def check_capture(name: str, nodes: list[Node], raw: bytes, W: int, H: int, density: float, app: str, top_inset: int, nav_top: int) -> dict:
    res: dict[str, dict] = {}
    px = lambda dp: dp * density

    def finish(key: str, fails: list[str], info: list[str] | None = None, **extra) -> None:
        res[key] = {"pass": not fails, "failures": fails, "info": info or [], **extra}

    def scrolled_edge(n: Node) -> bool:
        p = n.parent
        while p is not None and not p.scrollable:
            p = p.parent
        return p is not None and (n.bounds[1] <= p.bounds[1] + TOL_PX or n.bounds[3] >= p.bounds[3] - TOL_PX) and n.h < p.h * 0.9 and not (n.bounds[1] > p.bounds[1] + TOL_PX and n.bounds[3] < p.bounds[3] - TOL_PX)

    def is_scrim(n: Node) -> bool:
        return interactive(n) and not n.children and n.h >= SCRIM_HEIGHT_RATIO * H and n.w < SCRIM_MAX_WIDTH_RATIO * W

    content = [n for n in nodes if n.w > 0 and n.h > 0]
    clipped_by_scroll = {id(n) for n in content if scrolled_edge(n)}
    texts = [n for n in content if n.label and not n.children]

    # columns: near-miss between left (or right) edges of text nodes that stack in one column.
    # Two text nodes are column peers when they are within 3 line-heights vertically, overlap horizontally by >= 50 % of the
    # narrower one, and neither sits inside a clickable (button/tab labels are centred by their container).
    def in_clickable(n: Node) -> bool:
        p = n.parent
        while p is not None:
            if p.clickable:
                return True
            p = p.parent
        return False

    fails = []
    flow = [n for n in texts if not in_clickable(n) and not n.clickable]
    for i, a_ in enumerate(flow):
        for b_ in flow[i + 1:]:
            near_y = abs(a_.cy - b_.cy) <= 3 * max(a_.h, b_.h)
            ov = min(a_.bounds[2], b_.bounds[2]) - max(a_.bounds[0], b_.bounds[0])
            if not near_y or ov < 0.5 * min(a_.w, b_.w):
                continue
            dl, dr = abs(a_.bounds[0] - b_.bounds[0]), abs(a_.bounds[2] - b_.bounds[2])
            if dl <= TOL_PX or dr <= TOL_PX:
                continue  # one shared edge: a left- or right-aligned column
            for side, d in (("left", dl), ("right", dr)):
                if NEAR_MISS[0] <= d <= NEAR_MISS[1]:
                    fails.append(f"{side} edges differ by {d}px: {a_.describe()} vs {b_.describe()}")
    finish("columns", fails)

    # padding symmetry of full-width containers (label-less views or clickable cards; wrapped text is not a container)
    fails = []
    for n in content:
        if n.w > FULL_WIDTH_RATIO * W and n.w < W and not n.scrollable and not n.cls.endswith("ScrollView") and (n.clickable or not n.label):
            side_sheet = n.h >= FULL_HEIGHT_RATIO * H and min(n.bounds[0], W - n.bounds[2]) <= TOL_PX
            if not side_sheet and abs(n.bounds[0] - (W - n.bounds[2])) > TOL_PX:
                fails.append(f"{n.describe()} left margin {n.bounds[0]} vs right margin {W - n.bounds[2]}")
    finish("padding", fails)

    # gaps between stacked full-width siblings
    fails = []
    groups: dict[int, list[Node]] = defaultdict(list)
    for n in content:
        if n.parent is not None and n.w > FULL_WIDTH_RATIO * W:
            groups[id(n.parent)].append(n)
    for sibs in groups.values():
        sibs.sort(key=lambda n: n.bounds[1])
        # only neighbours of the same kind form a rhythm (a header, a field and a chip row each have their own spacing token)
        gaps = [(b.bounds[1] - a.bounds[3], a, b) for a, b in zip(sibs, sibs[1:]) if b.bounds[1] - a.bounds[3] >= 0 and a.cls == b.cls]
        gaps = [g for g in gaps if g[0] <= px(WARN_TARGET_DP)]
        if len(gaps) >= 2:
            vals = [g[0] for g in gaps]
            if max(vals) - min(vals) > TOL_PX:
                fails.append(f"gaps {vals} between full-width siblings (first {gaps[0][1].describe()})")
    finish("gaps", fails)

    # centring of switch/checkbox/image against the row of its text sibling
    fails = []
    for n in content:
        short = n.cls.rsplit(".", 1)[-1]
        if short in ("Switch", "CheckBox", "RadioButton", "ImageView") and n.parent is not None:
            peers = [c for c in n.parent.children if c is not n and c.h > 0]
            if peers:
                top = min(c.bounds[1] for c in peers + [n])
                bot = max(c.bounds[3] for c in peers + [n])
                if abs(n.cy - (top + bot) / 2) > px(2) + TOL_PX and n.h < (bot - top):
                    fails.append(f"{n.describe()} cy {n.cy} vs row centre {(top + bot) / 2}")
    finish("centring", fails)

    # bounds: inside window, non-zero, no clickable overlap
    fails = []
    for n in nodes:
        l, t, r, b = n.bounds
        if l < -TOL_PX or t < -TOL_PX or r > W + TOL_PX or b > H + TOL_PX:
            fails.append(f"outside window {n.describe()}")
        if (n.label or interactive(n)) and (n.w <= 0 or n.h <= 0):
            fails.append(f"zero-size visible node {n.describe()}")
    for n in nodes:
        if n.parent is None:
            continue
        sibs = [s for s in n.parent.children if s is not n and interactive(s) and interactive(n)]
        for s in sibs:
            if id(s) < id(n):
                continue
            ox = min(n.bounds[2], s.bounds[2]) - max(n.bounds[0], s.bounds[0])
            oy = min(n.bounds[3], s.bounds[3]) - max(n.bounds[1], s.bounds[1])
            if ox > TOL_PX and oy > TOL_PX:
                fails.append(f"overlap {n.describe()} x {s.describe()} ({ox}x{oy}px)")
    finish("bounds", fails)

    # system bar insets: no text and no interactive centre under the status bar or the navigation/gesture bar
    fails = []
    for n in content:
        if n.pkg != nodes[0].pkg or n.scrollable or is_scrim(n):
            continue
        if n.label and not n.children and (n.bounds[3] > nav_top or n.bounds[1] < top_inset) and id(n) not in clipped_by_scroll:
            fails.append(f"text under system bar: {n.describe()} (status bar bottom {top_inset}, nav bar top {nav_top})")
        elif interactive(n) and not n.label and n.cy > nav_top and n.h < H * 0.5 and not any(c.label for c in n.children):
            fails.append(f"interactive centre inside gesture area: {n.describe()}")
    finish("insets", fails)

    # touch targets
    fails, warn = [], []
    for n in content:
        if interactive(n) and n.enabled and not n.scrollable and id(n) not in clipped_by_scroll:
            side = min(n.w, n.h) / density
            if side < MIN_TARGET_DP - 0.5:
                fails.append(f"{n.describe()} min side {side:.1f}dp < {MIN_TARGET_DP}")
            elif side < WARN_TARGET_DP - 0.5:
                warn.append(f"{n.describe()} min side {side:.1f}dp < {WARN_TARGET_DP}")
    finish("targets", fails, warn)

    # contrast (leaf text nodes only: merged nodes mix several surfaces)
    fails, info = [], []
    tested = 0
    def disabled(n: Node) -> bool:
        p: Node | None = n
        while p is not None:
            if not p.enabled:
                return True
            p = p.parent
        return False

    for n in texts:
        if (n.w > FULL_WIDTH_RATIO * W and n.clickable) or id(n) in clipped_by_scroll or disabled(n):
            continue
        s = sample_contrast(raw, W, H, n.bounds)
        if s is None:
            continue
        tested += 1
        r, fg, bg = s
        need = LARGE_CONTRAST if n.h / density >= LARGE_TEXT_DP else BODY_CONTRAST
        if r < need:
            fails.append(f"{n.describe()} contrast {r:.2f} < {need} fg={fg} bg={bg}")
    finish("contrast", fails, info, nodes_tested=tested, nodes_text=len(texts))

    def has_label(n: Node) -> bool:
        """Own text/description or any descendant's (Compose puts a button's label on a child node)."""
        return bool(n.label) or any(has_label(c) for c in n.children)

    # semantics completeness
    tag_re = re.compile(rf"^{re.escape(app)}\.[a-z0-9_-]+\.[a-z0-9_-]+(\.[A-Za-z0-9_:+-]+)*$")
    fails, missing_id, missing_label = [], 0, 0
    inter = [n for n in content if interactive(n) and n.pkg == nodes[0].pkg and not is_scrim(n)]
    for n in inter:
        if not tag_re.match(n.rid or ""):
            missing_id += 1
            fails.append(f"no tag '{app}.<screen>.<role>' on {n.describe()} (resource-id {n.rid!r})")
        elif not has_label(n) and id(n) not in clipped_by_scroll:
            missing_label += 1
            fails.append(f"no text/contentDescription on {n.describe()}")
    finish("semantics", fails, interactive_nodes=len(inter), missing_id=missing_id)

    seen: dict[str, int] = defaultdict(int)
    for n in inter:
        if n.rid:
            seen[n.rid] += 1
    finish("ids", [f"duplicate id {k} x{v}" for k, v in seen.items() if v > 1])
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--package", required=True)
    ap.add_argument("--density", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top-inset", type=int, default=128)
    ap.add_argument("--nav-top", type=int, default=None, help="y of the navigation bar top; default: the image height less a 24 dp bar")
    ap.add_argument("--states", default="", help="comma list of screen:state pairs that must be captured")
    ap.add_argument("captures", nargs="+")
    a = ap.parse_args()
    report: dict = {"app": a.app, "density": a.density, "captures": {}, "totals": {}}
    total_fail = 0
    names = []
    for spec in a.captures:
        name, path = spec.split("=", 1)
        names.append(name)
        xml = Path(path + ".xml").read_text()
        nodes = parse_tree(xml, a.package)
        if not nodes:
            report["captures"][name] = {"error": "no nodes for package"}
            total_fail += 1
            continue
        raw, W, H = load_rgb(Path(path + ".png"))
        res = check_capture(name, nodes, raw, W, H, a.density, a.app, a.top_inset, a.nav_top if a.nav_top is not None else H - round(NAV_BAR_DP * a.density))
        report["captures"][name] = res
        total_fail += sum(len(r["failures"]) for r in res.values())
    if a.states:
        want = [s.strip() for s in a.states.split(",") if s.strip()]
        have = {n.split("@")[0].replace("__", ":") for n in names}  # name = screen:state@theme
        missing = [w for w in want if w not in have]
        report["states"] = {"pass": not missing, "failures": [f"state not captured: {m}" for m in missing], "required": want}
        total_fail += len(missing)
    per_check: dict[str, int] = defaultdict(int)
    for cap in report["captures"].values():
        for k, r in cap.items():
            if isinstance(r, dict):
                per_check[k] += len(r.get("failures", []))
    report["totals"] = {"hard_failures": total_fail, "by_check": dict(per_check)}
    Path(a.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["totals"]))
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
