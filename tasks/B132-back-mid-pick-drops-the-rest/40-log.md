# Log — B132

Executed on `fix/B132-back-mid-pick-drops-the-rest`, cut from `main` at
e185e52. Status changes are the lead's; the status was not touched here.

## Baseline at e185e52 (before the first edit)

```text
cd mobile && fvm flutter test        02:12 +1545: All tests passed!
grep "StateError('the note takes no edits')" open_note_editor.dart
                                     1616: throw StateError('the note takes no edits');
grep "context.mounted) _say(context, refusal)" note_pictures.dart
                                     165: if (refusal != null && context.mounted) _say(context, refusal);
git diff --stat e185e52 -- core/ mobile/packages/ frontend/ mobile/lib/core/
                                     (empty)
cairn arch check                     10 findings (unused) — all notices in
                                     core/doc/slices/*, none in mobile
```

The first `fvm flutter test` sat for eleven minutes in the frontend
server with no tester process and was killed; a second run finished in
2m12s. Nothing of the task's in that.

## The fakes

`note_pictures_test`'s `_Note` answered through the shared fake at send
time, in a microtask each. It now sits behind `_InOrder`, a decorator in
the test file (as `open_note_editor_test`'s `_Holding` is): a command is
handed to the shared fake only once the one before it has answered, so
the note answers each as it stands at its turn, as `BridgeCoreClient`
does. `holdsTheNextAttach()` holds an `AttachPicture` at its turn and
everything sent after waits behind it. `_Note` refuses an `Edit` after
`CloseNote` (`NoteNotOpen`) as it already refused a `Note`, and gained
`refusesEveryAttach` and `refusesAttachNumbered` (counted in the order
the core takes them). `_Picker` can hold the gallery's answer. The 21
existing tests of the file stayed green on the new fakes.

A dead end worth a line: a single `pump(500ms)` after a snackbar is
shown only stamps its animation's start, so the text is still offstage
to `find.text`. `_frames` pumps three 300ms frames after the first.

## Red at e185e52

The widget tests, over the base's lib (`B132-red` run):

```text
back with the first of three attaches held ...        Actual: length <1>, expected <3>
back while the picker has not answered ...            NoteEditorScreen: found 0, expected 1
back, then the second of three refused too large ...  "That picture is too large to attach." found 0
an attach refused after a second back popped ...      "That picture is too large to attach." found 0
the second back pops at once, and the pick finishes   Actual: length <1>, expected <3>
a picker that never answers ... second back pops      CupertinoNavigationBarBackButton found 0
                                                      (the first back had already popped)
a new note with no words, back mid-pick, ...          Actual: length <1>, expected <3>
... all refused is discarded, and says so             "3 pictures are too large to attach." found 0
the bar shows while a pick is out ...                 LinearProgressIndicator found 0
a note trashed elsewhere while a pick is out ...      "This note was moved to Trash." found 0 after
                                                      the pick answered (replaced by the pictures'
                                                      sentence)
```

Green at base, as expected: "an attach sent before back and refused
after it is said over the screen underneath" (B131's first criterion,
single back) and "an attach sent before back and answered after it is
on the note ..." (B131's second). With the in-order fake, the base's
`CloseNote` already queues behind the held attach, so the route is
still mounted when the refusal lands; B131's first criterion is only
red at base through the second back, which is its own test. The guard
("one given nothing is discarded, and says so") is the existing test and
green at base, as a guard should be.

`open_note_editor_test` and `attach_pictures_test` do not compile at
base (`holdLeaveFor`, `bringingPicturesIn`, `NoteTakesNoPictures` are
new).

## Green

After the change, the three files: `00:10 +141: All tests passed!`,
first run, no test edited to get there.

## Mutations

1. **The hold dropped from `leave()`** (`if (false)` for the wait):

   ```text
   open_note_editor_test: no CloseNote is sent until the pick has answered ... [E]
   open_note_editor_test: a new note with no words is read after the pick ... [E]
   note_pictures_test: back with the first of three attaches held ...       [E]
   note_pictures_test: back while the picker has not answered ...          [E]
   note_pictures_test: back, then the second of three refused too large ... [E]
   note_pictures_test: the second back pops at once, and the pick finishes  [E]
   note_pictures_test: a picker that never answers ... second back pops     [E]
   ```

   Green under it: "a new note with no words, back mid-pick, is kept
   with its three pictures". B120's wait for the picture in flight plus
   the bridge's order still land all three in the fake: the next attach
   is sent the moment the first answers, ahead of the read, and the
   next one again ahead of `CloseNote`. The picker-held and unit tests
   are what pin the hold for that path.
2. **The messenger taken before the pick dropped** (the sentence said
   only `if (context.mounted)`, through the context):

   ```text
   note_pictures_test: an attach refused after a second back popped at once is
     still said over the screen underneath [E]
   ```

   The only one, as expected: with the hold, a single back keeps the
   route mounted until the sentence is said, so only the second back
   (the pick finishing behind the pop) needs the messenger.

Both reverted with `git checkout` of the one file.

## Rebase

The lead reported main moved to 74b466f (B115, core files only). The
branch was rebased onto it by sha; no conflict. Tip b78fd52.

## Gate at b78fd52

```text
cd mobile && fvm dart format .     Formatted 215 files (0 changed) in 7.31 seconds.
cd mobile && fvm flutter analyze   No issues found! (ran in 26.5s)
cd mobile && fvm flutter test      01:53 +1564: All tests passed!
grep "StateError('the note takes no edits')" open_note_editor.dart   (nothing)
grep "context.mounted) _say(context, refusal)" note_pictures.dart    (nothing)
git diff --stat 74b466f -- core/ mobile/packages/ frontend/ mobile/lib/core/   (empty)
cairn arch check                   10 findings (unused) — the base's core notices
```

`git diff --stat e185e52 -- core/ ...` as the plan spells it shows six
core files at the rebased tip: B115's, arrived with 74b466f. Against
the branch's own base the line is empty.

## Frames

Rendered by a scratch widget test (kept out of the tree, in the
session's scratchpad as `B132-frames_test.dart`) with `AppTheme.light`
and `.dark`, a note on Default and on Coral, a pick held:
`{keepclone}/screenshots/B132-b78fd52`. The test font
draws glyphs as boxes.
