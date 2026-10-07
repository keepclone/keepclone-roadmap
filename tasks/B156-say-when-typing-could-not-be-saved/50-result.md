# B156 result

## Commit

Committed by this session on `fix/B156-say-when-typing-could-not-be-saved`
(base main `37bf1931`), with the maintainer's permission passed on by the
v2.1 lead. The lead took over: the status changes (`task start`,
`task review`), the store commit of this log and result, and the device
check (none this round).

```text
fix(editor): lock a note the core could not save, and say so

An act the core refused for a reason no read cures - a full disk,
Internal - led to one read. The read answers the open session, which
holds the unstored text, so the field looked kept, every later
keystroke was refused the same way, and closing the note lost it all
without a word.

Any refused act that is not a read's to cure nor the account's now
locks the editor with no read: the fields keep the text to copy out,
the case is logged once at severe, and the screen says "This note
could not be saved, so it cannot be edited." A read already in flight
when the lock lands does not take it away.

Closes B156
```

## Summary

A third cause of the editor's one lock: `writeRefusal`. `_afterRefusal`
now decides in one exhaustive switch (`_readAnswers`): the refusals a
read cures and the account's still lead to one read, exactly as
before; the default arm locks through `_cannotWrite`, with no read. No
arm names `Failure_Internal`. `_reconcileNow` draws nothing when the
write lock landed while its read was out. The screen's lock sentence
learns the write case. Where to look first: `_afterRefusal`,
`_readAnswers`, `_cannotWrite` and the guard in `_reconcileNow`
(`open_note_editor.dart`).

## Acceptance Criteria

| Criterion | Evidence |
|---|---|
| A keystroke's `Edit` refused `Internal` locks: `acceptsEdits` false, no further `Edit`, no read, the field shows what was typed, `refusedAnAct` true. Red at the base | `a write the core will not store locks the editor` / "a keystroke refused as a fault locks the editor, keeps what was typed, and sends nothing more" (also checks the region cleared), plus the title and checklist-row twins. At the base the read repainted (B152's test pinned `body.text == 'Oat milk'`); under the mutation "default arm back to a read" all three are red (40-log.md) |
| The same for a mark, a checklist operation, an undo, a pin, a picture's attach | five tests in the same group; the undo and pin ones also check no read; the picture's refusal is answered to the pick (`isA<Failure_Internal>`), nothing throws. All red under the default-arm mutation |
| A read in flight when the lock lands does not take it away | "a read in flight when a button act locks the editor neither takes the lock away nor draws its answer"; red only under the guard-removed mutation (line 2680, after the release) |
| One burst, one keystroke `Internal`, others `ViewOutOfDate`: locked, no read, every keystroke kept. Red at the base | "a burst in which one keystroke is refused as a fault and the rest for their view locks, and the field keeps all of it", both orders. B152's base test "a burst holding a keystroke refused otherwise is repainted" pinned the repaint; that test now claims OffsetOutOfRange only. Red under the default-arm mutation |
| Widget: the sentence once, and again on a tap on the locked note | `a note the core could not save locks in place and says why`: said once with the lost clause; again on a tap on the field and on the greyed Pin; without the clause after a refused caret move. All three red at the base and under the "sentence's write case dropped" mutation |
| Read-cured refusals and `NoAccount` still read once; B133, B142, B152 tests pass, save B152's Internal claim | "a keystroke refused for what a read cures is read, and the editor takes the note the read draws" (ViewOutOfDate, NoteNotOpen, OffsetOutOfRange, NoteInTrash — the last with the note in the trash, as the real core refuses it, so the trash lock and no write lock; red when those arms lock). B133's NoAccount test unedited and green. B152's two Internal claims turned: the single-keystroke test now claims OffsetOutOfRange alone, the burst test OffsetOutOfRange; the Internal halves moved into the new group as the lock |
| `editor.md`'s lock section names the refused write as the third cause; its act row no longer says one read whatever the failure | heading now "A read no second read cures, a write the core will not store, or a core that does not answer, locks the editor"; a "third cause" paragraph; the act row lists which refusals read and that anything else locks. `grep -c "one read, whatever the failure" mobile/doc/architecture/editor.md` → 0 (1 at the base) |
| The mobile gate is clean; nothing under `core/`, `mobile/packages/`, `mobile/lib/core/` changes | Tests below. `git diff --stat 37bf1931 -- core/ mobile/packages/ mobile/lib/core/ mobile/lib/sync/ frontend/` → empty |

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  writeRefusal (field, public getter); unreadable reads three causes;
  _afterRefusal splits on _readAnswers (read-cured, the account's,
  default: _cannotWrite); _cannotWrite logs the case once at severe
  and locks; _show clears it; _reconcileNow's guard; _rewind and
  _changed pass carriedAnAct so a refused undo or meta write is said
  lost under this lock; docs of the fields and paths it touches,
  addLabel, _picture and _changed included (a refusal leads to the
  read or the lock _afterRefusal picks)
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead takes notSaved; the sentence "This note could not
  be saved, so it cannot be edited."
