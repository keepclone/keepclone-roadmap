# F149 — log

## Base and seams

Branch `feat/F149-new-note-carries-its-label`, cut from `main` at
`468176d` (B102 landed there). The plan was written at `1e2fb38`.

```yaml
what_moved_after_B102:
  _writeANewNote: byte-identical to 1e2fb38's, still at line 307
  FAB block: 768-774 -> 772-778 (`selecting || _showing.isTrash`, as
    before)
  constants _coreIsGone/_signedOut/_accountFull: 856-861 -> 881-886
  notes_destination.dart: B102 added `bool get isLabel => filter is
    ViewFilter_Label`. `labelId` is added beside it and `isLabel` now
    reads `labelId != null`, so the filter is matched in one place
  test fakes: Card takes `archived:` and Counted `archivedCount:`; the
    new fake passes both
  notes-list.md: "One screen, several destinations" untouched by B102;
    the paragraph and trap go at its end, before the PopScope traps
```

## Baseline (before the first edit)

```text
cd mobile && fvm dart format .     Formatted 211 files (0 changed)
cd mobile && fvm flutter analyze   No issues found! (ran in 12.1s)
cd mobile && fvm flutter test      02:19 +1447: All tests passed!
cairn arch check                   10 findings (unused)   (all notices,
                                   core registry, pre-existing)
grep labelId notes_destination     20: ViewFilter.label(labelId: label.id)
                                   (the constructor; no getter)
grep addLabel|could not be labelled notes_list_screen   no hit
grep "before its editor opens" notes-list.md            no hit
```

## Red first

On `main` (no shell change), the new file:

```text
T1  labels the new note after making it ...        Expected: a value > <8>  Actual: <-1>
T2  draws the label's chip ...                      Found 0 widgets with text "Work" descending from widgets with type "NoteLabelChips"
T3  left empty, the note is discarded ...           passes (by design)
T4  written in, the note stays ...                  Found 0 widgets with text "Shopping" descending from widgets with type "NotesListScreen"
T5  in Notes / in Archive, ... sends no label       pass (by design)
T6  refused / signed out / full / gone core         Found 0 widgets with text "1 note could not be labelled. Try again." (and the other three sentences)
00:14 +3 -7: Some tests failed.
```

Under the plan's mutations, after the change (each reverted):

```text
label after the push (await after _pushAndDrainOnReturn)
  T1 Expected: a value > <8> Actual: <-1>; T2 chip absent; T6 x4 sentence absent
delete the label
  T1, T2, T4 ("Shopping" absent), T6 x4 red
return before the push on a refusal
  T6 x4: does not contain <Command.openNote(noteId: made-1)>
drop the _say on a refusal
  T6 refused/signed out/full red; the gone-core case stays green (its
  _say is a separate arm)
leave() keeps a note carrying labels (open_note_editor.dart, reverted)
  T3: Expected: ['made-1'] Actual: () Which: has too few elements
label from the last label view visited
  T5 Notes and Archive: Actual: (Command.addLabel(noteId: made-1, labelId: l-work)) Which: is not empty
```

## Deviations from the plan

- T6 runs four cases, not one: the counted sentence, signed out, full,
  and a throw (`_coreIsGone`). The helper has those four arms, and the
  plan's "sentence" row names all of them.
- The fake keeps a `close()` that stops it raising `ViewChanged` after
  the event stream is closed: a test that ends with the editor open
  has the editor trash its empty note on teardown, and the fake's
  reprojection event would otherwise be added to a closed stream.

## Done gate (after the change)

```text
cd mobile && fvm dart format .     Formatted 212 files (0 changed)
                                   (the first run reformatted the new
                                   test file; the second changed none)
cd mobile && fvm flutter analyze   No issues found! (ran in 8.8s)
cd mobile && fvm flutter test      01:06 +1457: All tests passed!
                                   (1447 + the 10 new)
cairn arch check                   10 findings (unused), as the baseline
grep -n labelId notes_destination.dart
  41: bool get isLabel => labelId != null;
  45: String? get labelId => switch (filter) {
  46:   ViewFilter_Label(:final labelId) => labelId,
  (and 20, the constructor, as before)
grep -n "addLabel\|could not be labelled" notes_list_screen.dart
  346: await widget.core.addLabel(noteId: noteId, labelId: labelId);
  358: _ => '1 note could not be labelled. Try again.',
git diff --stat main -- core mobile/packages mobile/lib/notes/editor
  mobile/test/support frontend     (nothing)
grep -n "before its editor opens" notes-list.md
  685:### A new note's label goes on before its editor opens
```

## Review round 2

Two things the reviewer found, both fixed and amended into the one
commit (tip `742f8bd`):

- **Nothing pinned the await.** With
  `unawaited(_labelTheNewNote(...))` all ten tests stayed green: the
  fake answers synchronously. In production this is not harmless:
  each `dispatch` is an frb call on the worker pool and posts to the
  actor's mailbox from its own thread (`core/bindings/flutter/src/
  actor.rs`, `dispatch`), so an unawaited `AddLabel` and the editor's
  `OpenNote` can land in either order. The reviewer's test goes in as
  written: a `_Holding` `CoreClient` wrapper holds `AddLabel`'s answer
  on a `Completer`, and the test is "opens no editor while the label is
  still being put on". Imports were reordered (`dart:async` first).
  Under the unawaited mutation (reverted):
  `Expected: a List<Command> that: is not a value that: contains
  <Command.openNote(noteId: made-1)>`; green at the tip. The trap's
  closing sentences, which said the fake could not catch this, now
  give the reason and name the test.
- **The fake's Notes filter was wrong.** It kept a labelled note out
  of Notes (`!_labelled`); the core (`views.rs`) admits every live
  unarchived note, labelled or not. Now `=> true`, and the comment
  says so.

main moved to `6103f86` (core and `pictures.md` only, disjoint from
this change) during the round. So the boundary-diff line against
`main` lists that commit's core files, reversed. Against the base
`468176d` it is empty. The branch was not rebased.

```text
cd mobile && fvm dart format .     Formatted 212 files (0 changed)
                                   (the first run reformatted the taken-
                                   over test file; the second changed none)
cd mobile && fvm flutter analyze   No issues found! (ran in 16.1s)
cd mobile && fvm flutter test      02:08 +1458: All tests passed!
                                   (1447 + 11 new); the new file alone
                                   after the format: 00:11 +11: All
                                   tests passed!
cairn arch check                   10 findings (unused), as the baseline
grep -n labelId notes_destination.dart     41, 45, 46 (and 20)
grep -n "addLabel\|could not be labelled" notes_list_screen.dart
                                   346, 358
git diff --stat 468176d -- core mobile/packages mobile/lib/notes/editor
  mobile/test/support frontend     (nothing)
grep -n "before its editor opens" notes-list.md   685
```

## Emulator

Skipped. The worktree has no `mobile/android/app/src/main/jniLibs/`
(the core library is built output and not tracked), and the lead's
note says to skip rather than run `cargo ndk`. The widget tests stand.
