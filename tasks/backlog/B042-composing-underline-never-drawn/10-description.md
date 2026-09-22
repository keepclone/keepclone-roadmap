# Draw the underline the keyboard is composing under

# Abstract

`NoteBodyController.buildTextSpan` ignores `withComposing`, so the
region an IME is still composing is drawn like settled text — on every
keyboard, not one device, in the text body and in every checklist row.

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
The rows are drawn by the same controller
(`mobile/lib/notes/editor/checklist_fields.dart:28` makes a
`NoteBodyController` per row), so one fix reaches both bodies — but
only a check on the rows says so. F114's by-hand check 1 (Galaxy S23,
SwiftKey, 2026-09-23) saw it there: suggestions work and read back
right, and no underline is drawn in a checklist row, while the title
field, a plain `TextField`, shows one.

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
- A checklist row draws the same underline while its field composes,
  and a widget test over the checklist body says so.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md`, by-hand check 1 on a Galaxy S23 — "no
  composing underline is drawn — and none can be"
- `mobile/lib/notes/editor/note_body_controller.dart:87-114` — the
  ignored parameter
- Flutter's `TextEditingController.buildTextSpan` — what the override
  replaced
- `F114`'s preparation — one field per row multiplies this
- `F114`'s `50-result.md`, by-hand check 1 on a Galaxy S23 with
  SwiftKey (2026-09-23) — "partly": no composing underline in a
  checklist row, while the title field shows one
