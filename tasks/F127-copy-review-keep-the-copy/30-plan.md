# Plan

## Analysis

Read at `1e2fb38` (F147 on main).

```yaml
mobile/lib/sync/copy_review_screen.dart
  :33-39    class doc: "Two outcomes and not three" - no core command
  :90-102   _onEvent: Remote NoteChanged for either id re-reads; Local
            ignored ("its own Trash" - becomes "its own writes")
  :183-207  _body: copy gone or trashed -> _NoticeAlone; else _Review
  :210-220  _acknowledge; _deleteTheCopy = trash(copy) then acknowledge
  :222-247  _finish: messenger read before the await; CoreRefused ->
            refusalSentenceFor + stay; other throw -> coreIsGone + stay;
            Done -> pop, no snackbar (the old client had one)
  :255-331  _Review: _compared (:272) is null where the note answered
            NoSuchNote or has trashedAt; Delete the copy only where
            compared != null (:318-326)
mobile/lib/sync/copy_words.dart
  :120-121  keepBothLabel, deleteTheCopyLabel
  :123-133  "There is no third outcome" in the doc comment
  :138      keepTheCopyExplanation - Keep both's sentence where the copy
            stands alone; the name collides with the new outcome
mobile/lib/sync/sync_presence.dart:113-119
            acknowledge = core.acknowledgeNotice, then readNotices (the
            banner learns only by re-reading: no event ends a notice)
mobile/lib/core/core_sync.dart:75-76
            acknowledgeNotice; no keepCopyContent extension yet
mobile/test/support/fake_core_client.dart:18-93  two members: no change
mobile/test/sync/copy_notice_test.dart
  :176-216  Keep both / Delete the copy order tests
  :240-262  a trashed note leaves the copy and Keep both only
  :520-555  _World: answering per Command; no KeepCopyContent arm
mobile/doc/architecture/sync.md
  :76-78 "an adopt command" does not answer; :256-265 two outcomes;
  :274-276, :295-300 the table and Delete the copy's rule; :306-309
  "the only command ... is its own Trash"
```

The core side is done and needs nothing
(`core/crates/keepclone-core/src/application/messages.rs:268-292`,
`core/doc/architecture/application-api.md:1080-1117`):

```yaml
send:     Command.keepCopyContent(copyId:) - generated
          (mobile/packages/keepclone_core/.../messages.dart:593)
refuses:  NoSuchNotice, then for the note and then the copy NoSuchNote /
          NoteInTrash (Failure.noteInTrash is in the bindings :890),
          Internal; a refusal writes and raises nothing
Done:     ViewChanged per moved view; NoteChanged{Local} for the note then
          the copy, each where a session holds it open - the review's
          own sessions, which it ignores; no NoticeRaised, no event that
          a notice ended
DeletedElsewhere: always NoSuchNote(note) - the review already draws
          the copy alone for it (B079), so the outcome is never offered
editor:   not reachable here: the review is pushed from the list's
          banner (copy_notice_banner.dart:47-53), so no editor route is
          open on either note while it runs. F147 covers one anyway
          (rebase, or ViewOutOfDate).
```

**No message change.** The command, its failures and its events are in
the bindings; the shell adds one typed extension over the existing
two-member seam.

**`ADR-0027`.** Not edited by F147 (`git log` on the file ends at
`314f82c`, T056). Its 2026-08-21 revision (:424-430) already decides
this outcome: keep-one resolves onto the original record, "keep mine"
writes onto it and trashes the copy, the copy is always what goes. It
also says the marking is derived and the trash's undo brings it back
(:415-422) — false in the core, where the marking is `sync_notices`, a
device-local row every outcome ends. F127 is the task that offers that
Undo, so it carries the revision below.

## Sequence (SD) — Keep the copy

```text
Person   CopyReviewScreen      SyncPresence     core            list's
  |          (note, copy open)      |              |          SnackBar
  |--Keep the copy-->|              |              |              |
  |                  |--keepCopyContent(copy)----->|              |
  |                  |              |--KeepCopyContent{copy}----->|
  |                  |              |   NoteChanged{Local} x2 (ignored)
  |                  |              |<---Done------|              |
  |                  |              |--Notices---->| (banner drops)
  |                  |<--done-------|              |              |
  |                  |--pop; dispose closes note and copy-------->|
  |                  |--"Copy moved to trash" [Undo]------------->|
  |--Undo---------------------------------------------------------->|
  |                  core.restore(copy)  <---------------------------|
refused NoSuchNote / NoteInTrash (either id): no snackbar; _read()
  again -> copy alone (note) or notice alone (copy), B079's drawings
refused otherwise: refusalSentenceFor, screen stays (_finish as today)
```

