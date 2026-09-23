# Plan

## Analysis

```yaml
mobile/lib/sync/copy_review_screen.dart
  _body:185-193       Delete the copy only where the note read
  _deleteTheCopy:207  core.trash(copyId), then presence.acknowledge(copyId)
  _finish:212-237     refusal -> snackbar, screen stays; success -> pop,
                      no snackbar and no undo (the old client had both)
  _readNote:127       only NoSuchNote is gone; a trashed note reads live
mobile/lib/sync/copy_words.dart:80-98 and the screen's comment :33-38
                      both say there is no third outcome
core today:  Trash re-stamps TrashedAt (Done even if trashed); Restore is
             the undo; AcknowledgeNotice removes a device-local row and
             syncs nothing; OpenNote/Note succeed on a trashed note, and
             Note has no trashed flag
```

Two commands suffice; atomicity is not what is missing. A pass cannot
touch the device-local notice, and the half state (note trashed, notice
standing) is "the note was trashed elsewhere". What is missing is that
the review cannot **see** it: a message, `Note.trashed`.

## The core task this depends on (to be filed; runs-alone slot)

```yaml
title:  Say on a note whether it is in the trash
change: messages.rs Note gains `pub trashed: bool`, from Standing's
        trashed_at, as Label.trashed already is; bindings regenerated;
        every Dart `Note(` in mobile/test gains it (status_fixture.dart,
        note_fixture.dart, trash_screen_test.dart, support/golden_path.dart)
gate:   cd core && cargo fmt --check; cargo clippy --all-targets
        -- -D warnings; cargo test; the binding rows of doc/toolbox.md
order:  after F125, which holds the slot
rejected: an atomic KeepTheCopy{copy_id} - closes a crash window between
        two local commands and leaves the other-device case blind
```

## Sequence (SD) — Keep the copy

```text
Person      CopyReviewScreen        core                 SnackBar (list)
  |--Keep the copy-->|                |                        |
  |                  |--Trash(note)-->| TrashedAt stamped      |
  |                  |<----Done-------|                        |
  |                  |--AcknowledgeNotice(copy)-->| row gone    |
  |                  |<----Done-------|                        |
  |                  |--pop, show "Note moved to trash" [Undo]->|
  |--Undo------------------------------------------------------>|
  |                  |    Restore(note) <-----------------------|
Trash refused: no acknowledge, the refusal said, the screen stays.
Killed after Trash: banner again at launch; the note reads trashed,
so the review shows the copy alone and Keep both.
```

## Screen (SC) — the old client's layout, this shell's words

```text
+-----------------------------------------------+
| <-  The kept copy    |  This device was away... |
| +-------------------+  +-------------------+  |  side by side
| | The copy          |  | The note          |  |  >= 600 px,
| | What this device  |  | The version the   |  |  stacked below
| | had ... / text    |  | account has / text|  |
| +-------------------+  +-------------------+  |
| [############ Keep both ############] filled  |
| Both stay as separate notes, ...              |
| [           Keep the copy           ] outlined|
| The copy stays as your note, and the note ... |
| [           Keep the note           ] outlined|
| The copy goes to the trash, and the note ...  |
+-----------------------------------------------+
note gone or trashed: one card, the alone sentence, Keep both only;
copy gone: unchanged (Dismiss this notice).
```

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V1 | Keep the copy = `Trash(note)`, then `AcknowledgeNotice(copy)`, with an `ADR-0027` revision (Phase 3) | a core command writing the copy onto the note — the old mechanics, a large core task |
| V2 | *Keep both / Keep the copy / Keep the note*: the old client's keep-triple in this shell's nouns; *Delete the copy* is renamed | keep *Delete the copy*, add *Delete the note* |
| V3 | "The copy stays as your note, and the note goes to the trash." No history sentence: delete forever already says "with its history" | add "its earlier history stays with it in the trash" |
| V4 | Both keep-ones pop and show "Note moved to trash" / "Copy moved to trash" with *Undo* (`Restore`), as the old client did; *Keep both* shows nothing | no snackbar, as F115 shipped |
| V5 | Undo does not bring the notice back: the row is gone, so both notes stand as after *Keep both* | a core command re-raising it |
| V6 | Once resolved the review closes; nothing "resolved" is shown | a resolved page |
| V7 | F127 waits for the core task | ship first; the half state compares against a trashed note |

## Files to modify

```yaml
mobile/lib/sync/copy_words.dart          labels, sentences, snackbars, Undo
mobile/lib/sync/copy_review_screen.dart  third outcome, snackbar, trashed
mobile/test/sync/copy_notice_test.dart   the tests below
mobile/doc/architecture/sync.md          three outcomes; :74-76 goes
doc/adr/0027-fork-detection-and-resolution.md  one dated revision entry
```

## Task checklist

- [ ] Phase 0 — the core task is merged; the gate run once for a baseline.
- [ ] Phase 1 — the load-bearing tests below, each seen red.
- [ ] Phase 2 — `copy_words.dart`, then `copy_review_screen.dart`; the
      messenger is read before the pop, as `_finish` already does.
- [ ] Phase 3 — the `ADR-0027` revision, dated at execution and shown to
      the maintainer before it lands (its rationale is user-owned,
      `doc/adr/00-RULES.md`): keep-one runs both ways; keeping the copy
      trashes the note, whose past the copy's `forked_from` still names
      and which dangles only on a delete forever; the 2026-08-23
      exemption holds for keeping the note. Earlier entries untouched.
- [ ] Phase 4 — `mobile/doc/architecture/sync.md`; the gate; each
      mutation repeated, its red output in `40-log.md`.

## Load-bearing tests (mutation a reviewer repeats)

| Test | Mutation that must turn it red |
|---|---|
| Keep the copy trashes the note and then acknowledges, in that order | swap the two awaits; trash `copyId` for `noteId` |
| a refused trash of the note acknowledges nothing, and the screen stays | acknowledge before the trash |
| a note in the trash leaves the copy alone, with Keep both only | drop the `trashed` check |
| neither keep-one is offered where the note answers `NoSuchNote` | drop the `account != null` guard |
| Keep the copy's Undo restores the note | restore `copyId`; drop the action |
| Keep the note's Undo restores the copy | restore `noteId` |
| the three outcomes read in the old client's order | swap the two keep-ones |

## Boundaries

- Only the five files above. The banner, `sync_presence.dart`, the clock
  and every other file under `mobile/lib/sync/` stay as they are.
- No core change on this branch: `Note.trashed` is its own task. No edit
  under `mobile/lib/core/`, `mobile/test/support/` or `mobile/packages/`.
- `frontend/` is read-only: wording is read, nothing imported.
- Not the editor, settings or the list: `F119`, `B070`, `F121`. `F130`
  (ready) names `copy_notice_test.dart`; whichever lands second rebases.
- `ADR-0027`'s `binds` stay (`D013` points decisions at this shell). No
  `F061` count: the core counts no fork descendants.

## Definition of done

```sh
cd mobile && fvm dart format .       # 0 changed
cd mobile && fvm flutter analyze     # No issues found!
cd mobile && fvm flutter test        # green; baseline + the new tests
grep -c "keepTheCopyLabel" mobile/lib/sync/copy_words.dart       # 1
grep -rn "no third outcome\|not three" mobile/lib/sync/          # nothing
grep -n "adopt command" mobile/doc/architecture/sync.md          # nothing
cairn adr check                      # no findings
cairn arch check | grep -c "mobile/" # 0
```

## Risks

- **Shipping before the core task** (V7 vetoed): the half state compares
  against a trashed note, and *Keep the note* there trashes both. The
  trashed-note test is what shows it closed.
- **The snackbar outlives the screen**: a messenger read after the pop is
  a dead context; the two undo tests show it.
