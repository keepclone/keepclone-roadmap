# Pin, archive or colour a note without a hitch in an account with 10,000 notes

# Abstract

In an account with 10,000 notes, pinning, archiving or colouring a note
costs 34-43 ms of work on a development computer, and the sync that runs
every five seconds while a note is open costs 53-65 ms: two to four
screen frames, felt as a short hitch on each tap and a stall in typing
every five seconds. Most of it, 31-37 ms each time, is the app working
out when the trash next has a note to delete for good, by reading every
note's trash date, though only the notes just changed can move that
time. Keep shows no such hitch, and the cost grows with the account, so
the largest accounts feel it most.

# Context

## The measurement (T092, branch tip 50038e47, release, host)

```yaml
test: what_a_view_costs_at_scale (keystroke_over_a_session.rs),
      two note lists open, median of 5
N = 10,000:
  SetPinned, a closed note:   34-43 ms   (before T092: 135-183 ms)
  SyncPass, the note open:    53-65 ms   (before T092: 165-233 ms)
  steady Edit, the open note: 3.1 ms     (pays no trash read)
N = 1,000:
  SetPinned: 4.3-5.5 ms; SyncPass: 4.7-7.3 ms
the trash read alone, a temporary probe in T092's session:
  31-37 ms per read at 10,000 (one outlier 43.5 ms); 2.9-3.0 ms at 1,000
```

A frame is 16.7 ms. At 1,000 notes both commands fit in one; at 10,000
the trash read alone takes two.

## Where the time goes (read at main b1b0a395)

The trash's next due time is the instant the core names on its schedule
for the shell's clock to send `EmptyDueTrash` (B183, ADR-0013): the
first millisecond at which the oldest trashed note is past its seven
days.

```yaml
the read:   Account::oldest_trash_stamp (core/crates/keepclone-core/
            src/account/notes.rs): a walk of every note through
            checked.notes(), the note index's whole JSON per note,
            for the trash stamp, skipping notes held open or in the
            quarantine
when:       Application::next_trash_due_at (application/trash.rs) runs
            it when the read was marked, from schedule_over
            (application/sync.rs), after every command
marked by:  every command but a keystroke, its undo and its redo
            (application.rs, may_move_the_trash); a note closed
            (editor.rs); a pass step that applied rows (record.rs);
            every pass's end (sync.rs), so every five-second tick
```

The marking is already narrow: a keystroke pays nothing (B183's own
rule). What is left is that each read costs a walk of every note, where
the only notes that can move the instant are those written since the
last read, a note opened or closed, and a note entering or leaving the
quarantine.

## A lead for the preparer, not a decision

The due instant can be kept beside the note index, so the schedule
reads a minimum from a query instead of walking. Each trashed note's
stamp is in the note index already, inside its JSON; a column for it,
filled by the reader that fills the entry, makes the oldest stamp one
`MIN` over the index plus the few notes without an entry, which T092's
change table (`changed_records`, migration 0011) names, as T092's
status queries do. Or the core keeps the minimum in memory and folds in
only the notes the change table says were written since its last read.
Either way the read applies the walk's rules unchanged: a note held
open, or in the quarantine, is not counted.

## Related

- T093 — the first command after the note index is emptied decodes
  every note; it rebuilds the same index this task would read, so a
  column added here is filled by that rebuild too.
- B183 — computes the instant this task finds; its rules (what is named
  when, after an emptying or a failure) stay as they are.

## Where it should go

Placed in no milestone. v2.1's goal admits a task found while working
it only if it loses data or blocks a task already there; this does
neither: nothing is lost and every action completes. Proposed for v4,
which finishes "the surfaces that make the app pleasant to live in",
and is where a preparer would put a hitch felt only in very large
accounts, unless the maintainer admits it to v2.1 after T093, which
works the same index at the same scale. v4's epic list does not name
E04, the epic T092 and T093 sit in; placing it there either adds E04
or moves this task to E14.

# Open questions

1. **Where the due time is kept**: a trash-stamp column on the note
   index, a query over the index's JSON, or a minimum kept in memory and
   brought up to date from the change table. The choice decides whether
   a migration is needed and what the comparison test drives.
2. **Whether the tick's remainder belongs here.** Without the trash
   read, `SyncPass` with the note open still costs about 20-30 ms at
   10,000 notes, more than a frame; the probe put about 12 ms of it in
   the status built at a pass's end. This task as written takes only the
   trash read; the remainder is either a criterion here or a task of its
   own.

# Goal

The schedule finds the trash's next due time without reading every
note: from what the device already keeps, plus the notes written since
it last looked. Pinning, archiving or colouring a note, and the sync
tick, in an account with 10,000 notes pay no walk of every note for it.
The instant named is the one named now, under B183's rules.

# Acceptance Criteria

1. At 10,000 notes, release, host, `what_a_view_costs_at_scale`:
   `SetPinned` on a closed note costs under 16.7 ms, nothing owed and
   one picture owed; the `SyncPass` row, the note open, falls by at
   least the walk's 31 ms. Both rows are reported beside T092's.
2. Reading the due time decodes and parses no note whose index entry
   is current: a test makes every closed note's entry unreadable, pins
   a note and ends a pass, and the read still answers.
3. A test pins the new read to the walk's answer on a mixed account:
   trashed notes inside and past their seven days, one held open, one
   in the quarantine, one written since its entry was taken away, one
   restored, one deleted for good. Removing any one of the walk's rules
   from the new read fails it.
4. `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
   `cargo test` clean; `trash.rs`'s module doc says what the read costs
   now; `application-api.md` carries the new figures; `storage.md`
   lists any migration step.

# Evidence

- T092's `50-result.md`, "Tests" and "Follow-up": the `SetPinned` and
  `SyncPass` rows at 10,000 after T092, and the finding this task
  files.
- T092 session scratchpad,
  `/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`:
  `T092-after-scale-final.txt` (SetPinned 38.6 / 34.0 ms, SyncPass
  55.8 / 53.2 ms) and `T092-after-scale-3.txt` (SetPinned 43.0 / 38.2
  ms, SyncPass 65.3 / 59.3 ms); `T092-probe-after.txt`, the
  `restate ... schedule` lines (32.3-35.3 ms at 10,000 with one 43.5 ms,
  2.9-3.0 ms at 1,000). Session files, not kept; the test reproduces the
  rows.
- The code read at main b1b0a395: `oldest_trash_stamp` walks
  `checked.notes()`; `next_trash_due_at` runs it whenever the read was
  marked.
