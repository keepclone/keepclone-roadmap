# Result — B030

## Commit

```
fix(editor): refuse the caret on a note that refuses edits

A trashed or frozen note took a caret wherever it was tapped, and held a
selection in its title and another in its body at the same time, while
every other control on the screen was greyed out. A caret means "type
here", and the title of the same note already refused one for free.

The body is brought to the title's behaviour: a collapsed selection
arriving there is cleared, and the note keeps one selection across its
two fields. The range stays — it is how the text of a trashed or frozen
note is copied out, and on Android the only way, since B016 dropped the
keyboard service and the hardware shortcuts with it. That reverses the
half of B016 that kept the caret on purpose, so the page recording it is
corrected in the same pass.

Closes B030
```

## Summary

`ReadOnlySelection` is a new widget that owns two rules while a note
refuses edits — no caret in its body, and one selection across the note
rather than one per field. It is wired outside `SelectionActions` so its
listener is registered first and the caret is gone before the popup host
is asked what to show, and it holds no listener at all on a note the
device may write.

The rules are on the *value*, never on the gesture. AppFlowy's
`registerGestureInterceptor` looks like the lever for "a tap yes, a long
press no" and is not: the mobile selection service keeps the interceptor
list and never asks it, so a rule built on it would pass a widget test —
which always builds the desktop service — and change nothing on a phone.
`disableSelectionService: true` was never an option either; it takes the
range, the drag handles and the magnifier with the caret, and the range
is what a frozen note's text is rescued through.

Neither direction of the one-selection rule could be built on focus. A
read-only note on a phone is built with `disableKeyboardService: true`,
which builds no `KeyboardServiceWidget` — and that widget is the only
thing `AppFlowyEditor.focusNode` is ever passed to, so the body has no
focus to take and the title is never asked to give its own up. That is
now a trap on the editor screen's page.

## Changes

```yaml
frontend/lib/notes/presentation/note_editor/widgets/read_only_selection.dart:
  new. The two rules, why the value is refused rather than the gesture,
  and why neither direction can be built on focus. Follows the
  EditorState it is handed, so a version arriving from the account
  (ADR-0030) does not leave the rule on the old one. Takes a caret that
  was already standing when a note turns read-only under the user, after
  the frame, because the clear is reached from didUpdateWidget

frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:
  wraps the editor in it, outside SelectionActions. The comment on
  `editable: !readOnly` said the note stays "selectable and copyable",
  which is now half true and misleading about which half; the comment on
  `disableKeyboardService` said "any selection", which is now a range

frontend/doc/architecture/editor-screen.md:
  the constraint this task reverses is gone from "A note that refuses
  edits keeps the keyboard down"; the trap "`editable: false` does not
  keep the IME shut" is restated against a long-press range, which is
  what keeps `disableKeyboardService` load-bearing; "What a selection in
  the note offers" records that only the range row ever arises on a
  read-only note. A new section states both rules, what was rejected on
  the way and what desktop loses, and records that Google Keep refuses
  the selection too and why this app differs. A new trap,
  "`disableKeyboardService` leaves the body with no focus node"

frontend/test/notes/read_only_selection_test.dart:
  new. The widget on its own — no note, no database, no editor

frontend/test/notes/note_editor_screen_test.dart:
  a new group of nine driving the behaviour through the real screen,
  including the plan's named risk: a caret re-tapped where it sat was the
  one route a collapsed selection had to the popup, and it now has none
```

## Tests

```yaml
baseline (before the first edit):
  fvm flutter analyze: No issues found!
  fvm flutter test:    +1968 All tests passed

done gate:
  cd frontend && fvm dart format .   0 changed
  cd frontend && fvm flutter analyze No issues found!
  cd frontend && fvm flutter test    +1986 All tests passed
  cairn arch check                   no findings
  grep "may not take the range selection" editor-screen.md   nothing
  cairn context note_editor_screen.dart | grep "no focus node"  found

new, and confirmed failing on the tree before the change:
  a tap in a trashed note plants none
  a tap in a note frozen by sync plants none either
  and a caret re-tapped where it sat raises no popup
  the title and the body cannot both hold a selection
  and the title takes it back the same way
  and a note frozen under a caret loses it

new, and passing before the change on purpose — they assert that nothing
else moved:
  and the trash still says why the tap did nothing
  a run of the body still stands, and is what is kept
  a note this device may write is untouched
```

Not run: nothing on a device. The change is one widget's listeners and
the two selections they read, and both selection services publish the
same value — but a test host always builds the desktop one, so the
mobile service's own path is covered by argument rather than by a test
(`frontend/doc/architecture/testing.md`).

## Documentation

```yaml
updated:
  frontend/doc/architecture/editor-screen.md: four passages corrected, one
    section and one trap added

left alone:
  doc/adr/: no decision was settled here. ADR-0024 says a frozen record is
    shown read-only and does not reach its selection; this is one screen's
    behaviour, which the plan and the description both say
  doc/security.md: nothing new leaves the device. The share entry that does
    was named there by B029
```

## Follow-up

- The mobile selection service's path is untestable from a widget test,
  which is now true of three separate rules on this screen. A test that
  could build it — or a `golden_path_check` step over a trashed note —
  would retire the argument in three places at once.
- `_onTitleFocusChanged` is still the one place on the screen that sets
  `selectionExtraInfo`, and it leaves the flag standing. Nothing in this
  task's paths is hurt by that — the routes back into the body clear it —
  but it stays the single reason the trap on that key has to be read
  before touching this screen's caret moves.
