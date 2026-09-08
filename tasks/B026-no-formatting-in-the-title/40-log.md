# Log

## Baseline

The gate's mechanical lines, before the first edit.

`fvm flutter analyze` did **not** start clean. Fourteen issues, every one of
them about `NotePreview` and `plainText` in files this task does not touch:

```text
error • The redirected constructor '_NoteListItem Function({required Note
        note, required String preview})' has incompatible parameters with
        'NoteListItem Function({required Note note, required NotePreview
        preview})' • lib/notes/domain/note_list_item.dart:39:8
error • The getter 'plainText' isn't defined for the type 'String'
        • lib/notes/presentation/conflict_review/conflict_review_screen.dart:280
… 12 more of the same shape, in note_card_metrics.dart,
   trashed_note_card.dart and test/notes/note_service_test.dart
```

Stale codegen in this worktree, not a failure that predates the branch in any
sense that matters: `lib/_gen/` is gitignored and therefore per-worktree, and
`git status` was clean. `doc/toolbox.md` names this exact case under
`fvm dart run build_runner build` — "the first thing to run in a worktree that
has just been switched … Regenerating is not a change — the output is ignored,
so it crosses no boundary and enters no diff."

Regenerated (330 outputs), then took the baseline again:

```text
fvm flutter analyze   No issues found!
fvm flutter test      All tests passed!   (1845 tests)
```

That is the baseline the gate below is judged against.

## The plan's list of tests to move was slightly over-broad

The plan named six sites that would have to put the caret in the body
first. Three actually did:

- `the markup strip takes the bar's place, and gives it back`
- `a note frozen while the strip is open falls back to the bar`
- `the markup toolbar is lifted the same way`

The other three needed nothing, each for the reason the plan itself gives
elsewhere. `a frozen note's disabled controls stay silent` is the exception
the plan already called out — its button was greyed for a better reason
before this change. `editor_bottom_bar_test.dart`'s `the bar reports the
markup request` goes through `showBar`, and once that helper takes
`canFormat` with a default of true the test says what it meant without being
touched. And the sixth line number pointed into the keyboard group at a test
that never taps **Formatting**.

`openEditorUnderKeyboard` had to learn the `justCreated` flag `openEditor`
already had; the plan did not anticipate that, and it is the one helper
change the work needed.

## A gate line that a doc comment can trip

The done gate reads

```sh
grep -rn "requestFocus" lib/notes/presentation/note_editor/   # returns nothing
```

and the first version of `_titleFocus`'s doc comment said, in prose, that
nothing here calls `requestFocus()`. Writing the claim tripped the check for
it. Reworded to "nothing here asks it for focus", which says the same thing
and leaves the gate a clean binary. Worth knowing before the next comment in
this directory reaches for the same word.

## Judgement calls that stayed inside the plan

`selectionExtraInfo` is set immediately before the assignment and then left
set. That is safe rather than sloppy: every `updateSelectionWithReason`
assigns `selectionExtraInfo` from its own `extraInfo` argument, and a tap in
the body goes through exactly that — so the flag clears itself on the next
real selection change, and nothing between the two needs the text service
attached. The clear is also guarded on there *being* a selection, so a title
tap on a note with no caret writes nothing at all.

The risk the plan flagged about `HashtagLabelPicker` did not materialise; its
suite is green unchanged.