## Screen (SC)

```text
lead (by cause) / [The copy] [The note]      side by side >= 600 px
[########## Keep both ##########]  filled    (sentence unchanged)
[          Keep the copy         ] outlined
Your edit becomes the note, and this copy goes to the trash.
[          Keep the note         ] outlined  (deleteTheCopyExplanation)
copy alone (note gone, trashed, DeletedElsewhere): Keep both only
copy gone or trashed: Dismiss this notice (unchanged)
```

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V2 | Labels *Keep both / Keep the copy / Keep the note*: the old client's keep-triple in this shell's nouns; *Delete the copy* is renamed *Keep the note* | keep *Delete the copy* and add *Keep the copy* beside it |
| V3 | *Keep the copy* says "Your edit becomes the note, and this copy goes to the trash." (the old client's sentence, note_copy_text.dart:93); no word on pictures only the note had (the old client said none) | "What the copy has becomes the note, and the copy goes to the trash."; or add "Pictures only the note had are removed." |
| V4 | Both keep-ones pop and say "Copy moved to trash" with *Undo* = `Restore{copy_id}`; *Keep both* pops and says "Both notes kept", no Undo — the old client's three snackbars | no snackbar for *Keep both*, as F115 shipped |
| V5 | Undo does not bring the notice back: the row is gone, and the restored copy stands as after *Keep both* | a core command re-raising it |
| V6 | Once resolved the review closes; nothing "resolved" is shown | a resolved page |
| V8 | *Keep the copy* is **hidden**, not disabled, wherever the note is not compared (gone, trashed, `DeletedElsewhere`), by the one `compared != null` guard *Keep the note* already has; no separate check on the cause | a disabled button with a reason; or a cause check as well (redundant: the note always answers `NoSuchNote`) |
| V9 | Undo after *Keep the copy* is offered, as the old client did (`keepMineOf` + `restore(copyId)`): it takes the copy out of the trash without pictures (they are on the note) and leaves the note's new content — the snackbar names the copy, and that is what comes back | no Undo after *Keep the copy*, since the note's old content does not come back |
| V10 | A refusal naming either note re-reads and redraws, with no snackbar: the redrawn explanation is the sentence, and `refusalSentenceFor` has none for `NoteInTrash` (it would say "Try again") | the snackbar as well; or a new `NoteInTrash` sentence in `sync_words.dart` |
| V11 | `NoSuchNotice` keeps `_finish`'s say-and-stay, as *Keep both*'s refusal does today (`copy_notice_test.dart:498`); the stale screen is filed as a finding | close on `NoSuchNotice` for all three outcomes (F147's suggestion) — changes shipped behaviour |
| V12 | F127 carries the `ADR-0027` revision below | file it as a D task: the gap predates F127 (restoring a deleted copy from the trash already brings no notice back) |

Dropped: V1 (F147's command is the mechanism), V7 (nothing to wait for).

### The `ADR-0027` revision (drafted; dated at execution)

```md
- **<date>** — The review's marking is the notice this device keeps,
  and every outcome ends it; a keep-one's undo brings the copy back,
  not the marking (`F127`).

  The 2026-08-21 revision derived the marking from the two notes — a
  copy marked while its cause was set and it stood out of the trash —
  so restoring a copy from the trash brought its marking back and the
  undo undid the decision. In the core the marking is a notice the
  device that made the copy keeps beside its records, and the review
  reads the notice, not `copy_cause`. Keep both acknowledges it; keep
  the note trashes the copy and then acknowledges it; keep the copy
  writes the copy's content onto the note, trashes the copy and ends
  the notice in one write. A keep-one's undo is the trash's restore,
  and it brings back the copy as a note of its own, as keep both would
  have left it; after keep the copy it comes back without pictures,
  which are the note's now. Re-raising the notice would need a record
  of a decision beside the notes, which is the stored flag that
  revision declined.

  Keep-one still resolves onto the original record in both directions,
  and the copy is always the thing that goes.
```

`revised:` gains the date. §5 and r5 are unchanged; no edge changes.

## Files to modify

```yaml
mobile/lib/core/core_sync.dart         keepCopyContent(copyId), beside
                                       acknowledgeNotice, with its doc
mobile/lib/sync/sync_presence.dart     keepCopyContent: the command, then
                                       readNotices (as acknowledge)
mobile/lib/sync/copy_words.dart        keepTheCopyLabel, keepTheNoteLabel
                                       (renames deleteTheCopyLabel), the
                                       new sentence, the three snackbar
                                       sentences and 'Undo'; the existing
                                       keepTheCopyExplanation renamed
                                       keepBothAloneExplanation; the
                                       "no third outcome" comment goes
mobile/lib/sync/copy_review_screen.dart  the third outcome, the order,
                                       the snackbars, the refusal re-read,
                                       the class and _onEvent comments
mobile/test/sync/copy_notice_test.dart the tests below; _World answers
                                       KeepCopyContent and Restore
mobile/doc/architecture/sync.md        three outcomes; :76-78 goes
doc/adr/0027-fork-detection-and-resolution.md  the revision above
```

## Task checklist

- [ ] Phase 0 — the gate once, for a baseline.
- [ ] Phase 1 — the load-bearing tests below, each seen red.
- [ ] Phase 2 — `core_sync.dart`, `sync_presence.dart`, `copy_words.dart`,
      then the screen. The messenger is read before the await, as
      `_finish` does; the Undo's own refusal is said through that
      messenger, never swallowed.
- [ ] Phase 3 — the `ADR-0027` revision, shown to the maintainer before
      it lands (r5 is user-owned, `doc/adr/00-RULES.md`).
- [ ] Phase 4 — `sync.md`; the gate; each mutation repeated, its red
      output in `40-log.md`.

## Load-bearing tests (mutation a reviewer repeats)

| Claim | Mutation that must turn it red |
|---|---|
| Keep the copy sends `KeepCopyContent{copy-1}` and no `Trash`, `AcknowledgeNotice` or `Edit` | send `Trash(note)` + acknowledge (the old plan); send the note's id |
| it is sent while both notes are open, and both are closed after | close the sessions before sending |
| the three outcomes read Keep both, Keep the copy, Keep the note | swap the two keep-ones |
| after Keep the copy the screen closes and "Copy moved to trash" shows | drop the snackbar |
| its Undo restores the copy | restore `noteId`; drop the action |
| Keep the note's Undo restores the copy | drop the action |
| Keep both says "Both notes kept" and offers no Undo | add the action |
| the banner no longer shows the notice after Keep the copy | drop `readNotices` from `SyncPresence.keepCopyContent` |
| a `DeletedElsewhere` notice offers no Keep the copy | drop the `compared != null` guard around it |
| a note in the trash offers no Keep the copy | guard on `account != null` only |
| `NoteInTrash(note)` redraws the copy alone, with no snackbar | route it to `_finish`'s snackbar; drop the re-read |
| `NoteInTrash(copy)` redraws the notice alone | same |
| `NoSuchNotice` is said, and the screen stays | pop on it |
| the command's own `NoteChanged{Local}` opens nothing again | listen to `Local` as well |
| a refused Undo is said | swallow the throw |

## Boundaries

- Only the seven files above. The banner, `sync_running.dart`,
  `sync_words.dart` (`refusalSentenceFor` included) and every other file
  under `mobile/lib/sync/` stay as they are.
- `_deleteTheCopy`'s two commands and their order stay (renamed only in
  its label); `_acknowledge` stays. `_read`, `_readNote` and the
  `NoSuchNote`-only rule (:149-173) are not changed.
- No Dart code composes the copy onto the note, and none sends `Trash`
  for `notice.noteId`: `KeepCopyContent` is the whole write.
- Nothing under `core/`, `mobile/packages/`, `mobile/test/support/`:
  no message change, no regenerated binding, no fake change.
- `frontend/` is read only: wording is read, nothing imported.
- `T075` moves the sort and layout writes out of `CoreSync`; F127 adds
  beside `acknowledgeNotice` only, and whichever lands second rebases.
  `B107` (ready) edits `sync.md` elsewhere; same rule.
- `ADR-0027`: one appended entry and `revised:`; no earlier entry, edge
  or `binds` changes (`D013` points decisions at this shell).

## Definition of done

```sh
cd mobile && fvm dart format .       # 0 changed
cd mobile && fvm flutter analyze     # No issues found!
cd mobile && fvm flutter test        # green; baseline + the new tests
grep -c "Command.keepCopyContent" mobile/lib/core/core_sync.dart   # 1
grep -rln "keepCopyContent(" mobile/lib        # core_sync, sync_presence,
                                               # copy_review_screen only
grep -n "trash(widget.notice.noteId" mobile/lib/sync/copy_review_screen.dart   # nothing
grep -rn "no third outcome\|and not three" mobile/lib/sync/        # nothing
grep -n "an adopt command" mobile/doc/architecture/sync.md         # nothing
grep -c "F127" doc/adr/0027-fork-detection-and-resolution.md       # 1
cairn adr check                      # no findings
cairn arch check | grep -c "mobile/" # 0
```

## Risks

- **The snackbar outlives the screen**: a messenger read after the pop
  is a dead context; the Undo tests show it.
- **V12 vetoed**: the ADR line of the gate moves to the D task.
