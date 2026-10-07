# B113 plan

## Open to veto

| # | Default | Why | Alternative |
|---|---|---|---|
| D1 | "Unchanged" compares `Session::note()` before and after, with `updated_at` set to `None` on both | `Note` is everything the document holds that a screen can draw (title, body lines with marks, ticks and placement, registers, labels, pictures) and is `PartialEq`. The edited time moves on every spent step, so it must be left out | Compare frontiers or the version: they move on a spent step, so they cannot answer. Compare only what the shell draws (labels resolved to chips): needs `Labels` in the session, and would call a restored unknown or trashed id "unchanged" although it was written back |
| D2 | One loop, in `Session::undo` / `Session::redo`; the account passes in the ids no step may put back, and the session strips them after every step | The spent step is the session's problem whatever spent it (strip, untick repair, another device's write); one place defines what a press is, and the playground gets it too | Loop only in `Account::edit_note`: the session's other spent steps stay dead presses. Loops in both (the B101 reviewer's prototype): two definitions of a press |
| D3 | The ids passed are every id ending at a purge (`Account::purged_label_ids`, `account/labels.rs:176`), read once before the press | Same rule as today's `strip_purged_labels` (keyed on the purge, not on resolving to nothing), and read before the rewind as today, so a failing read refuses with the session unmoved | A closure hook the session calls after each step: more general, nothing needs it |
| D4 | A skipped step's write stays in the document and syncs, in the same write as the step below | Loro counts a step as done by the ops it wrote; a committed change cannot be dropped locally (`revert_to` writes more ops). The server sees one more opaque delta, as today | Probe on a fork before writing: the `UndoManager` is bound to its document. Not possible at reasonable cost |
| D5 | A spent step at the bottom of a stack still costs one press: it answers unchanged and the button greys. After a press that skipped a step, the skipped step's redo item sits below the real one, so the last Redo can be such a press | Knowing a step is spent needs running it. The description's AC already accepts this for Undo | Mark a skipped step's redo item through Loro's item meta (`set_top_redo_meta`) and run marked items after a visible Redo: a new `Document` method, covers Redo only. Probe by undo-then-redo: an undo re-inserts text under new ids, so it would rewrite keys and anchors. Rejected |
| D6 | No message change. `Edited.changed` for Undo/Redo now means "the note changed" | The shell ignores `changed` on a rewind: `_rewind` (`mobile/lib/notes/editor/open_note_editor.dart:2073`) reads `canUndo`/`canRedo` and reconciles every time | A reply field naming skipped steps: nobody reads it, and it needs bindings and the mobile gate |
| D7 | No ADR edit | ADR-0039 r9 says undo reverts this device's last operation; the skipped step is still reverted, it only shows nothing. No revision speaks of spent steps | Revise r9 to name the rule: a decision record for an implementation detail |

## Analysis (read at 6107205a; the checkout is on `abdcf19c`, which adds B156's mobile-only commit, so `core/` is identical)

- `Session::undo` / `redo` (`keepclone-document/src/session.rs:553-568`):
  `caret_moved`, one `document.undo()`, `keep_ticked_items_whole`,
  answer Loro's bool.
- `LoroDocument::undo` (`loro/document.rs:723-735`): commit, then
  `UndoManager::undo`. Loro's `perform` (loro-internal 1.16
  `undo.rs:781-948`) pops items until one moves this peer's counter,
  then answers true. A delete of an already missing map key moves the
  counter (`MapDelta::transform` keeps it under `left_prior = true`,
  `undo.rs:1119,1132`, `delta/map_delta.rs:132`), so such a step is
  "done" and pushes a redo item, yet changes no value.
- `Account::edit_note` (`keepclone-core/src/account/notes.rs:380-415`):
  for Undo/Redo it reads `labels_snapshot` first, runs the operation
  (`run_title_or_history`, 171-190, maps `session.undo()` to
  `Edit { changed }`), strips purged ids when `changed`
  (`strip_purged_labels`, 1248-1255), writes the document.
