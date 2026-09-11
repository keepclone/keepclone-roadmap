# Log

## Baseline, before the first edit

Branch `feat/F072-add-an-image-to-a-note`, cut from `main` at `01d44de`.

```text
fvm flutter analyze                       No issues found! (ran in 6.0s)
fvm flutter test                          All tests passed!  (+2232)

grep image_picker lib (minus adapter)     nothing          (as the gate wants)
grep '^  image_picker:' pubspec.yaml      nothing          (not added yet)
grep F015 add_to_note_sheet.dart          line 5           (to be removed)
grep 'F074\|F075' add_to_note_sheet.dart  nothing          (to be added)
grep -c 'writes: true' sheet              1                (to become 3)
grep maxPlaintextBytes lib/notes/         nothing          (to become one file)
grep AttachableImage|pending|MemoryImage  nothing          (must stay nothing)
  in presentation/attachments/ + note_card_metrics.dart
```

Nothing in the tree contradicts its own gate line, so every difference from
here is this change's.

## The Linux build could not be confirmed on this machine

Step 1 asks for it, and this checkout cannot configure *any* Linux build:
`pkg-config` has neither `gtk+-3.0` nor `libsecret-1`, and the generate
stops at `flutter_secure_storage_linux`, a transitive dependency that was
already there at `main`. So the failure predates the branch and is about the
machine, not the plugin.

What could be checked was checked instead, and it answers the plan's risk:
`file_selector_linux` is now in `linux/flutter/generated_plugins.cmake` — so
`image_picker` did reach Linux, exactly as the plan predicted — and its
`CMakeLists.txt` links `PkgConfig::GTK` and nothing else. GTK is what the
Flutter runner's own `linux/flutter/CMakeLists.txt` already requires, so the
plugin adds no system dependency a Linux desktop build did not already have.

The two generated files the checkout tracks changed with it and are part of
the diff.

## Corrections to the plan

```yaml
image_picker version: >-
  The plan names 1.2.3; `fvm flutter pub add image_picker` resolved 1.2.1,
  which is the newest this SDK pin admits. Nothing else changes.
where the multi-picture rule is proven: >-
  The plan puts the loop in `NoteEditorScreen` and asks step 9 to prove that
  one refusal does not cost the others. It cannot be proven there: a widget
  test's harness is signed out, `SyncModule.blobService` is null, and every
  seal fails, so the successful half of a mixed pick never lands. The loop
  moved one file over, to
  `notes/presentation/note_editor/attach_pictures.dart` — same layer, same
  screen, now a function with a fake `attach` in front of it. What stayed in
  the screen is the pick, the two denial sentences and the snackbar.
```

## A snapshot of the outstanding set is not enough for a pick

Step 6 says "widen `_track` to hold every outstanding write and make
`_settle` await all of them", and that is not sufficient on its own. **A pick
of several pictures attaches them one at a time, and between two of them
there is a turn of the event loop when the set is empty.** A close landing in
that gap discards the note and the rest of the pick lands on a trashed one.

Draining instead of snapshotting — `while (outstanding.isNotEmpty) await
...` — does not close it either, and the reason is worth having: the loop's
own resumption on the finished write is scheduled *after* the settle's, so
the settle re-reads an empty set and ends the session before the next picture
is ever started. Reproduced outside the app before believing it.

What closes it is the caller saying the pick is one thing:
`EditorSession.settleBehind(work)`, given the whole pick once, in the same
turn it starts. The per-picture tracking stays for what it is actually for —
a single seal still in flight.

## Documents corrected that this task did not break

`scope-and-limits.md` still said the attachment pipeline was built and
"nothing names a blob yet", and `editor.md` still said an empty note is one
with no title and no body text. Both were left behind by `F078` and `F070`;
the first would have said this feature does not exist and the second
contradicts this task's own acceptance criterion, so both were corrected
here.
