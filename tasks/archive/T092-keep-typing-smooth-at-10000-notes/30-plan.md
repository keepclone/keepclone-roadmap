# T092 — Plan

Prepared 2026-10-09 at main `eb990918`, under a lead, without the
maintainer. Every question below was closed by a default.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The database records which records were written.** Step 0011: a table of changed record ids, filled by triggers on `sync_records` (insert, a rewrite of `document`, delete), read by `reproject`. A view re-projects only the notes it names | The note index already works this way (`storage.md`, "A derived table is invalidated by the database, never by its writers"); every writer is covered, a pull and a fork included, with no writer knowing. One path serves a keystroke, a list command, a record step and the tick | (a) The command names its notes (`notes_written`), anything else walks: no migration, but the tick and every sync step still walk 10,000 notes (a 90 ms stall every 5 s while typing), and a command that writes more than it names leaves a stale list. (b) A `TEMP` trigger and table on the connection: no migration, but blind to a second connection and harder to find. (c) A set kept in `save_record`: a writer that knows |
| V2 | **No `PauseView` message** (`T071`'s V7) | Spares a covered list only, not one on screen; a message and a shell change; V1 makes the covered list cheap anyway | Build it as well: the covered list costs nothing at all, for a message, a binding regeneration and a mobile change |
| V3 | **10,000 notes on the host, in release, is the target**, as written | Keep publishes no cap on the number of notes and its users keep thousands; at 1,000 the frame is already met on the host and the S23 (`T094`), so a 1,000 target leaves no task | 1,000 as the target: cancel this task |
| V4 | **The owed list, the refused list and the not-on-device count all become queries** over `note_index_addresses` and the blob tables | Without the two views about 22 ms of a keystroke is left at 10,000 and the status is most of it (15.3 ms with nothing owed). The refused list walks every note on every keystroke for as long as one picture is refused, which can be for good | The owed list alone, as the draft said: likely misses the frame |
| V5 | **A card input that is not a note row** (the pictures' standing, which `cards.rs` reads) **takes a full walk when it moved**; the trash's seven days are applied to the cards a view holds | A standing moves once per picture attached, uploaded or deleted, never per keystroke; a walk then costs what it costs today | Re-card only the notes naming a moved address: cheaper per upload, more code |
| V6 | **The tick at 10,000 is measured, not a criterion**: one `SyncPass` row joins the scale arm. Its view part is V1's; a part of the tick that still misses a frame for another reason is filed | The task is the keystroke; V1 covers the tick's view part at no extra cost | A tick criterion: widens the task into the record pass's own walks |
| V7 | **A view whose update fails keeps its cards and takes a full walk at its next reprojection** | Today a failed view recovers at the next success; an incremental view that dropped the changed ids would stay stale for good (`T030`: do not widen that) | Close or blank the view: changes what the shell sees |
| V8 | **No phone needed to finish.** The S23 run is an optional Device check | The criterion is the host's; on this path the S23 was faster than the host at 10,000 (`T094`: 100 / 138 ms against 114 / 151) | Require the S23 run at 10,000 before review |
| V9 | **This task lands before `T093`** | `T093` has to say what a view answers while the index is part-filled; that rule sits on the view this task builds | `T093` first: this task rebases onto a paged fill |

Held for the maintainer: none. No ADR changes; the migration and the
`application-api.md` trap edit are inside the documented rules.

## Analysis

What a keystroke runs today (`Application::write_and_follow`,
`application.rs:243`): the write, then `reproject` (`:332`), then
`restate` (`application/sync.rs:403`).

```yaml
reproject:     for every open view, project(sort, filter) (:557):
               Account::notes() reads every held note from the index
               (note_index::notes, a JSON parse per note; the open one
               from its session), labels_snapshot, attachment_standing,
               then admits / order_key / card_of per note and a sort;
               moved_range over the old and new Vec<Card>
restate:       status_over (application/status.rs:60):
  notes_with_refused_attachments  probe, then a walk of Account::notes()
  notes_with_owed_attachments     probe, then a walk of Account::notes()
  attachments_not_on_device       engine -> blobs::not_on_device
                                  (blobs.rs:661) -> note_index::naming:
                                  a Rust loop over every held row, the
                                  addresses read from the index, the
                                  open note from the kept copy
other callers of reproject: record.rs:241 (a record step that applied
               rows, and the pass's end), transfer.rs:203 (pictures
               moved), sync.rs:360, calls.rs:345
```

A card's inputs (`cards.rs`, `card_of`): the note, the label names
(the labels record), the pictures' standing (blob tables), the view's
preview bounds; `admits` also reads the clock for the trash. A note
and the labels record are rows of `sync_records`; the standing is not.

The scale harness (`keystroke_over_a_session.rs`, `scale_arm`, :908)
opens one Notes view twice and types into a note copied 10,000 times
(every copy has the same content and time, so the order is decided by
the id).

## Implementation Strategy

1. **A change journal, step 0011.** A table of record ids written
   since a reprojection last read it, filled by new triggers on
   `sync_records` beside 0007's (0007 is not edited). The sync crate
   owns its meaning and the reads, as `note_index.rs` does; the engine
   offers "the records written since" and "these notes as the index
   answers them" (filling a miss, the open note from its session).
2. **An incremental view.** A view keeps its cards in order with what
   it needs to place one again (its order key). `reproject` reads the
   journal once for all views, and for each view removes, re-places or
   adds each named note. It takes a full walk instead when the journal
   names a record that is not a note (the labels record, the
   settings), when the pictures' standing moved (V5), on a first draw,
   and after a failure (V7). The event's range is the one a positional
   scan of the old and new cards gives: the trap "A card diff, not an
   id diff" still holds, and a card re-projected unchanged raises
   nothing.
3. **The three status answers as queries** (V4), each with the same
   answer as today: the closed notes from `note_index_addresses`
   joined to the held rows, a miss filled first, the open note from its
   session or the kept copy as now. The refused list still leaves out
   trashed notes: read the trash stamp of the few candidate notes only.
4. **Measure** before and after with the toolbox row; add the `SyncPass`
   row (V6).

Rejected on the way: V1's (a)-(c), V2, V5's re-card. A cut-over count
(above how many changed notes a full walk is cheaper) is the
executor's: it cannot change what a view answers.

## Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  step 0011, the journal and its triggers, with the comment 0007 has
core/crates/keepclone-sync/src/note_index.rs (or a module beside it):
  the journal's reads; reading named notes through the index
core/crates/keepclone-sync/src/engine.rs:
  the two engine calls; attachments_not_on_device's query
core/crates/keepclone-sync/src/blobs.rs:
  not_on_device as a query; the walks the transfer uses unchanged
core/crates/keepclone-core/src/account/notes.rs, account/attachments.rs:
  the account's side of the named-note read; the owed and refused
  lists as queries
core/crates/keepclone-core/src/application.rs, application/views.rs:
  reproject and View; project stays as the full walk
core/crates/keepclone-core/tests/application_index.rs (or a new
  application_view_follows.rs): the oracle tests below
core/crates/keepclone-core/tests/application_sync.rs or attachments.rs:
  the three status answers against the walk
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  scale_arm: the SyncPass row (V6); nothing else in the file
core/crates/keepclone-core/tests/storage.rs: a file at step 10 migrates
core/doc/architecture/application-api.md: "The projection, and how a
  range is computed", "What a reprojection costs" (figures, and the
  sentence saying where it goes next), the trap "A card diff ..." (its
  "not acceptable for ten thousand" line), the owed list's figure
core/doc/architecture/storage.md: 0011 in the schema list; the derived
  table trap names the journal beside the index
core/doc/architecture/sync.md, core/doc/slices/sync/sync.md: the table
doc/toolbox.md: the keystroke row's scale sentence names the new row
```

## Task Checklist

1. Check the assumptions below against the tree. Rebase onto whatever
   of B136, T088, T085 and T087 has landed (shared files below).
2. **Measure first.** The toolbox release row, `what_a_view_costs_at_scale`
   only, at the base; and, with a probe that is not committed, a steady
   `Edit` at 10,000 split into its reprojection per view and the
   status's parts. Put both in `40-log.md`. If a part not named in the
   Analysis is a walk of every note, fold it in by V4's rule and log
   it; if it is something else and over 2 ms, report it to the lead
   before going on.
3. Write the tests first (below) and see each that can be red at the
   base go red.
4. Step 0011 and the engine's reads.
5. The incremental view in `reproject`.
6. The three status queries.
7. The `SyncPass` row; the release run after; the figures into
   `application-api.md` and `40-log.md`.
8. Docs (Files to Modify). The gate, the wasm build and the browser
   check (a schema step).
9. Optional phone step for "## Device check" (V8): the toolbox's arm64
   row, `what_a_view_costs_at_scale`, five runs on the S23 as `T094`
   ran it; the steady Edit at 10,000 per run. The emulator does not
   measure timing.

The claims the tests must prove (the executor picks the mutation):

- An open view's cards and each `ViewChanged` range equal what a full
  projection gives (a view opened afresh with the same sort and filter
  is the oracle) after: a keystroke on the open note under each sort;
  a pin, colour, archive, label, trash, restore and delete for good on
  a closed note; a new note; a move under the manual order; a label
  rename, trash and purge; a picture attached and uploaded; a record
  step that pulls an edit, a new note and a deletion; a fork's reset
  and copy; the trash's seven days passing before a command.
- A keystroke re-projects no note but the one typed into: no note row
  decoded (as T027's C1 already pins) and no note read from the index
  but that one (the executor picks how to observe it).
- A view whose update failed is whole again after the next
  reprojection that succeeds (V7).
- A disk too full to write still updates the views (the journal's read
  must not need a write that can be refused, or must survive one).
- A file at step 10 migrates to 11 and keeps the 0007 triggers working.
- Each of the owed list, the refused list and the not-on-device count
  equals the per-note walk's answer on one account holding: an indexed
  note, a note with no entry yet, the open note, a trashed note, a
  tombstoned or deleted note, two notes naming one address, and an
  address that is not well formed.

## Boundaries

- No change to `messages.rs`: no `Command`, `Reply`, `CoreEvent` or
  `Card` field; no binding regeneration; nothing under `mobile/` or
  `frontend/`. `application-api.md` already says nothing on the
  surface changes.
- Do not edit step 0007 or any committed step; 0011 follows them. If
  another task took 0011 first, take the next number and log it.
- Keep `View` holding cards, and `Card`'s `PartialEq` whole (the trap
  "A card diff, not an id diff").
- At most one `ViewChanged` per open view per command or step, as now.
- `project` stays the full walk, used for a first draw and every
  fallback; `OpenView`'s cost is `T093`'s, not this task's.
- The note index's fill, its savepoint and `walked`'s retry are not
  changed; the open note is still never read from or written to the
  index.
- The not-on-device count keeps its meaning, deleted pictures included
  (that is `B172`'s); the owed and refused lists keep B107's and F135's
  rules (trashed in the owed list, out of the refused one).
- The transfer's walks (`free_unnamed`, `addresses_notes_name`) and
  the record pass's own work are not this task's.
- `keystroke_over_a_session.rs`: only `scale_arm` and its output; the
  guards (`T088`) and the Loro arms (`T085`) are left alone.

## Definition of done

Product checks (`doc/toolbox.md`):

```yaml
- cd core && cargo fmt --check
- cd core && cargo clippy --all-targets -- -D warnings
- cd core && cargo test
- the keystroke_over_a_session release row (what_a_view_costs_at_scale)
- cd core && wasm-pack build bindings/wasm --release --target web
- node core/bindings/wasm/check/check.mjs --browser chromium
- cairn arch check
```

Assumptions about the tree (checked before the first edit):

- `reproject` is the only place views are rebuilt after `OpenView`,
  with four callers besides `write_and_follow` (Analysis).
- A keystroke rewrites the open note's `document`, so a trigger sees
  it; the labels record is a row of `sync_records`.
- `card_of`'s inputs are the note, the label names, the standing and
  the bounds; nothing else a card shows comes from outside those.
- The latest migration step is 0010, and the browser check reads the
  latest step from the crate (T091), so no constant moves.
- `note_index_addresses` holds addresses only for notes with an entry;
  a tombstoned row may keep its entry, so a query joins the held rows.

## Risks

- **A card input this plan missed** leaves a list stale with no error.
  The oracle test over every writer is what shows it; a missed input
  shows as a mismatch there.
- **The journal grows** if nothing reads it (no view open, the browser
  build, where `Application` is not compiled). Keyed by record id it
  stays at most one row per record; the executor confirms.
- **What is left of the status at 10,000 after V4 still misses the
  frame** (`account.status()`, the schedule). Step 2's split shows it
  before any code is written.
- **Shared files.** `T093` (note_index.rs, the full walk, scale_arm,
  application-api.md's cost table, storage.md); `B136` (in review:
  engine.rs, application_sync.rs); `T088` (in progress) and `T085`
  (ready): keystroke_over_a_session.rs and the toolbox row; `T087`
  (ready): engine.rs; `B172`: blobs.rs `not_on_device`; `U017`: a
  storage decision that may want a step number. This task rebases onto
  each that lands first.
