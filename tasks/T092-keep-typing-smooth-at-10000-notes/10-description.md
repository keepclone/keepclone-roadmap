# Keep typing smooth in an account with 10,000 notes

# Abstract

In an account with 10,000 notes, each keystroke in a note costs 114-151
ms of work on a development computer: seven to nine screen frames, so
typing lags. Only one note changed, yet every open note list, even one
hidden behind the editor, is rebuilt from all 10,000 notes, and the
sync status that follows each keystroke walks all 10,000 again. At
1,000 notes a keystroke fits in one frame, on that computer (9-10.5 ms)
and on a phone (8.5-11 ms, `T094`), so this hits only very large
accounts.

# Context

## The measurement, T027 at 54c2b35 (release, host, ms median of 5)

```yaml
N = 1,000:   steady Edit 9.0 (nothing owed) | 10.5 (one picture owed)
             second OpenView 3.3-4.0; Status 0.86 | 3.4
N = 10,000:  steady Edit 114.2 | 151.1          decodes: 0
             second OpenView 44-48 (a view, two views open)
             Status 15.3 | 55.3; SetPinned 114.6 | 156.6
phone, S23, T094 at dcb097b, N = 10,000:
             steady Edit 100.3 | 138.4
test:        what_a_view_costs_at_scale (T027's toolbox row)
```

Where the time goes at 10,000 (T027's log, "Against the targets"):

```yaml
each open view:   parses 10,000 index entries and projects them,
                  about 45 ms a view (Application::reproject -> project)
the owed list:    Account::notes_with_owed_attachments (B107) parses
                  them again while a picture is owed, 40 ms; it is what
                  one owed picture adds to a keystroke (151 - 114)
the rest of the status, 15.3 ms with nothing owed: the count of
                  pictures not on this device (blobs::not_on_device)
                  is a loop over all 10,000 rows in Rust, though it
                  parses no JSON; the refused list
                  (notes_with_refused_attachments) walks like the owed
                  list while any picture is refused
```

The two views alone are 90 ms of a 114 ms keystroke; with them gone
about 22 ms is left, still over a frame, and the status is most of it.
All three are the same shape: a walk of every note because one note
changed.

## Decided (2026-10-09, preparation under a lead; open to veto in `30-plan.md`)

- **A view updates only the notes that changed.** The database records
  which records were written, as it already empties the note index
  (`storage.md`, "A derived table is invalidated by the database, never
  by its writers"): a new step, 0011, adds a table the triggers on
  `sync_records` fill and a reprojection reads. A view keeps its cards
  and re-projects only those notes; anything it cannot place (a label
  record, a picture's standing, a first draw, an error) still takes a
  full walk. The same path serves a keystroke, a list command and a
  sync step, so the tick while typing gets it too.
- **The three status answers become queries** over
  `note_index_addresses` and the blob tables: the owed list, the
  refused list and the not-on-device count. None walks every note in
  Rust.
- **No `PauseView` message.** It would spare a covered list (`T071`'s
  V7) but not a list on screen, and it is a message and a shell change;
  the incremental view covers both.
- **10,000 notes stays the target.** Google Keep publishes no cap on
  the number of notes, and its users keep thousands.

## Placement: v2.1

At 1,000 notes the keystroke already fits a frame on the host and on
the S23 (`T094`); a person reaching 10,000 notes in version 1's first
weeks is not the case v2.0 is for.

## Neighbours

- `T027` (done): the note index this builds on; a dependency.
- `T093` (backlog): the first note list after sign-in, the other
  10,000 finding. Shares the view's full walk, the index's fill and the
  scale measurement; lands after this task (`30-plan.md`).
- `T095` (backlog): a first sync rebuilds each list per page. Its
  fourth option, "only the page's notes", is what this task builds for
  every sync step.
- `T030` (backlog): a projection that fails is swallowed; an
  incremental one must not widen that.
- `B107` (done): the owed list; `B172` (backlog): the not-on-device
  count's meaning, which this task's query must keep as it is.
- `T071` (done): pauses the list in the shell; its V7 is answered
  above.

# Goal

A steady keystroke at 10,000 notes, with two views open and a picture
owed, costs one frame (16.7 ms) on the host in release, with no loop
over every note in the core's own code on the keystroke's path (a
query the database answers is not such a loop).

# Acceptance Criteria

- `what_a_view_costs_at_scale` at 10,000 prints a steady `Edit` under
  16.7 ms, nothing owed and one picture owed.
- The owed list, the refused list and the count of pictures not on
  this device are queries over the note index's tables; a test pins
  that each matches the per-note walk's answer on a mixed account.
- An open view's cards, and the range each `ViewChanged` names, equal
  a full projection's after keystrokes, list commands, deletes, a
  label change, a picture's upload, a sync step and the trash's seven
  days passing (a test compares the two).
- A view whose update fails keeps its cards, as before, and is whole
  again after the next reprojection that succeeds.
- The core gate in `core/CLAUDE.md` is clean; `application-api.md`'s
  figures are the new ones, and `storage.md` lists step 0011.

# Evidence

- `T027`'s `40-log.md`, the release measurement and "B107's V2: not
  folded", and its `50-result.md` Follow-up (at 54c2b35)
- `T094`'s `50-result.md`, the S23 at 10,000
- `B107`'s result (the owed list)
- `T071`'s `10-description.md` and `30-plan.md` (V7), 2026-09-27
- read at main `eb990918`: `application.rs` (`reproject`, `project`),
  `application/status.rs` (`status_over`), `account/attachments.rs`,
  `keepclone-sync/src/note_index.rs`, `blobs.rs` (`not_on_device`),
  migration 0007
