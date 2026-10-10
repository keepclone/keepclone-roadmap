# Should a device keep the edits typed since a note's snapshot beside it, so a keystroke's save stops growing with the note's history?

# Background

What the person sees: nothing, today, on a fresh note. On a note that
came from the server (every note on a second phone) or a note edited
daily for two months, each typed character is saved a little later
than the one before, until the note's history is trimmed at ninety
days. The character appears at once; what comes late is the save, and
any automatic rewrite such as "* " turning into a bullet.

Why: every keystroke writes the whole note's row out. A note's row
holds a snapshot of the note library's document. When that document
has been trimmed (its history cut at the horizon), the library cannot
hand over the stored bytes; it rebuilds the trimmed copy on every
save, and the rebuild takes longer the more changes the note holds.

T085 measured the row's write alone, per keystroke, host i7-9750H,
release, median of the three largest 50-keystroke windows (the plan's
rows V2 and V8). Changes held before the session: 0, 1,600 (one
session's typing) and 20,000 (about 220 keystrokes a day over the
ninety-day horizon):

```text
                                  0 held   1,600 held   20,000 held
fresh note (row holds the whole)  < 0.3 ms   < 0.4 ms      < 0.4 ms
trimmed note, 8-character words    0.3 ms     0.5 ms       2.1 ms
trimmed note, 40-character words                           1.7 ms
trimmed note, 1-character words                            4.5 ms
emulator, trimmed, 8-character words (does not count)      3.7-4.3 ms
```

The trimmed note is the one a second phone holds once the note has
history older than the horizon, and the one a long-kept note becomes
on its own device. A young note arrives whole on a second phone and
stays cheap until its first trim.

The plan's rule: accept the cost when the worst phone cell at 20,000
held is at most 2 ms, an eighth of a frame; stop within 30% of that
line too. The phone would need to be 3.2 times as fast as the host.
No phone is, so the rule says stop. The S23 is not connected this
session; the phone commands stay in T085's 50-result.md for whoever
wants the figure, and nothing here waits for it.

The rule it touches: ADR-0040 (revision 2026-09-26) says what a
device stores is the document's snapshot of what applied, with the
waiting delta beside its record. Option a changes that sentence.
ADR-0016 says no edit stays only in memory; option a keeps it, option
c breaks it.

Google Keep: no slowdown of any kind as a note ages. It is the
reference.

# Discussion

Option a: a journal beside the snapshot. The device appends each
keystroke's small delta to a per-note table in its own transaction;
the row is folded and rewritten when the note closes, when a sync pass
reads it, or when any other writer touches the row. A save then costs
one small export and one insert, whatever the note holds. It is a
second stored form of a note, so every reader of the row goes through
the fold, and the fold on open has to be exact. B109's first plan put
the work at two to three days; it touches the engine's store, seal
and pass code that B136 and B147 also work in, so it is prepared as
its own task, after T085 lands its measurement. U017 asks the same
question for opening a long-edited note (about 1.74 µs per change
held, measured on the host) and would ride on the same shape; one
decision covers both.

Option b: accept it, and write the figures down. On the flagged cases
a keystroke's save takes two to four times the line, growing until
the trim. The person types on; the save and any automatic rewrite lag.

Option c: write less often. Rejected: ADR-0016, and Keep keeps what
was typed when the app is killed.

Recommendation: a, decided together with U017. The one criterion: does
the maintainer want the app to feel the same on a second phone as on
the first? If yes, a. If the lag on the flagged cases is acceptable
for version 1, b, and U017's answer later may still bring a.

What T085 does under each answer: a, the measurement lands and
storage.md records the decision and points at the journal's task; b,
the measurement lands and storage.md records the figures and the
accepted reason with a trap, as its plan's row V5 says; c is not
taken.

# Reviews
