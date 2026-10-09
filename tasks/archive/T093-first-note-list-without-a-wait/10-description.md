# Open the app without a long wait when the note index is rebuilt

# Abstract

When this device's note index (a table of what each note says, kept so
a note list need not decode every note) is empty while the notes are on
the device, the first command decodes every note in one go before it
answers. With 10,000 notes that takes 1.5-1.6 s on a development
computer and about 0.9 s on a Galaxy S23; the start screen stays up and
every other action waits. In the app this happens on the first launch
after an update whose migration empties the index, and on a device
whose disk was too full to write the index.

# Context

## The measurement, T027 at 54c2b35 and T094 at dcb097b (release)

```yaml
host, ms median of 5:
  N = 1,000:   first OpenView 140.3-151.5 (1,000 decodes)
               second OpenView 3.3-4.0 (0)
  N = 10,000:  first OpenView 1505.9-1616.9 (10,000 decodes)
               second OpenView 44-48 (0)
Galaxy S23 (T094), first OpenView, median of 5 runs:
  N = 1,000:   105 / 91 (nothing owed / one picture owed)
  N = 10,000:  929 / 889
test:          what_a_view_costs_at_scale
```

The phone is faster than the host on this path, not 3-5x slower as
`U017` guessed. A phone slower than the S23 pays more.

## When the whole fill lands in one command (read at main 743eb61b)

The draft named a sign-in, an enrolment and a rejoin. The code says
otherwise:

```yaml
enrolment, a sign-in:  the tables are cleared (enrolment.rs bind,
  sign_out); notes arrive page by page in a record pass, and each step's
  status (restate -> attachments_not_on_device -> note_index::naming)
  fills that page's entries. The longest step of a first sync of
  10,000 notes is 101-162 ms (T095's table), not one 1.5 s wait.
rejoin (same account):  rejoin.rs sets the cursor and a flag per row;
  a flag write keeps an entry (the trigger fires only when the bytes
  change). The re-read rewrites rows page by page, as above.
an emptied index over held notes:  every note is a miss at once. The
  first command that walks the notes fills them all: in the app that is
  Start (its trash sweep and its status walk every note), so the start
  screen waits, then OpenView reads entries. Causes: a migration step
  that empties the index, which storage.md requires whenever Note's
  shape changes; and a disk too full to write entries, where every
  walk decodes the misses again.
```

Nothing has shipped, so no device holds an index to empty yet; the
first release that changes `Note`'s shape will empty it on every device.

## How Google Keep behaves

On a sign-in, Keep's list fills in as the notes download; this app does
the same, page by page. On a launch after an app update, Keep opens
straight onto the list from what the phone holds, with no visible step
of its own. Neither is documented by Keep; this is what ordinary use
shows.

## Decided (2026-10-09, preparation under a lead; open to veto in `30-plan.md`)

- **The fill uses every core instead of being spread over commands.**
  A walk that meets many missing entries decodes the rows on worker
  threads and writes the entries itself, in its own transaction, as
  now. The workers touch no database: the core keeps one writer
  (ADR-0038, "One writer, and what it serialises").
- **Why not pages.** Every answer that needs the index reads every
  note: a list's order, a count, the transfer's free, a new note's
  rank. Over a part-filled index each must either decode the rest
  (the same wait) or answer from part of the notes, which shows a list
  that fills in after an update where Keep shows the whole one, and is
  unsafe for the transfer's free (it forgets pictures no note names).
- **What a view answers does not change**, at any moment. No message
  changes; no migration.
- **The budget is a second at 10,000 notes on the host** for the first
  `Start` and the `OpenView` after it together, the draft's own figure.

## Placement: v2.1

A one-time wait per device and per index-emptying release, about a
second at 10,000 on the S23 and a tenth at 1,000.

## Neighbours

- `T027` (done): the index; a dependency.
- `T092` (ready, lands first): changes the fill's callers; this task
  rebases onto it (`30-plan.md`).
- `T095` (backlog): a first sync's steps; each step's fill gets the
  same speed-up.
- `U017` (backlog): the per-note decode cost this fill multiplies.

# Goal

The first command over an emptied note index answers within a second
at 10,000 notes on the host, the `OpenView` after it included, and
every list, count and walk answers exactly what it answers today.

# Acceptance Criteria

- `what_a_view_costs_at_scale` prints, at 1,000 and 10,000 notes, the
  first `Start` over an emptied index and the `OpenView` after it; at
  10,000 the two together are under one second on the host.
- A walk that fills many entries at once writes the same entries,
  answers the same notes in the same order and counts each note
  decoded once, as filling them one by one does (a test).
- A row that does not decode still fails the walk, and a fill the file
  refuses still fails no read, on the many-entry path too (tests).
- On the browser build (`wasm32-unknown-unknown`) the fill runs one
  note at a time as it does today; the wasm build and the browser
  check pass.
- The core gate in `core/CLAUDE.md` is clean; `storage.md` says how the
  fill runs and when the index is empty over held notes;
  `application-api.md` carries the new figures.

# Evidence

- `T027`'s `40-log.md`, the release measurement (at 54c2b35), and its
  `50-result.md` Follow-up: "The cold fill at 10,000 is 1.5-1.6 s"
- `T094`'s `50-result.md`: the S23's cold fill
- `T095`'s `10-description.md`: a first sync's longest step
- read at main 743eb61b: `note_index.rs` (`notes`, `naming`, `fill`),
  `blobs.rs` (`not_on_device`), `application.rs` (`start`,
  `open_view`, `project`), `application/sync.rs` (`restate`),
  `application/record.rs` (`record_events`), `enrolment.rs` (`bind`,
  `sign_out`), `rejoin.rs`, `engine.rs` (`NoteRowDecodes`), the scale
  arm in `keystroke_over_a_session.rs`
