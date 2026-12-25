#!/usr/bin/env python3
"""Fail when a text field would lose what was typed on a rotation, or after Android closed the app in the background."""

import argparse
import re
import sys
from pathlib import Path

FIELD = re.compile(r"\b((?:Outlined|Basic)?(?:Secure)?TextField|InputField)\s*(?=\()")
STATE_ARGUMENT = re.compile(r"\b(?:state|textFieldState)\s*=(?!=)")
OWN_STATE = re.compile(r"\bTextFieldState\s*(?=\()")
REASON = re.compile(r"//\s*typed text:\s*\S")
FUNCTION = re.compile(r"\bfun\s+(?:<[^>]*>\s*)?(?:[\w.<>?*, ]+\.)?(\w+)\s*(?=\()")
CALL = re.compile(r"\b([A-Z]\w*)\s*[({]")
SAVED_STATE = re.compile(r"\brememberSaveable\s*\((?:[^()]|\([^()]*\))*\bTextFieldState\.Saver\b(?:[^()]|\([^()]*\))*\)\s*\{\s*$")
UNSAVED = re.compile(r"\bva[lr]\s+(\w+)\b[^=\n{}]*?(?:\bby|=)\s*remember\s*(?:\([^(){}]*(?:\([^()]*\)[^(){}]*)*\)\s*)?\{\s*mutable\w*StateOf\b(?:<[^()]*>)?\s*(?:\(\s*(true)\s*\))?")
GUARD = re.compile(r"\b(if|when)\s*(?=[({])|\b(\w+)(?:\.value)?\?\.(?:let|run|also)\s*(?=\{)")
ELSE = re.compile(r"\s*\belse\b\s*")
BRANCH = re.compile(r"([^\n;{}]*)->\s*")
LITERAL = re.compile(r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*[\s\S]*?\*/')
PAIRS = {"(": ")", "{": "}", "[": "]"}
SAVED_STATE_LENGTH = 400
SKIPPED = re.compile(r"(?:^|/)(?:build|\.[^/]+|src/(?:test|\w+Test))/")


def without_literals(text: str) -> str:
    """The code alone. Every character keeps its place, so positions and line numbers stay true."""
    return LITERAL.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)


def closing(code: str, start: int) -> int:
    """The position after the bracket that closes the one at `start`."""
    depth, opening, end = 0, code[start], PAIRS[code[start]]
    for at in range(start, len(code)):
        if code[at] == opening:
            depth += 1
        elif code[at] == end:
            depth -= 1
            if depth == 0:
                return at + 1
    return len(code)


def top_level(arguments: str) -> str:
    """The arguments of a call without what is nested in them."""
    kept, at = [], 1
    while at < len(arguments) - 1:
        if arguments[at] in PAIRS:
            at = closing(arguments, at)
        else:
            kept.append(arguments[at])
            at += 1
    return "".join(kept)


def body_after(code: str, at: int) -> str:
    """The function body, block or call that starts at or after `at`."""
    while at < len(code) and code[at] not in "{=(\n":
        at += 1
    if at < len(code) and code[at] == "{":
        return code[at:closing(code, at)]
    end = re.compile(r"\n\s*\n|\n\s*(?:@\w+\s+)?(?:\w+ )*fun ").search(code, at)
    return code[at:end.start() if end else len(code)]


def block_at(code: str, at: int) -> int:
    """The position after the block or the call that starts at `at`."""
    if code[at:at + 1] == "{":
        return closing(code, at)
    line = code.find("\n", at)
    line = line if line >= 0 else len(code)
    bracket = re.compile(r"[({]").search(code, at, line)
    if not bracket:
        return line
    end = closing(code, bracket.start())
    return closing(code, trailing.end()) if (trailing := re.compile(r"[ \t]*(?=\{)").match(code, end)) else end


def holds_at_start(state: str, starts_true: bool, condition: str) -> bool:
    """Whether the condition holds with the state's first value, which it has again after a restart."""
    is_negated = bool(re.search(rf"!\s*{state}\b|\b{state}(?:\.value)?\s*==\s*(?:null|false)\b", condition))
    return is_negated != starts_true


