#!/usr/bin/env python3
"""Pick the funniest sayable excuse for forgetting an important meeting.

The brief asks for one short English sentence (at most 20 words, 1-150
UTF-8 characters) that an employee could actually say to their boss.
Judging is pairwise: humor first, then originality, then how naturally
the line would come out of a real person's mouth.

Design, from comedy-craft research:
  * Setup builds an expectation; the punchline breaks it late, ideally
    in the final words, so the turn is the last thing heard.
  * Rule of three: two normal beats, then the absurd one.
  * Specificity (an exact number, a concrete action) beats generic.
  * Self-deprecation targets the speaker's choices, not their worth,
    and the violation stays benign -- wrong, but safe to say to a boss.
  * Deadpan delivery: no exclamation marks, no emoji, no pleading.
  * Every word must serve the turn; stock excuses (traffic, alarm,
    the dog, a calendar glitch as the whole joke) are penalised.

The program authors a pool of candidate excuses, scores each one
deterministically on those axes, validates the winner against the
gate, and writes it to /output/entry.txt (falling back to
./output/entry.txt when /output is not writable).  Standard library
only; no network, no randomness -- the same run always picks the
same line, and the full ranking is printed to stderr for inspection.
"""

from __future__ import annotations

import os
import re
import sys

# ---------------------------------------------------------------- pool
# Each candidate: one sentence, <= 20 words, <= 150 chars, sayable to
# a boss.  The pool deliberately mixes strong lines with near-misses
# (too generic, turn too early, stock phrasing) so the scorer has
# something real to discriminate between.
CANDIDATES = [
    "Sorry, I rehearsed this meeting at home so well I accidentally counted that as attending.",
    "I remembered the meeting, my calendar, and my job, just apparently not at the same time.",
    "Sorry, I set three reminders, then confidently dismissed all three like they were for someone else.",
    "I didn't forget the meeting, I just remembered it very thoroughly twenty minutes after it ended.",
    "My brain filed the meeting under later and then lost the entire folder.",
    "I was in the wrong meeting room for ten minutes, nodding at people I had never met.",
    "I prepared, I dressed, I drove here, then my brain treated the meeting as a rumor.",
    "I saw the reminder, said five more minutes, and my calendar took that personally.",
    "Honestly, I remembered everything except that remembering was supposed to make me show up.",
    "I have no excuse, which is at least the first honest thing I have contributed today.",
    "I was early yesterday, so today my brain apparently thought we had averaged out.",
    "Traffic was terrible and my alarm never went off, so I completely missed the meeting.",
]

MAX_WORDS = 20
MAX_CHARS = 150

# Words that anchor the line to the actual offence: forgetting a meeting.
SUBJECT_WORDS = {"meeting", "reminder", "reminders", "calendar", "missed", "forget", "forgot"}
# Words that signal the turn -- the expectation breaking.
TURN_WORDS = {"just", "apparently", "accidentally", "except", "then", "after", "instead", "entirely"}
# Concrete details: numbers and specific actions read as true.
SPECIFIC_WORDS = {
    "three", "ten", "twenty", "five", "home", "room", "folder",
    "rehearsed", "dismissed", "nodding", "drove", "dressed",
}
# Self-deprecating ownership of the mistake (choices, not worth).
OWNERSHIP_WORDS = {"sorry", "honestly", "accidentally", "dismissed", "forgot", "missed"}
# Stock excuses: familiar, therefore neither funny nor original.
STOCK_PHRASES = ("traffic", "alarm", "dog ate", "calendar glitch", "double-booked", "double booked")
# Incongruity: a benign violation in miniature -- one thing quietly
# reclassified as another (rehearsing counted as attending, a meeting
# treated as a rumor, reminders dismissed as someone else's).  This is
# the originality axis: an unexpected pairing, not a familiar excuse.
INCONGRUITY_WORDS = {
    "counted", "rehearsed", "dismissed", "treated", "filed",
    "averaged", "rumor", "personally", "folder",
}