- Three tests pin the dead press (`tests/application.rs`):
  `undoing_a_removal_after_a_purge_puts_no_id_of_the_label_back`
  (3131, asserts `changed: true`),
  `redoing_an_add_after_a_purge_puts_no_id_of_the_label_back` (3180,
  same for Redo), `the_undo_after_a_spent_one_reaches_the_edit_before_it_and_no_id`
  (3201, two presses to reach the title).
- Callers of `Session::undo`/`redo`: `account/notes.rs:186-187`,
  `playground/src/lib.rs:328-332`, tests. `Session::backspace`
  (session.rs:192-198) calls `document.undo()` directly for the armed
  automatic edit.
- The facade (`application/editor.rs:264-285`, `rewind`, `edited`)
  passes `changed` through untouched.

```text
SD  one Undo press over [title step R, label step S], label L purged

 shell    facade.rewind   Account.edit_note        Session            Loro
   |--Undo-->|               |                       |                  |
   |         |--edit_note--->| purged_label_ids()    |                  |
   |         |               |--undo(purged)-------->| before = note()   |
   |         |               |                       |--undo----------->| S: ids back
   |         |               |                       | repair; strip L  |
   |         |               |                       | note() == before |
   |         |               |                       |   and can_undo   |
   |         |               |                       |--undo----------->| R: title back
   |         |               |                       | repair; strip    |
   |         |               |                       | note() != before |
   |         |               |<--changed: true-------|                  |
   |         |               | write_note (S + R in one write)          |
   |<-Edited{changed, can_undo, can_redo}            |                  |
```

```text
SC  the loop, per press (Undo; Redo mirrors it)

 [start] --> step --> Loro answered false ----------> [answer: note != before]
               |
               +--> repair, strip --> note != before --> [answer changed]
                                  --> can_undo false --> [answer unchanged]
                                  --> otherwise -------> step
```

## Implementation Strategy

1. `Session` gains the loop. The public `undo()`/`redo()` keep their
   signatures and pass no ids, so the playground and the document
   tests compile unchanged; a variant taking `&BTreeSet<String>` (the
   ids no step may put back) is what the account calls. Names are the
   executor's. Per step: the document's undo or redo,
   `keep_ticked_items_whole`, then `strip_labels(ids)` (it writes only
   ids the note carries, outside undo, and splits nothing when it
   writes nothing). Stop when Loro answered false, the note differs
   from before the press (D1), or the stack is empty. Answer whether
   the note differs. `caret_moved` once per press.
2. `Account::edit_note` reads the purged ids before the rewind (D3),
   calls the variant, and no longer strips afterwards for Undo/Redo.
   `strip_purged_labels` goes if nothing else calls it (today only
   `edit_note` does). The `NoteOperation::Undo`/`Redo` arms in
   `run_title_or_history` change with it; keep the match exhaustive.