def guarded(code: str, match: re.Match) -> list[tuple[str, str, bool]]:
    """Each condition, the code behind it, and whether that code runs when the condition does not hold."""
    start = match.end()
    if match[2]:
        return [(match[2], code[start:closing(code, start)], False)]
    if code[start] == "{":
        inside = code[:closing(code, start)]
        return [] if match[1] == "if" else [
            (branch[1], inside[branch.end():block_at(inside, branch.end())], False) for branch in BRANCH.finditer(inside, start + 1)
        ]
    end = closing(code, start)
    condition, first = code[start:end], re.compile(r"\s*").match(code, end).end()
    last = block_at(code, first)
    found = [(condition, code[first:last], False)]
    if match[1] == "if" and (other := ELSE.match(code, last)):
        found.append((condition, code[other.end():block_at(code, other.end())], True))
    return found


def problems(sources: dict[str, str]) -> list[str]:
    found = []
    codes = {name: without_literals(text) for name, text in sources.items()}
    functions = []
    for name, code in codes.items():
        for match in FUNCTION.finditer(code):
            body = body_after(code, closing(code, match.end()))
            is_private = bool(re.search(r"\bprivate\b[^\n]*$", code[:match.start()]))
            functions.append((name, match[1], body, code.index(body, match.end()), is_private))
    own = {(name, function) for name, function, *_ in functions}
    shared = {}
    for name, function, _, _, is_private in functions:
        if not is_private:
            shared.setdefault(function, set()).add((name, function))

    def called(name: str, code: str) -> set[tuple[str, str]]:
        """A file's own function hides one of the same name elsewhere."""
        return {target for function in CALL.findall(code)
                for target in ([(name, function)] if (name, function) in own else shared.get(function, ()))}

    calls = {}
    for name, function, body, *_ in functions:
        calls.setdefault((name, function), set()).update(called(name, body))
    asks = {(name, function) for name, function, body, *_ in functions if FIELD.search(body)}
    while more := {function for function, targets in calls.items() if targets & asks} - asks:
        asks |= more

    def report(name: str, at: int, text: str) -> None:
        found.append(f"{name}:{codes[name].count(chr(10), 0, at) + 1}: {text}")

    for name, code in codes.items():
        lines = sources[name].splitlines()
        for match in FIELD.finditer(code):
            if re.search(r"\bfun\s+$", code[:match.start()]):
                continue
            if not STATE_ARGUMENT.search(top_level(code[match.end():closing(code, match.end())])):
                report(name, match.start(), f"{match[1]} has no `state =`. Pass a rememberTextFieldState(), which saves itself.")
        for match in OWN_STATE.finditer(code):
            if SAVED_STATE.search(code[max(0, match.start() - SAVED_STATE_LENGTH):match.start()]):
                continue
            line = code.count("\n", 0, match.start())
            if not any(REASON.search(text) for text in lines[max(0, line - 1):line + 1]):
                report(name, match.start(), "TextFieldState() is not saved. Use rememberTextFieldState(), "
                                            "or say why not on this line: `// typed text: <reason>`.")
    for name, _, body, start, _ in functions:
        unsaved = {state: bool(is_true) for state, is_true in UNSAVED.findall(body)}
        for match in GUARD.finditer(body) if unsaved else ():
            for condition, code, is_else in guarded(body, match):
                if not FIELD.search(code) and asks.isdisjoint(called(name, code)):
                    continue
                for state in sorted(unsaved.keys() & set(re.findall(r"\w+", condition))):
                    if holds_at_start(state, unsaved[state], condition) == is_else:
                        report(name, start + match.start(), f"`{state}` shows a text field and is not saved. Use rememberSaveable.")
    return sorted(set(found))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    project = parser.parse_args().project
    files = {path.relative_to(project).as_posix(): path for path in sorted(project.rglob("*.kt"))}
    sources = {name: path.read_text(encoding="utf-8") for name, path in files.items() if not SKIPPED.search(name)}
    if not sources:
        parser.error(f"no Kotlin sources in {project}")
    found = problems(sources)
    print("\n".join(found), file=sys.stderr, end="\n" if found else "")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
