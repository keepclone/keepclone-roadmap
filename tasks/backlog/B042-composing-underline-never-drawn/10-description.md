# Draw the underline the keyboard is composing under

# Abstract

`NoteBodyController.buildTextSpan` ignores `withComposing`, so the
region an IME is still composing is drawn like settled text — on every
keyboard, not one device.

# Context

```yaml
mobile/lib/notes/editor/note_body_controller.dart:87-114
  buildTextSpan({context, style, required bool withComposing})
  the parameter is declared and never read; the spans are built from
  _runs and value.text alone, and value.composing is never consulted
```

Flutter's own `TextEditingController.buildTextSpan` splits the text at
`value.composing` when `withComposing` is true and the range is valid,
and merges `TextDecoration.underline` into the span inside it.
Overriding the method to draw the note's own marks dropped that,
silently.

Found by hand on a Samsung Galaxy S23 during `F113`: nothing marks the
word the keyboard is still working on, so the usual signal that a
suggestion is pending — and that a tap elsewhere will commit it — is
absent. Every IME on every platform loses it, because the underline is
the framework's and not the device's.

`F114` makes it worse rather than differently: checklist mode is one
text field per row, so the missing underline is missing once per row.

# Goal

The composing region is underlined while the keyboard holds it, with
the note's own marks still drawn underneath.

# Acceptance Criteria

- `buildTextSpan` underlines the range `value.composing` names while
  `withComposing` is true and the range is valid, and draws nothing
  extra when it is not.
- A run that already carries the note's underline mark still renders,
  and a composing range spanning two runs underlines both.
- A widget test drives a value with a composing range and asserts the
  decoration on the span inside it.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md`, by-hand check 1 on a Galaxy S23 — "no
  composing underline is drawn — and none can be"
- `mobile/lib/notes/editor/note_body_controller.dart:87-114` — the
  ignored parameter
- Flutter's `TextEditingController.buildTextSpan` — what the override
  replaced
- `F114`'s preparation — one field per row multiplies this
