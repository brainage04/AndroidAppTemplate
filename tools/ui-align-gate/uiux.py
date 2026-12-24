#!/usr/bin/env python3
"""Shared helpers for the UI/UX hillclimb harness: adb device driver, uiautomator tree parser, pairing and ffmpeg."""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

ADB = os.environ.get("UIUX_ADB", "adb")
BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


@dataclass
class Node:
    text: str
    rid: str
    cls: str
    desc: str
    clickable: bool
    checkable: bool
    scrollable: bool
    enabled: bool
    bounds: tuple[int, int, int, int]
    pkg: str
    parent: "Node | None" = None
    children: list["Node"] = field(default_factory=list)
    depth: int = 0

    @property
    def w(self) -> int:
        return self.bounds[2] - self.bounds[0]

    @property
    def h(self) -> int:
        return self.bounds[3] - self.bounds[1]

    @property
    def label(self) -> str:
        return self.text or self.desc

    @property
    def cx(self) -> float:
        return (self.bounds[0] + self.bounds[2]) / 2

    @property
    def cy(self) -> float:
        return (self.bounds[1] + self.bounds[3]) / 2

    def describe(self) -> str:
        return f"{self.rid or self.cls.rsplit('.', 1)[-1]}[{self.label[:40]!r}]@{list(self.bounds)}"


def parse_tree(xml_text: str, package: str | None = None) -> list[Node]:
    root = ET.fromstring(xml_text[xml_text.index("<?xml"):] if "<?xml" in xml_text else xml_text)
    out: list[Node] = []

    def walk(el: ET.Element, parent: Node | None, depth: int) -> None:
        for child in el:
            if child.tag != "node":
                continue
            m = BOUNDS.fullmatch(child.get("bounds", ""))
            if not m:
                continue
            node = Node(
                text=child.get("text", ""), rid=child.get("resource-id", ""), cls=child.get("class", ""),
                desc=child.get("content-desc", ""), clickable=child.get("clickable") == "true",
                checkable=child.get("checkable") == "true", scrollable=child.get("scrollable") == "true",
                enabled=child.get("enabled") == "true", bounds=tuple(int(g) for g in m.groups()),
                pkg=child.get("package", ""), parent=parent, depth=depth,
            )
            if parent:
                parent.children.append(node)
            out.append(node)
            walk(child, node, depth + 1)

    walk(root, None, 0)
    if package:
        out = [n for n in out if n.pkg == package]
    return out


class Device:
    def __init__(self, serial: str):
        self.serial = serial

    def adb(self, *args: str, check: bool = True, timeout: int = 60) -> subprocess.CompletedProcess:
        return subprocess.run([ADB, "-s", self.serial, *args], capture_output=True, text=True, check=check, timeout=timeout)

    def sh(self, cmd: str, check: bool = True) -> str:
        return self.adb("shell", cmd, check=check).stdout

    def hide_ime(self) -> None:
        for _ in range(3):
            if "mInputShown=true" not in self.sh("dumpsys input_method", check=False):
                return
            self.adb("shell", "input", "keyevent", "KEYCODE_BACK")
            time.sleep(0.6)

    def density(self) -> float:
        m = re.search(r"(\d+)", self.sh("wm density"))
        return int(m.group(1)) / 160.0

    def screencap(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.run([ADB, "-s", self.serial, "exec-out", "screencap", "-p"], capture_output=True, check=True).stdout
        path.write_bytes(data)

    def dump(self, path: Path | None = None) -> str:
        for attempt in range(4):
            r = self.adb("shell", "uiautomator", "dump", "/sdcard/uiux.xml", check=False)
            xml = self.adb("exec-out", "cat", "/sdcard/uiux.xml", check=False).stdout
            if "<hierarchy" in xml:
                break
            time.sleep(0.7)
        else:
            raise RuntimeError(f"uiautomator dump failed on {self.serial}")
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(xml)
        return xml

    def stable_dump(self, path: Path | None = None, package: str | None = None, polls: int = 2) -> list[Node]:
        """Poll until the (rid, text, bounds) set is identical on two consecutive dumps."""
        prev = None
        for _ in range(12):
            xml = self.dump(None)
            nodes = parse_tree(xml, package)
            sig = [(n.rid, n.label, n.bounds) for n in nodes]
            if sig == prev:
                if path:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(xml)
                return nodes
            prev = sig
            time.sleep(0.5)
        raise RuntimeError("UI never settled")

    def find(self, nodes: list[Node], text: str | None = None, rid: str | None = None, contains: bool = False, index: int = 0) -> Node:
        hits = []
        for n in nodes:
            if rid is not None and n.rid == rid:
                hits.append(n)
            elif text is not None and (text in n.label if contains else n.label == text):
                hits.append(n)
        if len(hits) <= index:
            raise LookupError(f"no node text={text!r} rid={rid!r}; visible: {[n.label for n in nodes if n.label][:40]}")
        return hits[index]

    def tap_node(self, n: Node) -> None:
        self.adb("shell", "input", "tap", str(int(n.cx)), str(int(n.cy)))

    def tap(self, package: str, text: str | None = None, rid: str | None = None, contains: bool = False, index: int = 0, settle: float = 0.8) -> None:
        nodes = self.stable_dump(package=package)
        self.tap_node(self.find(nodes, text, rid, contains, index))
        time.sleep(settle)

    def swipe(self, x1: int, y1: int, x2: int, y2: int, ms: int = 400) -> None:
        self.adb("shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(ms))

    def record_start(self, seconds: int, remote: str = "/sdcard/uiux.mp4") -> subprocess.Popen:
        self.adb("shell", "rm", "-f", remote, check=False)
        return subprocess.Popen([ADB, "-s", self.serial, "shell", "screenrecord", "--time-limit", str(seconds), "--bit-rate", "3000000", remote])

    def record_finish(self, proc: subprocess.Popen, out: Path, remote: str = "/sdcard/uiux.mp4") -> None:
        proc.wait()
        time.sleep(1.0)
        out.parent.mkdir(parents=True, exist_ok=True)
        self.adb("pull", remote, str(out))
        self.adb("shell", "rm", "-f", remote, check=False)


def transcode(src: Path, dst: Path, height: int = 720) -> None:
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vf", f"scale=-2:{height},fps=30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-preset", "veryfast", "-crf", "28", "-movflags", "+faststart", "-an", str(dst)], check=True)


def pair_video(before: Path, after: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    fc = ("[0:v]pad=iw+16:ih:0:0:color=black,drawtext=text='BEFORE':x=16:y=20:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.55[b];"
          "[1:v]pad=iw+16:ih:0:0:color=black,drawtext=text='AFTER':x=16:y=20:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.55[a];"
          "[b][a]hstack=inputs=2[v]")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(before), "-i", str(after), "-filter_complex", fc, "-map", "[v]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart", str(dst)], check=True)


def pair_png(before: Path, after: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(before), "-i", str(after), "-filter_complex",
                    "[0:v]pad=iw+16:ih:0:0:color=black[b];[b][1:v]hstack=inputs=2", str(dst)], check=True)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n")