3. Docs: the doc comments on `Session::undo`/`redo` and
   `Account::edit_note`; `document.md` gains a heading and `trap:`
   block in "## Undo" stating that Loro answers true for a step that
   changes nothing, binding `session.rs`, `loro/document.rs` and
   `account/notes.rs`; the strip paragraph (document.md ~1376-1390)
   and the picture paragraph's last sentence (~1354-1358) and
   `application-api.md` (~1796-1803, "the press answers changed and
   shows nothing") say what is true now.

Rejected: comparing per field the step could touch (a list that
drifts as fields are added); a cap on loop iterations (the stack is
finite and Loro answers false when it is empty).

## Files to Modify

```yaml
core/crates/keepclone-document/src/session.rs: the loop, doc comments
core/crates/keepclone-core/src/account/notes.rs: edit_note passes the
  purged ids; the post-step strip and its doc comment go
core/crates/keepclone-document/tests/session.rs (or tests/undo.rs):
  session-level claims 4-6 below
core/crates/keepclone-core/tests/application.rs: the three tests at
  3131-3224 change their claims (below); new ones beside them
core/doc/architecture/document.md: new trap; the two paragraphs
core/doc/architecture/application-api.md: the Labels paragraph
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the claims below as tests; record which are red on the base,
   and with what output.
3. The session loop (step 1 of the strategy).
4. The account change (step 2).
5. Rewrite the three pinned tests to the new claims.
6. Docs (step 3); grep `core/doc` and the two source files for
   "spent", "shows nothing" and "answers changed" and fix each that is
   no longer true.
7. The three core commands; `50-result.md` with evidence per AC.

## Claims the tests must prove

1. Title typed, label taken off, label purged, one Undo: the title is
   back, no purged id is on the note, the reply is `changed: true`.
   Red on the base (the base needs two presses).
2. Label taken off, label purged, nothing below, one Undo: `changed:
   false`, `can_undo: false`, no purged id on the note.
3. Redo after claim 1's press brings back the title edit, with no
   purged id, answering changed; no Redo in the sequence answers
   changed with the note unchanged; the stack ends with `can_redo:
   false`. Label added, undone, purged, Redo: `changed: false`,
   `can_redo: false`.
4. Session level, a step spent by another device's write (for example
   a register set here from nothing and cleared there) is skipped and
   the step below taken by the same press. If that case is not spent
   on Loro 1.16, use another write that spends a step and say which in
   the log.
5. A press over a visible step takes exactly that step, never the one
   below.
6. The skip holds when the clock has moved between the step and the
   press (so the edited time differs): a fixed clock would hide a
   comparison that includes `updated_at`.
7. B112's `the_first_undo_after_a_picture_delete_takes_the_typing`
   still passes.

## Boundaries

```yaml
Session::backspace's armed undo (session.rs:192-198): stays one
  document.undo(); it takes back exactly the automatic edit and must
  never reach further
loro/document.rs: undo, redo, undo_manager, the merge interval and the
  excluded origin unchanged; no new Document trait method (D5)
the strip's rule: keyed on the purge; an id this device does not know
  and a trashed label's id still come back with their undo
  (application.rs an_id_the_labels_record_does_not_know_comes_back_..,
  a_trashed_label_taken_off_comes_back_..)
the labels read before the rewind: a read that fails still refuses
  the press with the session unmoved
adds_a_purged_label and the other writers outside undo (strip_labels,
  write_trash_stamp, add/remove_attachment, write_content): unchanged
application/editor.rs (rewind, edited, Editors) and messages.rs:
  untouched. B111 (review, branch fix/B111-..) changes edited() and
  Editors to hold the caret an edit answers; Undo/Redo answer no
  caret, so it answers no token for them and is not in the way. B160
  changes open/close there; B161 changes refresh_open_note and Editors
refresh_open_note and its reset arm: B157's and B161's
engine.write_note and the kept copy: B136's
bindings, mobile: untouched (D6)
```

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No message change, so no bindings regeneration and no mobile gate.

Assumptions about the tree, to check before the first edit:

- `Session::undo`/`redo` are called only from `account/notes.rs:186-187`,
  `playground/src/lib.rs:328-332` and tests.
- `Note` derives `PartialEq`, and `updated_at` is its only field a
  spent step changes.
- The tests asserting a spent press are the three in
  `tests/application.rs:3131-3224`.
- `strip_purged_labels` has no caller besides `edit_note`.
- The shell's `_rewind` does not read `changed`.

## Risks

- A test clock that never moves keeps `updated_at` equal, so a wrong
  comparison passes every test and fails on a device. Claim 6 guards
  it.
- A refusal from Loro in the middle of the loop leaves the skipped
  steps applied in the session and unwritten, as any refused edit does
  (`D045`). They changed nothing visible.
- Each press reads the note at least twice. For a 20,000-character
  note this is one press, not a keystroke; if a measure says
  otherwise, log it.
- B111 also edits `application-api.md`, in other sections; whichever
  lands second rebases.

## Noticed

- A spent step's write still moves the note's edited time, and so its
  place in an edited-time sort (`application/views.rs:215`), with
  nothing changed. Same before and after this task; U023's area.
