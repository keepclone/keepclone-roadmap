# Show a remote edit in the open editor while the keyboard is composing

# Abstract

With the same note open on the phone and on a second device, what the
second device types appears on the phone only once the caret is moved.
The editor holds every remote change while the keyboard is composing,
and SwiftKey keeps a word composing until the caret moves — so the hold
never ends on its own.

# Context

Seen by the maintainer on 2026-09-23, build `d9e5509`: a Galaxy S23
(Android 16, SwiftKey) and the emulator, the same plain-text note of
four lines open on both. The emulator shows the phone's changes within
seconds; the phone shows the emulator's only after its caret is moved.
From the user's side the phone's editor looks stale, then jumps.

Likely cause, read from the code rather than measured:

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _reconcileWhenReady / _reconcileNow:
    a remote NoteChanged asks for a reconcile, which returns while
    _anyComposing — the body's, the title's or any row's composing range
    is valid — and runs at the first moment none is
  _anyComposing:
    body.isComposing || title composing || rows.anyComposing
SwiftKey:
  keeps a composition open on the last word typed until the caret moves,
  so after the user stops typing the range stays valid indefinitely
```

The hold is not a mistake to delete. `mobile/doc/architecture/editor.md`
carries F113's reasons under "Nothing is written into the field while a
composition is open" (a changed composing region restarts the IME, which
throws the word being composed away; so `.text =` is never assigned and
the reconcile waits) and "A late answer may not rewind the field". F114
took the same rule per row ("Composition holds every row", its V10).
The hold assumed a composition is short; with SwiftKey it is not.

Open questions:

- Apply the remote change around the composing word — keep the region's
  text and its offsets shifted by what landed before it — so the IME
  sees no composing change; or end the composition safely (commit it the
  way a caret move does) and then write; or both, by where the remote
  change falls.
- Whether Gboard behaves the same; the fix must not depend on one
  keyboard's habit.
- Whether a remote change that touches the composing word itself is
  held, merged, or ends the composition.

# Goal

A note edited on a second device appears in the phone's open editor
within the same seconds the other direction takes, while the user has
stopped typing but the keyboard still holds a word — in the text body,
the title and every checklist row — without losing or restarting the
word being composed.

# Acceptance Criteria

- With a composing range open and no keystroke, a remote `NoteChanged`
  reaches the field without the caret being moved.
- The composing word is not overwritten and the IME is not restarted:
  F113's two traps still hold, and `grep -rn "\.text = "
  mobile/lib/notes` still answers 0.
- The same holds per row in checklist mode (F114's V10): a remote change
  to one row lands while another row composes.
- Widget tests drive a field with a valid composing range, deliver a
  remote change before, inside and after the region, and assert the
  text, the composing range and the selection that result.
- By hand on the Galaxy S23 with SwiftKey, against the emulator: the
  phone shows the emulator's edits within seconds without a caret move.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- The maintainer's by-hand check, 2026-09-23, build `d9e5509`, Galaxy
  S23 / Android 16 / SwiftKey against the emulator
- `F100`'s acceptance criterion: "a note edited on a second device
  appears in the phone's open editor without closing it" — this blocks it
- `mobile/lib/notes/editor/open_note_editor.dart`, `_reconcileWhenReady`
  and `_anyComposing` — the hold
- `mobile/doc/architecture/editor.md` — F113's traps and F114's
  "Composition holds every row"
