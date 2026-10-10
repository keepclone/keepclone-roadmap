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

# Withdrawn by the lead, 2026-10-10

Both agent reviews ended in questions, and the user review's point
stands: the editor draws every character without waiting for the save
(mobile/doc/architecture/editor.md), and the project's written bar for
a keystroke's answer is 50 ms (core/doc/architecture/storage.md after
T055, plan row 5 there), under which a 13 ms delay is already recorded
as not felt. The 2 ms line this question stood on was a lead's default
in T085's plan (row V2), set on an earlier day than the written bar.
The worst measured cell, 4.5 ms on the host and 4.7 ms on the
emulator, is an order of magnitude under the bar, so no figure shows
that a person feels option b. A question the project's own rule
answers is not the maintainer's. T085 finishes under the written bar,
with the override in its veto table, and records the figures and the
rate per change held in storage.md. The storage question itself (a
journal beside the snapshot) is not gone: U017 asks it for opening a
long-edited note, measures on a phone first, and now carries the save
cost's rate too, so the heaviest notes (B224's 2,000 characters a day
gives about 180,000 changes held, 14 to 40 ms on the host by the rate)
are judged there with phone figures. The maintainer has not read this
record; a veto of the override reopens it.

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

### engineering (agent) 2026-10-10

1. **What each option changes.** Under a: no wire or server change,
   so ADR-0001 and the server's slices are untouched. The schema gains
   a table in `keepclone-storage`'s migrations (the next free step;
   H1's "0011" is taken, as T085's result notes). Records: ADR-0040's
   2026-09-26 sentence, as the RFC words it; ADR-0016 r5, because
   `merge_edit` writes the schedule (`due_at`) in the same save as the
   row today (`engine.rs` `merge_edit`), so "ADR-0016 stands since
   every keystroke is still committed" holds only if the append writes
   the schedule in its own transaction too; and `storage.md`'s trap "A
   derived table is invalidated by the database, never by its
   writers", whose triggers fire on a rewrite of `sync_records.document`
   only. A note left with unfolded edits after a kill would be listed
   from an index filled from the row without them, unless the journal
   table gets triggers of its own or the start folds before the first
   walk. `RecordRow` is read or written in nine files of
   `keepclone-sync` (store, engine, apply, seal, fork, rebuild,
   note_index, changed_records, account_records), and the delete paths
   (`forget_record`, `forget_rows_of`, `delete_here`) must take the
   journal with the row; the RFC says "every reader goes through a
   fold" and names none. Under b: a `storage.md` heading, and
   `application-api.md`'s "0.11-0.16 µs a keystroke" line corrected.
   Under c: breaks ADR-0016's 2026-09-21 revision ("no debounce, no
   write-behind"); its rejection is right, since the commit already
   costs 77 µs (`storage.md`) and a removes the export without losing
   an edit.
2. **Core or shell.** Option a is wholly in the core
   (`keepclone-sync` and `keepclone-storage`); no shell changes.
3. **Does a hold its complexity in one scope.** No: it reaches every
   reader and writer of the row in nine files, into code B136 and B147
   also change. It adds no dependency, but a second set of deltas
   stored beside a record, next to `sync_waiting` (ADR-0040's waiting
   deltas, also "beside its record"); the preparation has to keep the
   two names and their rules apart. What the RFC leaves out of a's
   costs: if a sync pass folds every note it reads, a note being typed
   into is folded once a pass, so one full export of the row (about
   4.5 ms on the host at 20,000 held) moves onto the core's thread
   once every five seconds, where a keystroke arriving then waits for
   it. That stays under the 13 ms end-of-pass wait `storage.md` already
   accepts, but it is a cost. The fold on open is then bounded by one
   pass of typing (about 35 keystrokes at 7 a second): 35 imports of
   35-60 µs each (the log's `kept.import`) and one export, which is
   small. A crash between an append and a fold, against ADR-0016's
   power-cut window: a kill loses nothing; a power cut loses the
   transactions since the log was last emptied, as today, and a
   write-ahead log keeps an unbroken prefix, so the file never holds a
   fold without its appends. The fold must delete the journal in the
   transaction that rewrites the row; a journal replayed over a row
   that already holds it is harmless, because importing a change the
   document holds does nothing. The window stays one pass. Not
   grounded: "It is the shape U017 would need too, so one decision
   covers both." U017's cost is decoding the snapshot's held changes on
   open; a journal beside the snapshot leaves that decode as it is and
   adds the journal on top. U017's own candidate shapes (the state
   alone beside the row, a cached editing form, a shorter local
   horizon) are different second forms, so the two decisions are not
   one.
4. **Which test catches a wrong a, on the host.** None is named in
   the RFC; all can run on the host: edits appended, the connection
   dropped without a close (as
   `a_row_written_before_a_kill_is_read_back_from_the_log` does),
   reopened, and the note compared with one that took the same edits
   without a journal; each reader (pull, seal, fork, rebuild,
   compaction, delete) run with a journal present; the notes list
   after a kill showing the journal's edits; and T085's arm re-run,
   which must show the keystroke flat at 20,000 held. The figures
   themselves: the host's 1.7, 2.1 and 4.5 ms match the log's medians
   of 20 runs (1,670, 2,078, 4,477 µs), and the fresh "< 0.4 ms" its
   322-372 µs medians. Two cells do not: the emulator's range is
   3.7-4.7 ms in the log (its figure by the arm's own reading is
   4,741 µs), not 3.7-4.3; and the 0.3 and 0.5 ms at 0 and 1,600 held
   are the first run's largest cells (281, 463 µs), not the reading the
   20,000 column uses. 4,477 / 1,400 = 3.2 is right. The claim that no
   phone is 3.2 times as fast as the host holds by public single-core
   scores (the S23 roughly 1.5 times an i7-9750H, the fastest Android
   chips of 2025-26 roughly 2.5-2.8 times), but only because V8 reads
   the worst pattern: words of 1 is one character typed and deleted,
   over and over. For words of 8 a phone needs 1.5 times the host and
   for words of 40 1.2 times, which the S23 may reach. The RFC should
   say that the stop rests on V8.
5. **What is documented, and how to go back.** Under a: ADR-0040's
   sentence; a `storage.md` heading saying why a keystroke appends
   rather than rewrites, with a trap naming the fold and its readers;
   the derived-table trap extended to the journal. Going back is a
   migration step that folds every journal and drops the table, and the
   fold taken out of each reader; nothing on the wire or the server, so
   it stays inside the core. Under b: the heading V5 names, with the
   figures. Also not grounded: "the only fix that removes the cost
   changes what a device stores". T085's plan put "a Loro upgrade or
   patch" out of scope; it did not rule it out. The trimmed export
   re-encodes every change since the root, where the full export
   reuses blocks already encoded (plan, Analysis), so a fix in the note
   library would remove the cost with no second stored form. That is
   a fourth option (report or patch it upstream; costs: an unknown
   date, or a patched crate to carry), and the RFC should list it or
   say why not.

Verdict: questions. The RFC lacks a's full costs (the schedule and the
derived index in the append's transaction, the per-pass fold on the
core's thread, the delete, fork and rebuild paths), its tie to U017 is
not grounded, and the fix in the note library is missing.