mobile/lib/notes/editor/note_editor_screen.dart:
  hands writeRefusal to the sentence; _followTheLock's doc
mobile/test/notes/editor/open_note_editor_test.dart:
  group 'a write the core will not store locks the editor' (16
  tests); B152's two Internal claims turned; the fake gains
  refusesTheNextOf (refusals queued per command kind)
mobile/test/notes/editor/note_editor_screen_test.dart:
  group 'a note the core could not save locks in place and says why'
  (3 tests)
mobile/doc/architecture/editor.md, mobile/doc/slices/editor/editor.md:
  the lock section (heading, act row, third cause, sentence), the
  `refused` reconcile row, the burst paragraph, the Command.start
  paragraph and the trash table's "refusal like any other"; the slice
  page names the cause and follows the new anchor
```

## Tests

```yaml
cd mobile && fvm dart format .:   Formatted 221 files (0 changed)
cd mobile && fvm flutter analyze: No issues found!
cd mobile && fvm flutter test:    see the line below
cairn arch check:                 no findings (the same at the base)
greps of the done gate:
  Failure_Internal in open_note_editor.dart: nothing
  "could not be saved, so it cannot be edited": one line (:130)
  the two group names: one line each
  "one read, whatever the failure" in editor.md: nothing
```

`cd mobile && fvm flutter test` on the final tree (after review round
1): "01:12 +1755: All tests passed!" (the base run, which compiled the new tests, had 1595
passing and the 4 new-test failures in 40-log.md; the difference is
mostly the editor test file, which did not compile in that run).

## Device check

Open for the next APK batch. The plan names no device step: a write
the core refuses needs a full disk or a fork reset whose refresh
failed under a live editor, neither stageable on demand. What the
batch can check by hand, that nothing locks on the ordinary path:

1. Open a note; type a few characters, put the caret elsewhere, type
   again. Expect: no snackbar, the text stays, it is in the note after
   back and reopen.
2. Select a word; Bold from the formatting strip. Expect: bold, no
   snackbar, the field still editable.
3. Undo, then redo. Expect: the text follows, no snackbar.
4. Pin, then unpin. Expect: the pin icon flips, no snackbar, still
   editable.
5. A checklist note: tick an item, add an item. Expect: no snackbar,
   still editable.

## Documentation

Updated: `mobile/doc/architecture/editor.md` and
`mobile/doc/slices/editor/editor.md` as above. Left alone: the core's
docs and `sync.md` (Boundaries); "A read that lands on a locked editor
draws nothing" stays as written — true for this cause now, and for the
other two with a burst kept; the general guard is `B202`'s.

## Findings

- Fixed in the task: `NoSuchNote` naming another note was missing from
  the plan's read-cured arm; B119's test went red. Added there, so its
  outcome is unchanged (40-log.md).
- Fixed in the task (review nit): the read-cures test's `NoteInTrash`
  case now reads a trashed note, as the real core's refusal implies.
- To file (milestone none, mobile editor): `_checklist` asks for an
  `automatic` reconcile after its operation even when that operation
  locked the editor, so a locked editor keeps a reconcile owed that
  never runs (gated by `unreadable`). No effect today; it was so for
  the trouble lock already.

## Follow-up

- `B202`: the same in-flight guard for the read lock and for trouble.
- Risks stand as the plan wrote them (a transient fault locks a note a
  later write would have saved; an `Internal` that wrote nothing still
  says "could not be saved").
