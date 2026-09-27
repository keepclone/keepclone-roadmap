# Draw the underline the keyboard is composing under

# Abstract

`NoteBodyController.buildTextSpan` ignores `withComposing`, so the
region an IME is still composing is drawn like settled text — on every
keyboard, not one device, in the text body and in every checklist row.
The region itself is kept right; only the painting drops it.

# Context

```yaml
mobile/lib/notes/editor/note_body_controller.dart:97-124
  buildTextSpan({context, style, required bool withComposing})
  the parameter is declared and never read; the spans are built from
  _runs and value.text alone, and value.composing is never consulted
```

Flutter's own `TextEditingController.buildTextSpan` (pinned SDK 3.41.9,
`widgets/editable_text.dart`) splits the text at `value.composing` when
`withComposing` is true and `value.isComposingRangeValid`, and merges
`TextDecoration.underline` into the span inside it. `EditableText`
passes `withComposing: !readOnly && hasFocus`. Overriding the method to
draw the note's own marks dropped that, silently.

**The region is not lost, only not drawn.** The controller's
`value.composing` is what the platform reported, and every write since
`B070` carries it where its characters still stand
(`mobile/doc/architecture/editor.md`, "A write keeps the keyboard's
composition where its characters stand"). The keyboard's suggestions
work; what is missing is the picture of them.

Found by hand on a Samsung Galaxy S23 during `F113`: nothing marks the
word the keyboard is still working on, so the usual signal that a
suggestion is pending — and that a tap elsewhere will commit it — is
absent. Every IME on every platform loses it, because the underline is
the framework's and not the device's.

Checklist mode is one text field per row, each drawn by a
`NoteBodyController` of its own (`RowField.controller`,
`mobile/lib/notes/editor/checklist_fields.dart:38`), so one fix reaches
both bodies — but only a check on the rows says so. `F114`'s by-hand
check 1 (Galaxy S23, SwiftKey, 2026-09-23) saw it there: suggestions
work and read back right, no underline is drawn in a checklist row,
while the title field, a plain `TextField`, shows one.

The product reference is Google Keep on Android, which underlines the
word being composed (`B070`'s phone check, step 6: `REMOTE Wond|` with
`Wond` underlined). The old client drew none in its body — AppFlowy's
renderer tracks the composing range for input and paints nothing for
it — so there is nothing of `frontend/` to keep.

# Goal

The composing region is underlined while the keyboard holds it, in the
body and in every checklist row, with the note's own marks and a checked
row's strikethrough still drawn underneath.

# Acceptance Criteria

- While `withComposing` is true and the range is valid for the text,
  the characters inside `value.composing` are drawn underlined and those
  outside it exactly as before; while it is false, or the range is
  empty, collapsed or past the text's end, nothing is drawn differently
  from today and nothing throws.
- The underline is added to what a character already carries, never in
  place of it: bold, italic and a heading stay; a checked row's
  strikethrough stays under the composing underline; a run already
  carrying the underline mark stays underlined. A composing range
  crossing a run boundary underlines its part of each run.
- Runs out of step with the text for a turn (the controller's clipping)
  still draw, with the region underlined over the text as it stands.
- A widget test over the body field and one over a checklist row each
  put a composing range into a focused field and find the underline on
  the composed characters and on no others; each is seen red on the
  code as it is today.
- A read-only field (a note in the trash) draws no composing underline.
- `mobile/doc/architecture/editor.md` says the controller paints the
  region, as a heading with a `trap:` block on the controller.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md`, by-hand check 1 on a Galaxy S23 — "no
  composing underline is drawn — and none can be"
- `F114`'s `50-result.md`, by-hand check 1 on a Galaxy S23 with
  SwiftKey (2026-09-23) — "partly": no composing underline in a
  checklist row, while the title field shows one
- `B070`'s `50-result.md`, phone check step 6 — Keep draws `Wond`
  underlined while it composes
- `mobile/lib/notes/editor/note_body_controller.dart:97-124` — the
  ignored parameter
- Flutter 3.41.9 `TextEditingController.buildTextSpan` and
  `EditableTextState.buildTextSpan` — what the override replaced, and
  when the framework asks for the region
