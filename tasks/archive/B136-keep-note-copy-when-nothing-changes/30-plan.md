# B136 — plan

Prepared 2026-10-09 against main 4c3c7f6b, under a lead, without the
maintainer. Read from the code; nothing was built or run. Nothing a
person sees changes, nothing on the wire, no schema step, no message
or binding change.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The fix is in `merge_edit`**, at its `!imported.applied` return. The callers (`edit_note`, `apply_to_note`, `refresh_open_note`) keep writing a document that changed nothing. | One site covers every caller, the ones named and any added later. Since B050, `!applied` there means nothing applied and nothing waits, so the document the merge holds is still the row's decode. | Stop each caller writing when nothing changed (B117's shape for the tick). Three sites, each a rule a new caller must remember, and the refresh cannot tell "nothing arrived" before it decodes. |
| V2 | **A merge that applied nothing to an open record also keeps a document it decoded itself**, taken in for editing (`Kept::held_as`) as an applying merge does. | It is the same line. Without it a note opened and only read, or one a pull just wrote, has no copy, so `nothing_reached` answers no on every tick and the refresh, the counts and the transfer walk decode the row each tick until a keystroke. The editing form is what the next keystroke would build anyway. | Put back only a copy taken from the slot (the Goal as first filed), and file the read-only tick as its own task. |
| V3 | **A no-op merge whose editing form is refused keeps nothing and answers as today** (`Ok(false)`); it does not fail the write. | The write owes nothing, so a cache it could not fill is no failure of it. A row `for_editing` refuses fails the next keystroke today, and still does. | Propagate the refusal, as an applying merge does: the refresh of that note then fails every pass instead. |
| V4 | **`a_write_that_applies_nothing_builds_no_editing_form` is rewritten to the new claim**: a write that applies nothing to an open note keeps a copy in the editing form. Its other half stays a claim: a record nobody holds open builds no editing form. | The test pins the behaviour V2 reverses. Its reason ("builds no editing form to throw away") no longer holds, since the form is kept. | Delete it and rely on the new tests. |
| V5 | **The test layers**: AC1 and AC2 through the application (`application_sync.rs`, a real `SetColour` and the tick helper's shape); AC4 at the account (`account_sync.rs`, beside B117's pull tests); AC3 and V4 in `engine.rs`'s unit tests, beside B050's refusal tests. | Each claim at the boundary that owns it; the ai_confidence reason asked for a real command. | All at the engine: cheaper, but no shell path is shown reaching the line. |
| V6 | **T031's line "apply_to_note's open-session branch writes unconditionally" stays T031's.** | V1 makes the unconditional write cost nothing; whether it is still a code-shape fault is T031's call. | Fold it in here: a second mechanism for the same cost. |

## Held for the maintainer

None. No ADR binds the kept copy (`cairn adr for` both files: ADR-0015,
0024, 0038, 0040, 0042; none speaks of it). No user-visible change.

## Analysis

```text
SD  a write that changes nothing, at 4c3c7f6b

shell/refresh ──write_note(id, session.document())──> SyncEngine
  Writing::records -> merge_edit
    kept.take(id, row bytes)       slot emptied whatever follows
      Some(copy)  -> document = copy
      None        -> document = decode(row)          counted
    import(export_delta(document.version()))
      pending      -> Err(Refused)                   copy dropped (B050)
      !applied     -> return Ok(false)               copy dropped  <- B136
      applied      -> held_as if decoded; write row; keep(copy)
```

Who reaches `!applied` on an open note:

```yaml
copy in the slot (dropped today; a): every write that changes nothing
  after a keystroke: SetColour to the current colour (the editor's
  palette sends the ticked colour again), any meta write to the value
  already there, RemoveLabels of a label not carried (apply_to_note),
  an operation that changes nothing (edit_note).
no copy in the slot (none kept today; b):
  a note opened and not typed into: hold_session fills the session and
    only marks the record open (engine.open); create_note writes before
    it opens, so a new note has no copy either
  a pull wrote the open note's row: the copy describes old bytes
  then every tick: nothing_reached -> no; refresh decodes (read_note),
  imports nothing, writes; merge_edit decodes again, keeps nothing; the
  count after the pass and the transfer's walk (note_index.rs
  open_naming) decode it too
```

