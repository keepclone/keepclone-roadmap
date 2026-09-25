# Stop a reopened note typing slower for every edit it still holds

# Abstract

A note keeps every change of the last ninety days in its stored row,
by design: a straggler's delta has to merge (ADR-0040). Opening the
note decodes that whole history into the session, and the session then
pays for it on every keystroke and every read. B109's arm C, a close
and reopen every 400 keystrokes, grows 0.8 µs a keystroke and its Note
read 205 -> 412 µs over 1,600. A shopping list or a journal note edited
a little every day gets steadily slower to type in and to open, for
three months. Keep never gets slower on a note across days.

# Context

## The finding

`B109`'s measurement after its fix, 2026-09-24 (its `40-log.md`, "The
measurement after the fix", arm C; its `50-result.md`, Follow-up):

```yaml
host:     i7-9750H, release, load 2.0-2.2, file-backed SQLite
setup:    20 other notes, one 200-line note open, the notes list open,
          a keystroke every 150 ms of clock; close + open every 400
arm C Edit, µs:  5778  5993  6329  6708  7017   # N = 0..1600
                 slope 0.798 µs/ks, ratio 1.21
arm A (never closed), same run: slope 0.026, ratio 1.01
Note read, arm C: 205 -> 412 µs (0.128 µs/ks); arm A: flat, 202 -> 197
the reopen itself (before the fix, run 3): 1.0 -> 4.3 ms over the run
```

