#!/usr/bin/env python3
"""Compose motion lint: durations, easing and scale of every animation in the Kotlin sources.

usage: motion_lint.py --out gates-motion.json SRC_DIR...
fix-level findings fail the gate; info findings are recorded.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MAX_UI_MS = 300
MAX_OVERLAY_MS = 500
RE_DURATION = re.compile(r"(?:tween|keyframes)\s*\(\s*(?:durationMillis\s*=\s*)?(\d[\d_]*)")
RE_CONST = re.compile(r"const val (\w+)\s*=\s*(\d[\d_]*)")
RE_SIZE_ANIM = re.compile(r"animateContentSize|animateDpAsState|animateIntSizeAsState|animateSizeAsState")
RE_SCALE0 = re.compile(r"scale(?:X|Y)?\s*=\s*0f\b|scale\(\s*0f")
RE_ANY_ANIM = re.compile(r"\b(tween|spring|animate\w*AsState|AnimatedVisibility|Crossfade|animateContentSize|infiniteRepeatable|rememberInfiniteTransition)\b")
RE_REDUCED = re.compile(r"reducedMotion|ReducedMotion|ANIMATOR_DURATION_SCALE|animatorDurationScale|LocalReduceMotion|reduceMotion")
RE_MOVEMENT = re.compile(r"\b(animateContentSize|slideIn\w*|slideOut\w*|scaleIn|scaleOut|expandIn|expandVertically|expandHorizontally|shrinkOut|shrinkVertically|shrinkHorizontally|animateDpAsState|animateOffsetAsState|animateIntOffsetAsState|animateIntSizeAsState|animateSizeAsState|infiniteRepeatable|rememberInfiniteTransition)\b")
RE_PRESS = re.compile(r"graphicsLayer|pressScale|PRESS_SCALE")


def lint(files: list[Path]) -> dict:
    fix: list[str] = []
    info: list[str] = []
    animated_files: list[str] = []  # files with movement or scale animation: they need a reduced-motion path (fades are kept, README 1.1)
    fades_only: list[str] = []
    unhandled: list[str] = []
    consts: dict[str, int] = {}
    texts = {f: f.read_text() for f in files}
    for t in texts.values():
        for m in RE_CONST.finditer(t):
            consts[m.group(1)] = int(m.group(2).replace("_", ""))
    for f, t in texts.items():
        if RE_ANY_ANIM.search(t):
            fades_only.append(f.name)
        if RE_MOVEMENT.search(t):
            animated_files.append(f.name)
            if not RE_REDUCED.search(t):
                unhandled.append(f.name)
        for i, line in enumerate(t.splitlines(), 1):
            for m in RE_DURATION.finditer(line):
                ms = int(m.group(1).replace("_", ""))
                overlay = bool(re.search(r"Dialog|Sheet|Overlay|Popup", line))
                limit = MAX_OVERLAY_MS if overlay else MAX_UI_MS
                if ms > limit:
                    fix.append(f"{f.name}:{i} tween {ms} ms > {limit}")
            for name in re.findall(r"(?:tween|keyframes)\s*\(\s*(?:durationMillis\s*=\s*)?(?:\w+\.)?([A-Z_]{3,})", line):
                ms = consts.get(name)
                if ms is not None and ms > MAX_UI_MS:
                    fix.append(f"{f.name}:{i} tween {name}={ms} ms > {MAX_UI_MS}")
            if RE_SIZE_ANIM.search(line):
                info.append(f"{f.name}:{i} size/layout animation: {line.strip()[:90]}")
            if RE_SCALE0.search(line):
                fix.append(f"{f.name}:{i} scale from 0 (use 0.95 + alpha)")
            if "Easing" in line and re.search(r"\b(LinearEasing|FastOutSlowInEasing|LinearOutSlowInEasing|EaseInOut)\b", line):
                info.append(f"{f.name}:{i} built-in easing, prefer token curve: {line.strip()[:90]}")
    if unhandled:
        fix.append(f"movement/scale animation in {sorted(set(unhandled))} but no reduced-motion handling in the same file")
    if fades_only and not animated_files:
        info.append(f"fade-only animation in {sorted(set(fades_only))}: kept under reduced motion by rule")
    return {"pass": not fix, "failures": fix, "info": info, "animated_files": sorted(set(animated_files)), "fade_files": sorted(set(fades_only)), "reduced_motion_handling": not unhandled,
            "files_scanned": len(files)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    files = [p for d in a.dirs for p in Path(d).rglob("*.kt")]
    res = lint(files)
    Path(a.out).write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({"pass": res["pass"], "fix": len(res["failures"]), "info": len(res["info"]), "files": res["files_scanned"]}))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
