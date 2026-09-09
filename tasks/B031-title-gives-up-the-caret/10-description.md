# Take the caret out of the title when the body takes it back

# Abstract

A note can show two carets. The title's field keeps Flutter focus after the
body takes the note's caret, so it goes on painting a cursor of its own
while a body line carries the real one.

# Context

`B026` settled the rule this breaks — **one caret, not two** — and built
half of it. `_onTitleFocusChanged` fires when the title takes focus and
clears the body's selection, so the caret cannot be in both. Nothing does
the reverse: the title's `TextField` goes on drawing its cursor while a
body line carries the caret.

It was found on a device during `F066`, on 2026-09-09, and read off the
accessibility tree twice:

```text
                        title node   formatting
caret in the title      focused      disabled
after tapping a line    focused      enabled     <- the node did not move
```

The screen already knows better everywhere else. `canFormat` is
`editorState.selection != null`, and that is the authority on where the
note's caret is; the formatting button flips correctly in the reading
above. Only the title's own node disagrees.

**`F066` worked around it rather than fixing it**, deliberately: its clear
button is gated on `hasFocus && selection == null` so that a control drawn
over the title is not offered on a title the caret has left. That is a
gate on one control. The field itself still holds focus, still paints, and
is still the wrong thing for the next control to ask.

It shows most clearly on a checklist note, because `F067` draws a cross on
the line the caret is in: that cross and the title's cursor are on screen
together, which is the picture that started this.

## Who moves focus, and when

Preparation measured it rather than assuming it, and the answer is
narrower than the trap on `editor-screen.md` says. AppFlowy's keyboard
service *does* hand focus to its own node — but only for a selection that
arrives with `SelectionUpdateReason.uiEvent`
(`keyboard_service_widget.dart:221`):

```text
editorState.selection = ...                      title keeps focus
updateSelectionWithReason(..., uiEvent)          focus -> 'keyboard service'
```

So the app's own programmatic caret moves are the paths that certainly
strand the title: `_addAChecklistLine` restores the caret with the plain
setter, which is the `+ List item` route in the second criterion below.
Whether a *tap* in a body line also strands it on a device — the reading
above says it does, the package source says it should not — is the one
thing that has to be re-read with the fix in place rather than argued.

# Goal

**A note shows one caret.** When the body takes it, the title stops drawing
one, and whatever the screen asks about where the caret is gives the same
answer wherever it is asked from.

The title's focus node becomes that single answer again: Flutter's focus
leaves the title when the body takes the caret, so the node stops lying
rather than being paired with a second reader everywhere it is asked.

# Acceptance Criteria

```yaml
- given: a note whose title has the caret
  when:  a line in the body is tapped
  then:  the title draws no cursor, and the only caret on screen is the
         body's

- given: a note showing its checkboxes, with the caret in the title
  when:  the body takes the caret through the `+ List item` row
  then:  the same, in the frame the line appears in

- given: the caret in the body
  when:  the title is tapped
  then:  the body's selection goes, exactly as it does today (`B026`)

- given: a soft keyboard on screen and the caret in the title
  when:  the caret moves to the body
  then:  the keyboard stays up, and the note takes what is typed next

- given: the caret in the body
  when:  anything on the screen asks whether the title has the caret
  then:  `_titleFocus.hasFocus` alone answers it, and `F066`'s
         `hasFocus && selection == null` pair is gone
```

- A widget test drives the caret by setting `editorState.selection`
  rather than by tapping the editor: a tap moves focus in a widget test
  and does not on a device, which is exactly what hid this.
- Checked by hand on a device, because the second cursor is a picture no
  widget test reads.
- `editor-screen.md`'s trap "The title's focus node outlives the caret it
  took" is retired, and what replaced it is on the page.

# Evidence

- `F066`'s execution log, 2026-09-09: the device readings above, and the
  screenshot of a checklist note carrying the title's cursor and `F067`'s
  line cross at once
- Preparation probe, 2026-09-09: a throwaway widget test driving the
  caret both ways, which is where the `uiEvent` split above comes from
- Maintainer, 2026-09-09: Google Keep's title draws no cursor while its
  body is being typed in, so one caret is Keep's behaviour and not only
  this app's rule
- `frontend/doc/architecture/editor-screen.md` — "One caret, not two" in
  the formatting section, and the trap that says it does not hold
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart` —
  `_onTitleFocusChanged`, which is the half that exists, and `canFormat`,
  which is the authority it is not asked against
- `B026` — the task that stated the rule and built the one direction