B109 removed the slope of one open session (the picture count decoded
the open note's row on every keystroke). It left this one standing: a
reopened session is built from the grown row, and something the
session does per keystroke and per read then walks what it decoded.
Arm A's session was built before the history existed and stays flat,
which is what isolates the reopen as the cause.

## What a reopen decodes (at e511e93, read from the code)

```yaml
Account::open_note (account/notes.rs)
  stored_note -> engine.read_note -> LoroDocument::from_local
    = opened_over: a blank document importing the stored row whole,
      then an undo manager over it (keepclone-document loro/document.rs)
  the row: a full snapshot back to the horizon, not the frontier
  decode cost: per change held, not per byte (B109: 240 -> 3044 µs
    over 1,600 keystrokes while the bytes grew 7%)
Account::close_note
  drops the session; the engine seals what it owes on the next pass
```

## Why compaction is not the shape

`compact.rs` skips an open note (an undo stack does not survive the
reopen `compact_to` does) and compacts it on the first pass after it
is closed. But `compact_to(horizon)` cuts at `now - 90 days`
(`HORIZON_MILLIS`, `pass.rs`): it drops only what is older than the
horizon. Everything typed in the last ninety days stays in the row
whatever runs at close or at open. Arm C would grow the same with a
compaction between every reopen (read from the code, not measured).

Cutting the row at the frontier instead would make it fast and break
ADR-0040: a delta written on another device inside the horizon, and
pulled after the cut, would be refused `BehindCut` and turn into a
copy. That is the rare case the horizon exists to keep rare. So the
row's history is fixed by the decision, and the question is what a
session does with it.

## What the fix may and may not do

```yaml
may:
  - build the session from something other than the full row, if what
    it writes still merges into the row (the row stays the one that
    carries the history)
  - stop a read or a keystroke in a reopened session walking history it
    does not need
must not:
  - hold an edit only in memory (ADR-0016, 2026-09-21 revision): every
    operation is written and committed before the editor answers
  - shorten the history the stored row keeps inside the horizon
    (ADR-0040)
  - lose what a reopened session must still do: import another
    device's change into the open note, and undo within the session
```

## Where the neighbours stop

```yaml
B109  (done) the slope of one open session; its ignored test
      keystroke_over_a_session.rs, arm C, is this task's harness
B117  the sync pass stalling typing every five seconds (time per tick,
      not per keystroke); lands first: it changes engine.rs's decodes
      (note_rows_decoded) and the same harness file
T053  what a typed character costs in bytes; the same root, the
      history kept to the horizon, measured as size, not time
T027, T040  the per-note constant of a keystroke, flat over a session
```

## What preparation settled (under the maintainer's veto)

- **Not the amount of history: the form it is held in.** At N = 1600
  arms A and C hold the same changes and the same text; A is flat and
  C grows. What differs is how the history got into the session. A
  row opened into a blank document takes Loro's snapshot fast path
  (`loro.rs:643-650`), which leaves the changes as encoded blocks in a
  key-value store, the DAG unparsed and the container state decoded
  lazily (`fast_snapshot.rs:164-276`). Typing on this device never
  creates that form. So the cost grows with the history held in the
  snapshot-decoded form. Which lazy structure a keystroke and a read
  touch is the first measurement's to name. The text's length costs
  both arms the same (the reads walk the text), and the body grows 18%.
- **Not the undo manager, and not a diff per edit.** The undo manager
  does O(1) per commit, its stack is capped and a reopen empties it
  (`undo.rs:538-596`). The kept copy imports each keystroke's delta
  on Loro's linear path, and B109 measured that import as flat.
- **The shape: open the note for editing, not for reading.** The
  session holds the full row, as today. Its changes are taken in as
  updates, which Loro parses and applies the way it does local typing,
  instead of through the snapshot fast path. Every other reader keeps
  the lazy decode. Rejected: a session cut at the frontier (a shallow
  Loro document refuses every delta whose dependencies predate its
  root, `loro_dag.rs:796-835`, so a straggler inside the horizon
  would reset the editor); a cut at close (`compact.rs` already cuts
  at the horizon, and arm C's history is all inside it); Loro's
  `compact_change_store` (it moves a document towards the encoded
  form, `loro/src/lib.rs:1266-1270`, the opposite direction); and
  accepting the cost (the first measurement decides that, by a stop
  rule).
- **The reopen stays linear in the history held.** Decoding the row
  costs about 1.74 µs per keystroke the row holds (B109). Only a
  second stored form could remove that, which is beyond this task and
  filed as a finding. The task only sees that the reopen does not get
  worse than a bound.
- **The target**, against arm A in the same run: arm C's Edit slope is
  at most 0.2 µs/ks and its 1600/0 ratio at most 1.06; its Note read's
  1600/0 is at most 1.1. The same holds for a note compacted past the
  horizon and then reopened every 400 keystrokes. The reopen, and the
  first Edit after it, are at most 2x today's at N = 1200.

# Goal

A note edited across many sessions inside the horizon types and reads
as fast in its last session as in its first. Opening it costs one
decode of what the horizon holds, and no more.

# Acceptance Criteria

- B109's measurement, arm C, splits a reopened session's keystroke and
  read by step. Before changing any step, the task names the one that
  grows in the snapshot-decoded form and stays flat in the form typing
  leaves.
- After the fix, arm C and the compacted-then-reopened arm meet the
  target above, against arm A in the same run. The reopen and the
  first Edit after it are measured, and each is within its bound.
- A guard in the style of B109's fails at the branch point on a note
  closed and reopened with history inside the horizon, and passes
  after.
- A reopened note still does four things. It imports another device's
  change written against a version from before the reopen, inside the
  horizon, and merges it: no `BehindCut`, no `BehindCheckpoint`, no
  copy, no reset. It undoes within its session. It writes every
  operation before it answers. A compacted note keeps its shallow root.
- If the growth is Loro's own and no shape removes it, the finding and
  its figures go into `core/doc/architecture/` as a trap on the reopen,
  and the task says so instead.

# Evidence

- B109's `40-log.md`, "The measurement after the fix", arm C, and
  "Two findings the run shows"; its `50-result.md`, Follow-up. One run
  at load 2.0-2.2; the pre-fix runs (loaded, ±30%) show arm C growing
  as fast as arm A and the reopen growing 1.0 -> 4.3 ms.
- `keepclone-sync/src/compact.rs`: the open-note skip, and the cut at
  `horizon_seconds`; `pass.rs`: `HORIZON_MILLIS` = 90 days.
- `keepclone-document/src/loro/document.rs`: `from_local` ->
  `opened_over` imports the row whole; `compact_to` cuts at the
  horizon.
- ADR-0040 ("The one case that does not merge"): the horizon is what
  keeps a straggler's delta mergeable. ADR-0016, 2026-09-21 revision:
  no edit stays only in memory.
- The shipped app has this whenever a note is edited in more than one
  session within ninety days; no test sees it, which is why it is
  placed before F117 rather than filed as a follow-up.