Why keeping is safe:

- `imported.applied == false && imported.pending == false`: the import
  changed nothing in `document`, so it is still the decode of
  `record.document`, the bytes it would be keyed to. The row is not
  written, so those bytes stand.
- The copy kept by (b) is keyed to bytes a pull or another writer wrote
  while the session may lack them. `kept_note_is_current` also compares
  the copy's version with the session's (`same_version`), so the
  refresh still reads the row. That is B117's guard for the keystroke
  case (`a_pull_a_failed_refresh_missed_reaches_the_session_after_a_keystroke`);
  AC4 pins it for the no-op write.
- The editing form holds the same version and state as the reader's
  decode (`document.md`, "A note reopened for editing takes its history
  in as updates"); an applying merge already keeps that form keyed to
  the bytes it wrote.
- A transaction that rolls back after a no-op merge leaves the row as
  it was, so the copy still describes it.

## Implementation Strategy

1. In `merge_edit`, on `!imported.applied`: if the merge decoded the
   document itself, take it in for editing; keep it under the row's
   bytes; answer `Ok(false)`. `Kept::keep` already does nothing for a
   record no shell holds open, and `Kept::take` takes nothing then, so
   a closed record's no-op write is unchanged. A refused editing form
   on this path keeps nothing (V3).
2. The pending refusal stays before it, unchanged: a document an
   import left pending is never kept.
3. Docs and doc comments that say a no-op merge keeps no copy become
   true again (Files to Modify).

Rejected on the way: stopping the callers (V1); a separate "fill on
open" through `SyncEngine::open` handing the engine the decoded row
(a public signature change for the read-only half alone, and the pull
case still needs the merge to keep); keeping the reader's decode
rather than the editing form (B118: the copy would carry every piece
the row holds and write them back).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/engine.rs:
  merge_edit: the !applied branch and its comment; the doc comment's
    "Every writer ... leaves a copy that no longer matches" paragraph
    if it reads as if a no-op merge drops the copy
  Kept::held_as doc ("Asked only of a merge that applied something")
  KeptDocuments' doc ("A keystroke's merge takes it and puts back what
    it wrote") where it is no longer the whole rule
  tests: V4's rewrite; AC3's claim
core/crates/keepclone-core/src/account/notes.rs:
  nothing_reached's doc comment (:565-569, "a write that applies
    nothing drops the copy") only; no code
core/crates/keepclone-core/tests/application_sync.rs:  AC1, AC2
core/crates/keepclone-core/tests/account_sync.rs:      AC4
core/doc/architecture/sync.md:
  "An open record's document is kept decoded between keystrokes":
    "Only a keystroke's merge takes it out and puts back what it
    wrote" and "A merge that applied nothing keeps no copy and builds
    no editing form" (:678)
core/doc/architecture/application-api.md:
  "A tick reads the open note from the kept copy": the yaml's
    "next keystroke" entry (:1484-1486) and, if it says the tick needs
    a keystroke first, the paragraph naming the counting tests
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests first and see each red at the base, except AC3 and
   AC4's, which hold at the base and are seen red under a mutation.
   The claims each must prove:
   - **AC1**: on an open note with a copy in the slot, a `SetColour`
     to the colour it has, then a keystroke: no note row decoded.
   - **AC2a**: a note opened through the application and not typed
     into: after one tick, a further tick that moves nothing decodes
     it not at all.
   - **AC2b**: another device wrote the open note; the tick that pulls
     it may decode it; the tick after that, with nothing new and no
     keystroke, decodes it not at all; the session reads the other
     device's text.
   - **AC3**: an open note with a copy in the slot; a local edit
     refused as pending (B050's shallow-past edit); the next write
     decodes the row, and nothing the refused import touched is read
     as the copy.
   - **AC4**: a pull writes the open note; before any refresh, a
     write from the session that changes nothing; the next pass brings
     the pull's text into the session. (B117's version compare is what
     holds it; with (b) the copy describes the row here.)
   - **V4**: a write that applies nothing to an open note keeps a copy
     in the editing form (few pieces over a fragmented row); a write
     to a note nobody holds open builds no editing form.
3. Change `merge_edit` (Strategy 1-2).
4. All of the above green; B117's tick tests
   (`application_sync.rs`, `account_sync.rs`,
   `keystroke_over_a_session.rs`'s guard) and B050's two refusal tests
   unchanged and green.
5. The doc comments and the two architecture pages.
6. The product checks.

## Boundaries

- **`merge_edit` changes only in its `!applied` branch.** The pending
  refusal stays first and keeps nothing; the applying path, `take`,
  `keep`, `describing` and the one-slot rule are untouched.
- **No caller changes** (V1, V6): `edit_note`, `apply_to_note`,
  `refresh_open_note`, `strip_purged_after_pull`, `Writing::records`
  keep what they write and when.
- **`kept_note_is_current` and `nothing_reached` keep their checks**:
  the row's bytes and the version compare. V2 relies on the version
  compare; weakening it is out of scope.
- **A record no shell holds open keeps no copy and builds no editing
  form**, applied or not: `Kept::none()` and `open == false` stay
  inert.
- **No public item of `keepclone-sync` or `keepclone-core` changes**:
  no message, binding, Dart or schema change, and no migration.
- **B117's and B050's existing tests are not edited**; only V4's test
  is rewritten.
- **`sync.md`'s waiting-row trap and "A local edit's import never
  waits" are not edited** (B147 and T089 territory); they stay true.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn context core/crates/keepclone-sync/src/engine.rs
```

No wasm or binding build: no facade signature changes.

Assumptions about the tree, checked before the first edit:

- `merge_edit` is the only place a merge decides to keep the copy, and
  its callers are `checked.rs` `Writing::records`,
  `engine.rs` `write_note_with_blob` and `write_note_removing_blob`
  (all `Kept::editing`), and `account_records.rs` (`Kept::none()`).
- `Kept::keep` is a no-op when `open` is false, and `Kept::take`
  returns `None` then without touching the slot.
- `LoroDocument::import` answering `applied: false, pending: false`
  leaves the document's version and state unchanged.
- `RecordDocument::for_editing` returns a document at the same version
  as its input (`document.md`'s reopen trap).
- `hold_session` calls `engine.open` and nothing that fills the slot,
  and `create_note` writes before `hold_session`.
- The application tick in `application_sync.rs` (`rows_a_tick_decodes`)
  is a pass, a transfer and a keystroke; AC2 needs the same without the
  keystroke.
- The editor's palette sends `SetColour` for the ticked colour too
  (`note_editor_screen.dart`, `_openColours`), and the facade's
  `SetColour` reaches `apply_to_note`.

## Risks

- **A stale copy outlives a pull.** If (b) keyed a copy to bytes the
  session lacks and the version compare did not catch it, the session
  would never see that edit. AC4 is the claim; a mutation that drops
  the version compare must turn it red.
- **A copy left pending.** If the `!applied` branch moved above the
  pending refusal, a refused edit's document would be kept. AC3.
- **The first tick of a read-only note costs more once.** It now
  builds the editing form (B118: about the cost of a decode on a full
  row, 3.4-4.1 ms on a compacted one at 400 keystrokes), which the next
  keystroke would otherwise build. The executor reports the tick
  figures of `keystroke_over_a_session.rs`'s guard before and after;
  a rise there is a finding.
- **A rebase onto in-flight work.** Shared files:
  - `keepclone-sync/src/engine.rs`: T115 (review; `Edited::of_map`,
    `write_map`; not `merge_edit`).
  - `keepclone-core/src/account/notes.rs`: B183 (in progress;
    `sweep_trash`, the trash constant). B136 edits one doc comment.
  - `keepclone-core/tests/application_sync.rs`: B147 (ready; the
    rung's claim) and B183 (its sync tests).
  - `core/doc/architecture/sync.md`: B147 (waiting-row trap), T115
    (sentences made false). B136 edits the kept-copy section only.
  - `core/doc/architecture/application-api.md`: B183 (the command
    table, the trash section). B136 edits the tick trap only.
  B136 rebases onto whichever lands first; none shares a function
  with it.
