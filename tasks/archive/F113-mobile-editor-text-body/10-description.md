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

So six things are unmeasured, and they become the by-hand gate below,
**checked on a physical phone by the maintainer from an APK built from
this branch**: a composing region; autocorrect as a replacement; an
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
read-only:       a trashed note, and what its disabled controls say.
                 `Note` carries no `trashed` field, so the screen that
                 opened the editor says which it is — a parameter, not
                 something the editor derives
out of scope:    checkboxes and everything per-line — F114
                 pictures above the title — F116
                 the note's colour and the palette sheet — F112 brings
                 note_palette.dart
                 the attention strip and the conflict-copy strip — F115;
                 ADR-0030 is superseded by ADR-0040 and the hold they
                 announced does not exist under the CRDT
```

## What preparation settled

- **A composing region does not need operations held back.** The minimal
  diff stands; what must never happen is a *write into the field* while
  a composition is open. Android restarts the input method if and only
  if a composing region was open and the framework changed it
  (`TextInputPlugin.java:506-528`), and `[-1, -1]` — every value the
  `U009` emulator reported — can never trigger it. So the reconcile
  waits for the composition to close. Whether a real keyboard behaves as
  the embedding says is the phone check below, and its answer goes on
  `mobile/doc/architecture/editor.md` as a trap.
- **The editor does nothing special while a pass is running.** `F108`
  made every pass bring an open note's record due before it seals, and
  `Sealer::seal_as` builds a separate document from the stored record —
  the live session, its undo stack and its carets are structurally out of
  the way. The editor keeps typing.
- **The marks toolbar keeps the layout `F048` gave it.** It is a peer of
  the bottom bar and replaces it; there was never an AppFlowy bar under
  it, only the same strip.
- **No new message crosses the bridge for this unit.** Every operation it
  sends is already a variant of `Operation`, and `core_editor.dart`
  already exposes every command it needs.

# Goal

A person writes a note on a phone: types, corrects, formats, uses two
heading levels, undoes, adds labels, and sees another device's edit land
in the note they still have open — with the text field and the core
agreeing after every keystroke.

# Acceptance Criteria

What the executor's gate can settle on this machine:

- The title, the body, the marks toolbar, the headings, undo/redo, the
  labels under the body and the bottom bar all work over the core's
  session; no editor package is in `mobile/pubspec.yaml`.
- Every keystroke reaches the core as an operation, and the field and the
  core reconverge after every one of them, pinned by tests replaying
  `U009`'s gates G1, G3 and G6.
- **No keystroke waits for the core.** With every reply withheld, N
  keystrokes leave N characters on the field and N `Command.edit`s sent
  in order. The round-trip number itself stays where it already lives,
  `mobile/tool/measure/core_bridge_test.dart`, and `T024` is what moves
  it.
- Each of these cannot happen, and a test says so: the field and the core
  disagreeing and never reconverging; an edit refused by the core while
  the field still shows it; a late answer rewinding the field over newer
  keystrokes; a session that cannot be reopened after `NoteNotOpen`.
- A remote edit lands in the open editor without a reopen, and the caret
  is where the anchor says it should be. The anchor does not cross into
  Dart, and no raw offset is kept across an import.
- Widget tests cover the screen against the hand-written fake, with no
  core library present; the input layer's UTF-16 mapping has unit tests
  of its own.
- `cd mobile && fvm flutter analyze` clean, `cd mobile && fvm flutter
  test` green, `cd mobile && fvm dart format --output=none
  --set-exit-if-changed .` clean, and `cairn arch check` naming nothing
  under `mobile/`.
- `mobile/doc/` has the editor's page, carrying the platform facts this
  task learns as `trap:` blocks, and the new slice is registered; nothing
  under `frontend/`, `core/` or `mobile/packages/` is edited.

**By hand, by the maintainer, on a physical Android phone** — none of
these can run here: `adb devices` lists only `emulator-5554`. From an APK
built from this branch — by the maintainer, since the executor's worktree
compiles no Rust — each holds and is written into `50-result.md` with the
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

# Evidence

- `U009`'s `50-result.md` — the gates, what the keyboard actually does,
  the anchor across a remote edit, and what is still unmeasured; its
  branch `chore/U009-editor-input-on-android`
- `ADR-0039` r7, r12, r16; `ADR-0030`; `ADR-0006` as superseded
- `frontend/doc/architecture/editor.md`, `editor-screen.md` — the
  behaviour to match
- `frontend/lib/notes/presentation/note_editor/**` (~7.6k lines) as
  reference
- the pinned Flutter SDK, 3.41.9, for every platform claim this task
  rests on: `packages/flutter/lib/src/widgets/editable_text.dart`
  (276-282, 3852-3862, 4731-4750) and
  `engine/src/flutter/shell/platform/android/io/flutter/plugin/editing/TextInputPlugin.java`
  (488-528)
- `core/doc/architecture/application-api.md` "The editor session" and
  "Offsets are Unicode scalar values, and the shell converts";
  `core/doc/architecture/document.md` "Markers, and the backspace that
  takes an automatic edit back", "Title, registers, sets", "Undo"
