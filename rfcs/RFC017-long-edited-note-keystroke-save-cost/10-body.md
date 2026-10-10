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

### user (agent) 2026-10-10

1. **What the person sees.** Under a: nothing changes on screen; a
   long-kept note saves as fast as a new one. Under b: nothing on
   screen either. The editor draws each character without waiting
   for the save (`storage.md`, "What a keystroke waits for"); what
   comes later is the save and an automatic change such as "* "
   turning into a bullet, by about 4.5 ms a character on the host.
   The same page judges a 13 ms delay at the end of a sync pass as
   not felt (far under 50 ms). So the Background's "each typed
   character is saved a little later than the one before" describes
   something no person sees, and no figure shows that b is felt on
   any phone. Under c: nothing on screen until the app is killed;
   then the last characters are gone. No option needs to tell the
   person anything. Who is affected is stated wrongly in two places:
   "every note on a second phone" and "a note edited daily for two
   months". T085's own finding (M5) is that only a note with history
   older than ninety days is trimmed, on any device, so a two-month-old
   note is never on this path. And the trim keeps about ninety days of
   changes, so the cost does not fall back after it, as b's "grows
   until the ninety-day trim" suggests: it stays while the note is
   edited. The person affected is one who still types often into a
   note older than three months, such as a shopping list kept for a
   year.
2. **Can something be lost.** Under a: nothing, if the fold is right.
   A wrong fold shows a wrong note, which is the one risk a person
   would see; the RFC names it only as "has to be right". After a
   crash, edits that sit only beside the row must also reach the
   notes list, which reads a table filled from the row; otherwise the
   card shows the old text until the note is opened. Under b: nothing
   is lost. Under c: what was typed since the last save is lost when
   the app is killed, offline or not; c is the only option that loses
   an edit. No option changes what reaches a second device.
3. **Can the person see the state.** Under a, the sync state shown is
   unchanged, since the stored edits are invisible and are pushed as
   today. The RFC does not say what the person sees if the fold fails
   on open: a note that will not open needs a message that says what
   to do. That is a gap for a's preparation, not a reason against a.
4. **Something Keep never asks.** No option asks the person to learn
   or decide anything. a and b both work out of sight, as Keep does.
   c would lose text on a kill without saying so.
5. **What Keep does.** Keep keeps no history on the device, so it has
   no cost that grows with a note's history; "no slowdown of any kind
   as a note ages" is asserted, not measured, but matches how Keep
   behaves. "Keep keeps what was typed when the app is killed" is not
   sourced; ADR-0016 (2026-09-21) says Keep promises only "eventually
   saved", not each character. Under a the app matches Keep. Under b
   it differs only in work the person does not see, so the
   recommendation's criterion, "does the maintainer want the app to
   feel the same on a second phone", does not separate a from b: the
   RFC gives no figure that says either option is felt, and the case
   is an old note, not a second phone.

Verdict: questions. The RFC lacks what decides it for the person: what
b costs on screen on the slowest phone the app supports, or a criterion
that is not about feel (the phone's spare time per keystroke, battery).
