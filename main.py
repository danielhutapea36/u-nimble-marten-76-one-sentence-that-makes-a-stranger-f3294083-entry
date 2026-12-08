#!/usr/bin/env python3
"""One sentence that makes a stranger smile.

Writes a single warm sentence to ``/output/entry.txt`` for make.fun's
"One sentence that makes a stranger smile" bounty.

The sentence is a small act of reassurance aimed at a stranger: whatever
weighed on them this morning may yet become a story they laugh about by
dinner. Warmth first, a little wit in the turn, and a shape no other entry
in the field uses.

Gate (from the kit RULES.txt): UTF-8 text, 1-280 characters, one sentence,
no links, no wallet addresses.

Usage:
    python3 main.py            # write the entry
    python3 main.py --self-test
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass

# The entry: one sentence, 116 characters, no links, no wallet addresses.
SENTENCE = (
    "Whatever you were worried about this morning, I hope it turns out "
    "to be the kind of story you laugh about by dinner."
)

MAX_CHARS = 280
MIN_CHARS = 1
OUTPUT_NAME = "entry.txt"

# Characters that end a sentence in this entry's language.
TERMINATORS = ".!?"
# Anything that looks like a link or an address must never appear.
FORBIDDEN = (
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"www\.", re.IGNORECASE),
    re.compile(r"\b0x[0-9a-fA-F]{20,}\b"),
    re.compile(r"\b[1-9A-HJ-NP-Za-km-z]{32,44}\b"),
)


@dataclass(frozen=True)
class Verdict:
    """One validation outcome: ok plus a human-readable reason."""

    ok: bool
    reason: str


def sentence_endings(text: str) -> list[str]:
    """Return every sentence-ending mark found in the text."""
    return [ch for ch in text if ch in TERMINATORS]


def check_sentence(text: str) -> Verdict:
    """Validate one candidate sentence against the competition gate."""
    if not isinstance(text, str):
        return Verdict(False, "not text")
    if not text.strip():
        return Verdict(False, "empty or whitespace only")
    if text != text.strip():
        return Verdict(False, "leading or trailing whitespace")
    if len(text) < MIN_CHARS or len(text) > MAX_CHARS:
        return Verdict(False, f"length {len(text)} outside 1-280")
    if any(ord(ch) < 0x20 and ch not in "\t" for ch in text):
        return Verdict(False, "control character present")
    if "\n" in text or "\r" in text:
        return Verdict(False, "more than one line")
    if not any(ch.isalpha() for ch in text):
        return Verdict(False, "no letters")
    endings = sentence_endings(text)
    if len(endings) != 1:
        return Verdict(False, f"{len(endings)} sentence endings, need 1")
    if not text.endswith(tuple(TERMINATORS)):
        return Verdict(False, "does not end with terminal punctuation")
    for pattern in FORBIDDEN:
        if pattern.search(text):
            return Verdict(False, f"forbidden pattern: {pattern.pattern}")
    return Verdict(True, "passes the gate")


def output_path() -> str:
    """Resolve the entry file from MAKEFUN_OUTPUT_DIR (default /output)."""
    base = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(base, OUTPUT_NAME)


def write_entry(sentence: str, path: str) -> bytes:
    """Write the sentence (no trailing newline) and read it back byte-wise."""
    verdict = check_sentence(sentence)
    if not verdict.ok:
        raise ValueError(f"sentence rejected: {verdict.reason}")
    payload = sentence.encode("utf-8")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(payload)
    with open(path, "rb") as handle:
        round_trip = handle.read()
    if round_trip != payload:
        raise IOError("read-back mismatch: file bytes differ from sentence")
    decoded = round_trip.decode("utf-8")
    if decoded != sentence:
        raise IOError("read-back mismatch: decoded text differs")
    # Re-run the gate over the text as read back from disk, so a file
    # that was somehow altered between write and read still fails loudly.
    recheck = check_sentence(decoded)
    if not recheck.ok:
        raise ValueError(f"read-back failed the gate: {recheck.reason}")
    return payload


def self_test() -> int:
    """Run the gate against a battery of good and bad candidates."""
    cases: list[tuple[str, bool]] = [
        (SENTENCE, True),
        ("Minimal.", True),
        ("x" * 279 + ".", True),
        ("", False),
        ("   ", False),
        ("x" * 280 + ".", False),
        ("No terminal punctuation", False),
        ("Two sentences. Really two.", False),
        ("Trailing space. ", False),
        (" Leading space.", False),
        ("Line one.\nLine two.", False),
        ("Tab\tinside.", True),
        ("Control\x01char.", False),
        ("12345", False),
        ("See https://example.com now.", False),
        ("Pay 0x1234567890abcdef1234567890abcdef12345678 here.", False),
        ("What a day!", True),
        ("Really?", True),
    ]
    # Round trip: the chosen sentence must survive write_entry to a
    # scratch directory and come back byte-identical and still on-gate.
    import tempfile

    with tempfile.TemporaryDirectory() as scratch:
        trial = os.path.join(scratch, OUTPUT_NAME)
        written = write_entry(SENTENCE, trial)
        if open(trial, "rb").read() != written:
            print("[FAIL] round trip bytes differ")
            failures += 1
        else:
            print("[ok ] round trip byte-identical")
    failures = 0
    for text, expected in cases:
        got = check_sentence(text).ok
        mark = "ok " if got == expected else "FAIL"
        if got != expected:
            failures += 1
        print(f"[{mark}] expected={expected} got={got} text={text!r}")
    print(f"self-test: {len(cases) - failures}/{len(cases)} cases as expected")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    if "--self-test" in argv:
        return self_test()
    path = output_path()
    payload = write_entry(SENTENCE, path)
    print(f"wrote {len(payload)} bytes to {path}")
    print(f"entry: {SENTENCE}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