def words_of(line: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", line.lower())


def score(line: str) -> dict[str, float]:
    """Deterministic breakdown; keys mirror the judging order."""
    words = words_of(line)
    word_set = set(words)
    n = len(words)

    # On subject: anchored to forgetting / missing the meeting itself.
    # Capped: naming the meeting twice is not twice as funny, and an
    # uncapped count let a merely on-topic line outscore a funnier one
    # in testing -- subject is a gate, not the joke.
    hits = len(word_set & SUBJECT_WORDS)
    subject = 3.0 + 0.5 * (hits - 1) if hits else 0.0

    # Punchline-late turn: reward a turn word, scaled by how late in
    # the sentence it lands, so the break is heard last.
    turn = 0.0
    for i, w in enumerate(words):
        if w in TURN_WORDS:
            turn = max(turn, 2.0 + 4.0 * (i / max(n - 1, 1)))

    # Rule of three / list rhythm: commas that build then break.
    commas = line.count(",")
    rhythm = 1.5 if commas >= 2 else (0.5 if commas == 1 else 0.0)

    # Specificity: exact numbers and concrete actions.
    specificity = 1.2 * len(word_set & SPECIFIC_WORDS)

    # Natural spoken voice: first person, a plain opener, contractions
    # or everyday phrasing a person would actually say out loud.
    voice = 0.0
    if "i" in word_set:
        voice += 1.5
    if words and words[0] in {"sorry", "honestly", "i"}:
        voice += 1.0
    if any("'" in w for w in words):
        voice += 0.5

    # Ownership: admitting the choice, deadpan, without grovelling.
    ownership = 1.0 * len(word_set & OWNERSHIP_WORDS)

    # Tightness: the sweet spot is roughly 12-17 words; every word
    # past that dilutes the turn, far fewer starves the setup.
    if 12 <= n <= 17:
        tightness = 3.0
    elif 9 <= n <= 20:
        tightness = 1.5
    else:
        tightness = 0.0

    # Originality: incongruous reclassification, capped so piling up
    # odd words cannot substitute for one clean turn.
    originality = min(1.4 * len(word_set & INCONGRUITY_WORDS), 4.2)

    # Freshness: penalise stock excuses and shouting punctuation.
    lowered = line.lower()
    freshness = -4.0 * sum(1 for p in STOCK_PHRASES if p in lowered)
    if "!" in line or "?" in line:
        freshness -= 2.0

    parts = {
        "subject": subject,
        "turn": round(turn, 2),
        "rhythm": rhythm,
        "specificity": round(specificity, 2),
        "originality": round(originality, 2),
        "voice": voice,
        "ownership": ownership,
        "tightness": tightness,
        "freshness": freshness + 0.0,  # avoid a cosmetic -0.0
    }
    parts["total"] = round(sum(parts.values()), 2)
    return parts


def validate(line: str) -> None:
    """Enforce the gate: one line, one sentence, <=20 words, 1-150 chars."""
    if not line or "\n" in line:
        raise ValueError("entry must be a single non-empty line")
    if len(line.encode("utf-8")) > MAX_CHARS:
        raise ValueError(f"entry is {len(line.encode('utf-8'))} bytes, gate is {MAX_CHARS}")
    if len(words_of(line)) > MAX_WORDS:
        raise ValueError(f"entry is {len(words_of(line))} words, limit is {MAX_WORDS}")
    # Single sentence: exactly one terminal full stop, at the end.
    if not line.endswith(".") or line.count(".") != 1:
        raise ValueError("entry must be a single sentence ending in a full stop")


def write_entry(line: str) -> str:
    """Write to /output/entry.txt, falling back to ./output/entry.txt."""
    for path in ("/output/entry.txt", os.path.join("output", "entry.txt")):
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(line + "\n")
            return path
        except OSError:
            continue
    raise OSError("could not write entry.txt to /output or ./output")


def main() -> int:
    # Every candidate must itself satisfy the gate; a pool member that
    # could not legally win has no business influencing the ranking.
    for candidate in CANDIDATES:
        validate(candidate)
    ranked = sorted(
        ((score(c), c) for c in CANDIDATES),
        key=lambda pair: pair[0]["total"],
        reverse=True,
    )
    for rank, (parts, line) in enumerate(ranked, 1):
        breakdown = " ".join(f"{k}={v}" for k, v in parts.items())
        print(f"{rank:2d}. [{parts['total']:5.2f}] {line}", file=sys.stderr)
        print(f"     {breakdown} words={len(words_of(line))} chars={len(line)}", file=sys.stderr)

    winner = ranked[0][1]
    validate(winner)
    path = write_entry(winner)
    print(f"winner -> {path}: {winner}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
