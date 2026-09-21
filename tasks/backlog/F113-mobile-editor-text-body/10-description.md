# Build the note editor's text body in mobile/ over the core's session

# Abstract

The note editor is 7.6k lines of Dart over AppFlowy and a Dart
`EditorSession`; `mobile/` needs the same screen over the core's session,
with one text field over the body and no editor package at all.

# Context

Unit 7 of `F100`. Works against `F110`'s interface and the session
surface `F108` builds; does not touch `api.rs`. `frontend/lib/notes/
presentation/note_editor/**` is **the reference for Keep's behaviour, not
code to port** — the rules in it move to the core and the package it is
built on goes away (`ADR-0006` is superseded; `ADR-0039` replaces it).

## r12 is a go, and U009 is why

`U009` ran an input layer on a real Android soft keyboard over the core,
through the bridge, on an API 36 emulator with Gboard, driving the
on-screen keys by `adb` taps rather than by `input text` so the keyboard's
own behaviour was the thing under test. `ADR-0039` r12 holds as written:

```yaml
the shape:
  one TextField over the whole body while checkboxes are hidden
  one field per line once they are shown
  ONE input layer under both. The per-line fields send the same
  operations with the line's start added; the only per-line thing is
  that a return and a backspace at offset 0 must be read from key
  events, because a field with nothing to delete reports no value
  focus landing on another line sends caret_moved, which ends the typing
  undo step — without it a checklist undoes two items at once
what was measured:
  the field and the core hold the same text after every keystroke,
  across typing, a suggestion, a split, a backspace, a remote edit and
  per-line typing
  no edit reaches outside the range the keyboard touched: teh -> the is
  reported as eh -> he, not as a whole word
  a mark does not move the selection
  an anchor carried the caret across a remote edit without the anchor
  crossing the bridge
  2-8 ms per keystroke warm, one 94 ms outlier on the first call
the code:
  branch chore/U009-editor-input-on-android, four commits over U008's
  spike: the input layer with its UTF-16<->scalar mapping, the
  minimal-diff of a TextEditingValue into core operations, and fifteen
  unit tests of the mapping. It is a spike; what it proves is the shape
```

**The core counts Unicode scalar values and the platform counts UTF-16
units.** Every `at`, `end`, `line` and `gap` on the API is a `u32` count
of scalar values from the start of the body; the UTF-16 mapping is the
shell's, in the input layer, and this unit owns it.

The caret is `Command::HoldCaret`, answered by `CaretHeld { anchor_id }`,
and `Command::ResolveCaret`, answered by `CaretAt { at }` — not the
facade's `note_anchor` / `note_resolve`, which never reached the wire.
An anchor never leaves the core: `HoldCaret` answers a number, a shell
can only hand that number back, and the token is spent by resolving;
`CloseNote` drops every caret of that note.

## What was never exercised, and is this task's to close

The emulator's Gboard **never opened a composing region** — every
reported value carried `composing: [-1, -1]` — so the failure r12 is most
afraid of, a controller that rewrites its text mid-composition and makes
the platform restart input, was never reproduced. The guard against it
(`_isEchoOfOurOwnEdit`) is written and unit-tested and has never met a
real composition. `teh ` was not autocorrected either, and tapping a
suggestion appended rather than replaced.

So six things are unmeasured, and they become acceptance criteria below,
**checked on a physical phone by the maintainer from an APK this task
leaves behind**: a composing region; autocorrect as a replacement; an
emoji or ZWJ sequence through the keyboard's own picker, with one
backspace deleting one grapheme; a remote edit landing mid-composition; a
second keyboard (Samsung's); and CJK.

## What this unit draws

```yaml
the screen:      one scrolling column, header to footer
                 (frontend/doc/architecture/editor-screen.md)
the title:       one line of plain text, its keyboard key sending focus
                 to the body
the body:        one TextField over the core's body; spans drawn from
                 the core's marks; two heading levels
the marks:       the markup toolbar over the core's operations, and the
                 selection toolbar
undo/redo:       the core's, with can_undo/can_redo driving the controls
remote edits:    a NoteChanged with origin Remote redraws the open note
                 without closing it, and the caret survives it
labels:          the chips under the body, the # inline picker
the bottom bar:  its own chrome, above the keyboard
read-only:       a trashed note, and what its disabled controls say
out of scope:    checkboxes and everything per-line — F114
                 pictures above the title — F116
```

## Open questions

- Whether a composing region, once one is met on a real phone, needs the
  input layer to hold back operations until the composition commits, or
  whether the minimal diff is enough. The answer is a fact about the
  platform and belongs on `mobile/`'s editor page as a trap.
- What the editor does while the core is mid-pass on the note it holds
  open, now that `F108` seals an open session.
- Whether the marks toolbar keeps the layout `F048` gave it, or the
  chrome moves now that there is no AppFlowy bar under it.

# Goal

A person writes a note on a phone: types, corrects, formats, uses two
heading levels, undoes, adds labels, and sees another device's edit land
in the note they still have open — with the text field and the core
agreeing after every keystroke.

# Acceptance Criteria

- The title, the body, the marks toolbar, the headings, undo/redo, the
  labels under the body and the bottom bar all work over the core's
  session; no editor package is in `mobile/pubspec.yaml`.
- Every keystroke reaches the core as an operation and the field and the
  core hold the same text afterwards, pinned by a test that replays
  `U009`'s gates G1, G3 and G6.
- A remote edit lands in the open editor without a reopen, and the caret
  is where the anchor says it should be. The anchor does not cross into
  Dart.
- **On a physical phone, from an APK this task leaves behind and checked
  by the maintainer**, each of these holds and is written down with the
  handset and keyboard it was seen on:
  - a composing region opens, and typing through it leaves the field and
    the core in agreement;
  - autocorrect replacing a word produces a delete and an insert over the
    range the keyboard touched, and nothing wider;
  - an emoji or ZWJ sequence entered through the keyboard's own picker
    round-trips, and one backspace removes one grapheme;
  - a remote edit landing mid-composition does not restart input or lose
    what is being composed;
  - the same holds under a second keyboard (Samsung's);
  - the same holds for CJK input.
- A keystroke's round trip stays in the single-digit milliseconds on a
  release build, measured and written down.
- Widget tests cover the screen against the hand-written fake, with no
  core library present; the input layer's UTF-16 mapping has unit tests
  of its own.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` has the editor's page, carrying the platform facts this
  task learns as `trap:` blocks; nothing under `frontend/` is edited.

# Evidence

- `U009`'s `50-result.md` — the gates, what the keyboard actually does,
  the anchor across a remote edit, and what is still unmeasured; its
  branch `chore/U009-editor-input-on-android`
- `ADR-0039` r7, r12, r16; `ADR-0030`; `ADR-0006` as superseded
- `frontend/doc/architecture/editor.md`, `editor-screen.md` — the
  behaviour to match
- `frontend/lib/notes/presentation/note_editor/**` (~7.6k lines) as
  reference
