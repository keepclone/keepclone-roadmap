# Refuse the caret on a note that refuses edits

# Abstract

A note in the trash, or one sync has frozen, still takes a caret where it is
tapped, and can hold a selection in its title and another in its body at the
same time. Every other control on that screen says the note cannot be
written; the body says the opposite, and says it twice.

# Context

`B016` settled what a read-only note does with a tap, and it kept the
selection on purpose. `AppFlowyEditor` is handed `editable: false` with the
comment *"Still selectable and copyable, which is what a note the user may
read and not write should be"*, and
`frontend/doc/architecture/editor-screen.md` records the same. Only the
keyboard was taken away, and only where there is one to take:
`disableKeyboardService: readOnly && _hasASoftKeyboard`.

**The maintainer's reading, 2026-09-08, is that this is a defect**: from the
user's side there is one caret in a note and it means "type here", so a note
that will not accept typing should not show one. The app bar's controls are
greyed, the bottom bar's are greyed, the body is not — and a tap in it plants
a blinking cursor that does nothing.

**This is a reversal, and it is intended.** `B016` is archived and its
decision is shipped and documented; whatever this task lands has to correct
`editor-screen.md` in the same pass rather than leave two pages disagreeing.
No ADR speaks to it: `ADR-0024` says a frozen record is shown read-only and
says nothing about its selection.

**A caret and a selection are not the same loss, and only the caret goes.**
A collapsed caret claims the note can be typed into and is worth nothing
else. A range selection is what a user drags to copy text out — and a note
in the trash, or one frozen until sync catches up, is a note whose text
somebody may well want to rescue. The screen's own title already draws that
line: `TextField(readOnly: true)` paints no cursor
(`showCursor ?? !readOnly`) and stays selectable, so the title and the body
of one note disagree today.

**Google Keep refuses both, and this app deliberately differs**
(maintainer, 2026-09-10). Keep has no conflict copy to rescue text from;
this app does, and until conflict resolution stops needing it, copying out
of a note that refuses edits is the route that makes a frozen note
recoverable. On Android it is the only one, since `B016` dropped the
keyboard service and Ctrl+C with it.

**A read-only note also shows two selections at once** (maintainer,
2026-09-10): text stays selected in the title while a second run is selected
in the body. A note being edited never does — the screen keeps one caret
through `_onTitleFocusChanged` and `_onBodyCaretChanged`. Neither holds when
the note refuses edits, because `disableKeyboardService: true` builds no
`KeyboardServiceWidget`, and that widget is the only thing the editor's
focus node is passed to: the body has no focus to take, so the title never
gives it up.

`B029` shipped the actions a selection offers, and what a read-only note
offers depends on it still having one.

# Goal

**A note that refuses edits refuses the caret, and shows one selection.**
Tapping the body of a trashed or frozen note plants no cursor and raises no
keyboard; a long press or a drag still selects a run, and the popup over it
still offers copy, select all and share. Selecting in the body leaves no
selection standing in the title, and selecting in the title leaves none in
the body. It reads as text the way the greyed controls around it read as
unavailable, on every platform this client ships to.

Nothing changes about a note the device may write, and nothing changes about
the notice a trashed note gives when it is tapped.

# Acceptance Criteria

```yaml
- given: a note in the trash
  when:  its body is tapped
  then:  no caret appears, no keyboard comes up, and the `EditorState`
         holds no selection

- given: a note frozen by sync
  when:  its body is tapped
  then:  the same, and the strip above the note still says why

- given: a note in the trash with a run of its body selected
  when:  the selection popup is raised over it
  then:  copy, select all and share are offered, as they are today

- given: a note in the trash with text selected in its title
  when:  a run of its body is selected
  then:  the title's selection is gone, and the reverse holds too

- given: a note this device may write
  when:  its body is tapped
  then:  everything behaves exactly as it does today

- given: a note whose caret is in its body
  when:  sync freezes it under the user
  then:  the caret goes with the freeze
```

- A widget test taps the body of a read-only note and finds no selection on
  the `EditorState`, and fails on today's code.
- A widget test finds that a selection in the title and a selection in the
  body of a read-only note cannot stand at the same time, and fails on
  today's code.
- `frontend/doc/architecture/editor-screen.md` is corrected where it says a
  read-only note stays selectable and where it says `B030` may not take the
  range, states what replaced them, and records that Keep refuses both and
  why this app does not.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- Maintainer report, 2026-09-08, while preparing `B026`: "It is a bug that
  in a readonly note there is a caret and selection at all. The editor
  should fully block."
- Maintainer, 2026-09-10, on the scope of that: the caret goes and the range
  stays; "in a trashed note I currently can select the title and then also
  something in the body which is confusing. Only a single selection at a
  time (like in edit mode of a note) should be possible"; and on Keep, "the
  trashed notes text cant be selected, but they also do not need to copy
  text for conflict resolution, hence we diff here deliberately until we
  eventually would implement CRDT".
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `editable: !readOnly` with the comment keeping the note selectable, and
  `disableKeyboardService: readOnly && _hasASoftKeyboard` beside it
- `frontend/doc/architecture/editor-screen.md` — the page stating the
  behaviour this task reverses, including "`B030` may take the caret from a
  note that refuses edits; it may not take the range selection"
- `roadmap/tasks/archive/B016-.../50-result.md` — why the selection was kept
  and what dropping the keyboard service already cost
- `appflowy_editor-6.2.0/.../editor.dart:323` — `focusNode` is passed to
  `KeyboardServiceWidget` and to nothing else, so a note that drops that
  service has no focus in its body at all
- `flutter/lib/src/widgets/editable_text.dart:963` —
  `showCursor = showCursor ?? !readOnly`, which is why the title of the same
  note already shows none
