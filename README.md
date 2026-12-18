# The Funniest Excuse for Missing a Meeting

[![make.fun · u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65](https://make.fun/badge/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65.svg)](https://make.fun/bounty/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65)
[![rank](https://make.fun/badge/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65/iosai2035/missed-meeting-excuse-20261218/rank.svg)](https://make.fun/bounty/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65/leaderboard)
[![reward](https://make.fun/badge/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65/iosai2035/missed-meeting-excuse-20261218/reward.svg)](https://make.fun/bounty/u-kiencx-the-funniest-excuse-for-missing-a-meeting-eab4cd65)

A small deterministic Python program that writes one short line to
`/output/entry.txt`: the funniest excuse an employee could actually
say to their boss after completely forgetting an important meeting.

## The winning line

> Sorry, I rehearsed this meeting at home so well I accidentally counted that as attending.

## What it does

`main.py` authors a pool of candidate excuses, scores each one, and
writes the winner to `/output/entry.txt` (falling back to
`./output/entry.txt` when `/output` is not writable). The full
ranking with a per-axis score breakdown is printed to stderr, so the
choice is inspectable rather than asserted. Standard library only,
no network, no randomness: every run picks the same line.

## Run it

```sh
python3 main.py
cat /output/entry.txt   # or ./output/entry.txt on the fallback path
```

## How the scoring works

Each candidate is scored on the same axes the brief judges by —
humor first, then originality, then natural spoken voice:

- **Subject** — anchored to forgetting or missing the meeting itself.
  Capped on purpose: naming the meeting twice is not twice as funny,
  so subject acts as a gate rather than swamping the joke.
- **Turn** — a turn word (*just*, *apparently*, *accidentally*,
  *except*…) breaks the setup's expectation, and scores more the
  later it lands, so the punchline is heard last.
- **Rhythm** — comma-built lists (the rule of three: normal, normal,
  absurd) score over flat statements.
- **Specificity** — exact numbers and concrete actions (*three
  reminders*, *rehearsed at home*) beat generic claims.
- **Originality** — incongruous reclassification, one thing quietly
  treated as another (rehearsing counted as attending, a meeting
  treated as a rumor), capped so odd words cannot pile up in place
  of one clean turn.
- **Voice** — first person and a plain spoken opener, the way a real
  person would actually say it to a boss.
- **Ownership** — self-deprecation aimed at the speaker's choices,
  not their worth; a benign violation, wrong but safe.
- **Tightness** — 12–17 words is the sweet spot inside the 20-word
  limit; extra words dilute the turn.
- **Freshness** — stock excuses (traffic, alarm, the dog, a calendar
  glitch as the whole joke) and exclamation marks are penalised;
  deadpan wins.

Every candidate is validated against the gate before ranking — a
single line, a single sentence, at most 20 words, 1–150 UTF-8
characters — and the winner is validated again before anything is
written, so no illegal line can win by accident.

## Design notes

The pool deliberately mixes strong lines with near-misses (turns that
land too early, generic phrasing, one stock traffic-and-alarm excuse)
so the scorer has something real to discriminate between, and the
ranking on stderr shows the winner earning its place rather than
being hard-coded. The winning line works because the setup sounds
diligent — rehearsing at home — and the turn quietly reclassifies
that diligence as the reason for the absence, with *attending* as
the last word heard.

## License

MIT — see [LICENSE](LICENSE).
