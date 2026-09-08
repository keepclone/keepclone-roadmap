# Refuse the caret on a note that refuses edits

# Abstract

A note in the trash, or one sync has frozen, still takes a caret where it is
tapped. Every other control on that screen says the note cannot be written;
the body says the opposite.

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

**A caret and a selection are not the same loss.** A collapsed caret claims
the note can be typed into and is worth nothing else. A range selection is
what a user drags to copy text out — and a note in the trash, or one frozen
until sync catches up, is a note whose text somebody may well want to rescue.
`disableSelectionService` on the editor takes both at once; `editable: false`
takes neither. What sits between them is this task's question.

`B029` is the other half of that: it adds the actions a selection offers,
and what a read-only note offers depends on whether it still has one.

# Open Questions

```yaml
selection_or_only_the_caret:
  question: whether a read-only note loses the range selection too, or only
    the collapsed caret
  why_open: `disableSelectionService: true` removes both and there is no
    lever for one without the other in the package - so keeping copy means
    finding or building one, and dropping copy means a trashed note's text
    can only be reached by restoring it first
what_keep_does:
  question: whether Google Keep lets text be selected in a trashed note
  why_open: it is the reference this app is measured against and it has not
    been checked on a device. `B016` argued from first principles, not from
    a screenshot
the_tap_notice:
  question: whether `_TapNotice` still fires for a trashed note once the
    body stops answering a tap with a caret
  why_open: the notice and the caret are raised by the same tap today, and
    only one of them is being removed

# Goal

**A note that refuses edits refuses the caret.** Tapping the body of a
trashed or frozen note plants no cursor and raises no keyboard; the body
reads as text, the way the greyed controls around it already read as
unavailable. Whatever is decided about copying, the answer is one the
documentation states rather than one the package's defaults left behind.

Nothing changes about a note the device may write, and nothing changes about
the notice a trashed note gives when it is tapped.

# Acceptance Criteria

```yaml
- given: a note in the trash
  when:  its body is tapped
  then:  no caret appears and no keyboard comes up

- given: a note frozen by sync
  when:  its body is tapped
  then:  the same, and the strip above the note still says why

- given: a note in the trash
  when:  its body is tapped
  then:  the notice offering Restore still appears, as it does today

- given: a note this device may write
  when:  its body is tapped
  then:  everything behaves exactly as it does today
```

- A widget test taps the body of a read-only note and finds no selection on
  the `EditorState`, and fails on today's code.
- `frontend/doc/architecture/editor-screen.md` is corrected where it says a
  read-only note stays selectable, and says what replaced that and why.
- `fvm flutter analyze` clean and `fvm flutter test` green.

# Evidence

- Maintainer report, 2026-09-08, while preparing `B026`: "It is a bug that
  in a readonly note there is a caret and selection at all. The editor
  should fully block."
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `editable: !readOnly` with the comment keeping the note selectable, and
  `disableKeyboardService: readOnly && _hasASoftKeyboard` beside it
- `frontend/doc/architecture/editor-screen.md` — the page stating the
  behaviour this task reverses
- `roadmap/tasks/archive/B016-.../50-result.md` — why the selection was kept
  and what dropping the keyboard service already cost
- `appflowy_editor-6.2.0/.../selection_service_widget.dart` — the selection
  service the editor builds unless `disableSelectionService` is set
