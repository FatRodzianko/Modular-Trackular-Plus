#!/usr/bin/env python3
"""The text tier's gate: is a firmware only a changed screen text away from one that passed the release tier?

run_tests.py records the source (a git tree, untracked files included) when a release tier passes in full,
and its --tier text asks this module whether the source now differs from that only in string literals of
core/mods that are text for the screen. Anything else is refused, with the reasons, and needs the release tier:

- a change outside core/mods to anything but docs, tools, Markdown, SVG and core/mods/tests;
- in a C or C++ file of core/mods, any change but a string literal's text (tokens compared with comments
  left out, so a comment may change);
- a changed string with % in it (a format), a / or \\ in it or a leading . (a path or a file name), one that
  is an argument of a call that formats, copies or compares (sprintf, snprintf, strcpy, strcmp, memcpy and
  the like), one in sizeof or a char array's initializer;
- an image older than a source file that changed: build it again first;
- no record, or a record whose tree git no longer has (gc prunes trees nothing refers to after two weeks).

    python tools/text_tier.py check <mods.axf> [<diag.axf>]   # what run_tests.py --tier text runs first
    python tools/text_tier.py record                           # what a full release pass does

What the text tier then runs (run_tests.py): the static-init and power-on checks of both images, the screen
test of each mod whose text changed (or its quick test), the memory budget of both images and the mockups'
check. A text that's too long for its label or the frame is what the screen test is for.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "build" / "release_source.json"
CODE = (".c", ".cc", ".cpp", ".h", ".hpp", ".inc")
CALLS = {"sprintf", "snprintf", "vsnprintf", "sscanf", "printf", "strcpy", "strncpy", "strcat", "strncat",
         "strlcpy", "memcpy", "memmove", "memcmp", "strcmp", "strncmp", "strcasecmp", "strncasecmp", "strstr",
         "strchr", "strlen", "fopen", "open", "exists", "remove", "mkdir", "rename"}
TOKEN = re.compile(r'''
    (?P<space>\s+)
  | (?P<line>//[^\n]*)
  | (?P<block>/\*.*?\*/)
  | (?P<string>(?:u8|u|U|L)?"(?:\\.|[^"\\\n])*")
  | (?P<char>(?:u8|u|U|L)?'(?:\\.|[^'\\\n])*')
  | (?P<word>[A-Za-z_][A-Za-z_0-9]*)
  | (?P<number>\.?[0-9](?:[eEpP][+-]|[A-Za-z0-9_.'])*)
  | (?P<op>::|->|\+\+|--|<<=|>>=|<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%&|^]=|.)
''', re.S | re.X)


def ignored(path: str) -> bool:
    return (path.startswith(("docs/", "tools/", "core/mods/tests/", ".claude/")) or
            path.endswith((".md", ".svg")))


def tokens(text: str) -> list[tuple[str, str]]:
    out = []
    for m in TOKEN.finditer(text):
        kind = m.lastgroup
        if kind in ("space", "line", "block"):
            continue
        out.append((kind, m.group()))
    return out


def git(*args: str, env: dict | None = None, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True, input=data,
                          env={**os.environ, **(env or {})}).stdout


def source_tree() -> str:
    """The working tree as a git tree, untracked files included, without touching the real index"""
    with tempfile.TemporaryDirectory() as tmp:
        env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git("read-tree", "HEAD", env=env)
        git("add", "-A", env=env)
        return git("write-tree", env=env).decode().strip()


def newer_than(images: list[Path]) -> list[str]:
    """Source files (not ignored) changed after the oldest image was built: the image may not hold them"""
    built = min(i.stat().st_mtime for i in images)
    names = git("ls-files", "-co", "--exclude-standard").decode().splitlines()
    return [n for n in names if not ignored(n) and (ROOT / n).is_file() and (ROOT / n).stat().st_mtime > built]


def record() -> str:
    tree = source_tree()
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(json.dumps({"tree": tree}, indent=1))
    return tree


def enclosing_call(toks: list[tuple[str, str]], i: int) -> str:
    """The name of the call whose parentheses hold token i, or ''"""
    depth = 0
    for j in range(i - 1, -1, -1):
        t = toks[j][1]
        if t == ")":
            depth += 1
        elif t == "(":
            if depth == 0:
                return toks[j - 1][1] if j > 0 and toks[j - 1][0] == "word" else ""
            depth -= 1
        elif t in (";", "{", "}") and depth == 0:
            return ""
    return ""


def string_problems(path: str, old: str, new: str) -> tuple[list[str], int]:
    """(reasons to refuse, strings changed) for one C or C++ file"""
    a, b = tokens(old), tokens(new)
    shape = lambda ts: [(k, "" if k == "string" else v) for k, v in ts]  # noqa: E731
    if shape(a) != shape(b):
        return [f"{path}: code changed, not only text"], 0
    reasons, changed = [], 0
    for i, ((kind, was), (_, now)) in enumerate(zip(a, b)):
        if kind != "string" or was == now:
            continue
        changed += 1
        where = f"{path}: {was} -> {now}"
        if "%" in was or "%" in now:
            reasons.append(f"{where}: a format")
        if any(c in s for s in (was, now) for c in "/\\") or was[1:2] == "." or now[1:2] == ".":
            reasons.append(f"{where}: looks like a path or a file name")
        call = enclosing_call(b, i)
        if call in CALLS:
            reasons.append(f"{where}: an argument of {call}")
        if call == "sizeof" or (i >= 2 and b[i - 1][1] == "=" and b[i - 2][1] == "]"):  # char x[] = "..."
            reasons.append(f"{where}: its size is used (sizeof or a char array)")
    return reasons, changed


def check(images: list[Path]) -> tuple[bool, list[str], set[str]]:
    """(ok, reasons, the mods whose text changed)"""
    if not RECORD.exists():
        return False, ["no release pass recorded: run the release tier"], set()
    was = json.loads(RECORD.read_text())["tree"]
    try:
        git("cat-file", "-e", was)
    except subprocess.CalledProcessError:
        return False, [f"the recorded tree {was[:10]} is gone (git gc): run the release tier"], set()
    now = source_tree()
    names = [n for n in git("diff-tree", "-r", "--name-only", was, now).decode().splitlines() if n]
    reasons, mods, newest = [], set(), 0.0
    for path in names:
        if ignored(path):
            continue
        f = ROOT / path
        if f.exists():
            newest = max(newest, f.stat().st_mtime)
        if not path.startswith("core/mods/"):
            reasons.append(f"{path}: outside core/mods")
            continue
        if not path.endswith(CODE):
            reasons.append(f"{path}: not C or C++")
            continue
        try:
            old = git("show", f"{was}:{path}").decode("utf-8", "replace")
            new = git("show", f"{now}:{path}").decode("utf-8", "replace")
        except subprocess.CalledProcessError:
            reasons.append(f"{path}: added or removed")
            continue
        bad, changed = string_problems(path, old, new)
        reasons += bad
        if changed:
            mods.add(re.sub(r"Ce$", "", Path(path).stem))
    for image in images:
        if not image.exists():
            reasons.append(f"{image}: missing")
        elif image.stat().st_mtime < newest:
            reasons.append(f"{image.name} is older than the changed source: build it again")
    if not mods and not reasons:
        reasons.append("no text changed since the release pass: nothing for the text tier to test")
    return not reasons, reasons, mods


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "record":
        print("recorded", record())
        return 0
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        ok, reasons, mods = check([Path(p) for p in sys.argv[2:]])
        for r in reasons:
            print("refused:", r)
        print(("text only: " + ", ".join(sorted(mods))) if ok else "needs the release tier")
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
