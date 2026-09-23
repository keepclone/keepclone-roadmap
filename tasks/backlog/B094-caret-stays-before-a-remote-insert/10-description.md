# A remote insert exactly at the caret pushes the caret and the typed word's suggestions behind the inserted text

# Abstract

When another device inserts text exactly where this device's caret
stands, the caret ends up after the inserted text, and the word the
keyboard is composing is cleared. Found by `B070`'s phone check, step 2
(Galaxy S23, SwiftKey): the phone composed `Wond|`, the emulator
inserted `REMOTE` at the note's end, and the phone showed `WondREMOTE|`
with SwiftKey suggesting "Wonder Mote" and "WondREMOTE". The maintainer
expects `Wond|REMOTE`, with "Wonder" still suggested.

# Context

## Why it happens (core)

`B070`'s `40-log.md`, "The phone's step 2, diagnosed":

- `anchor(at)` takes Loro's cursor on the character **at** `at` with
  `Side::Middle`
  (`core/crates/keepclone-document/src/loro/document.rs:449-464`).
  Loro resolves that id to the character's index whatever the side.
- Every line ends in its `\n`. `Wond` is `Wond\n`, so the caret at 4
  anchors the newline.
- A remote insert at the end of the line lands before that newline. The
  anchor then resolves to after the inserted text.
- `hold_caret` asks for the anchor with `Anchoring::Forward`
  (`core/crates/keepclone-core/src/application/editor.rs:238-243`).
- The shell's carry sees letters glued to the end of the composing word
  and clears the region, so SwiftKey restarts over `WondREMOTE`.

Mobile's screen tests cannot see this: the fake core answers the anchor
with the offset the test chose (`resolvesTo = 4`). Only a core test
can pin it.

## The fix, as found in the review

Core:

- Anchor on the character **before** the caret, and add 1 when
  resolving it.
- Skip the +1 when that character was deleted. `query_pos` reports a
  deleted character through `update`. The test
  `an_anchor_on_a_deleted_character_resolves_to_where_it_was` must keep
  passing.
- Keep a sentinel for `at == 0`, where there is no character before
  the caret.
- `editor.rs:238-243`: `hold_caret` changes `Anchoring::Forward` to
  `Anchoring::Backward`.
- The trait doc of `anchor` and `resolve`
  (`core/crates/keepclone-document/src/document.rs:234-241`) says what
  the anchor now names.
- Tests: `core/crates/keepclone-document/tests/session.rs:219-245` and
  `core/crates/keepclone-core/tests/application_editor.rs:907-946` gain
  "an insert at the caret keeps the caret before it".
- `core/doc/architecture/document.md`, "Anchors: a caret across an
  import" (:1018-1026), and decision D14 in the same page are reworded
  to the new rule.

Shell:

- `mobile/lib/notes/editor/input/composing_region.dart`, `_joinsTheWord`,
  and its tests in `mobile/test/notes/editor/input/composing_region_test.dart`:
  remote letters that land on the caret's side of the composing word
  keep the composing region. Only a change inside the word clears it.
- `mobile/doc/architecture/editor.md`, the bullet on letters glued to
  the word (around :189): reworded to that rule.

## A side effect to fold in: an ambiguous diff

The shell finds what changed with a diff that is greedy from the start
of the text. When the same word appears twice, the diff can keep the
composing region on the wrong occurrence while the caret moves to the
other one.

Example: the text is `Wond Wond`, the second word is composing (region
5..9). The remote inserts `Wond ` at the start. The diff keeps the
region at 5..9, but the caret moves to 14. The region is then on the
old first word, not the word being typed.

A guard fixes it: a carried region that the caret does not touch is
cleared.

## Decided: the region is kept (2026-09-23)

The fix changes the result of `B070`'s step 8. In step 8 the phone
typed `Wond`, the emulator typed `er` straight onto the end of it, and
the phone then accepted a suggestion:

- before this fix, with the suggestion tapped after `er` synced:
  `Wonder |` (the glue rule cleared the region, so the keyboard started
  over);
- after this fix, the region is kept when letters land at the caret's
  side, so the same order gives `Wonder er|` (the keyboard replaces
  `Wond` and leaves the remote `er` after it).

Two results were put to the maintainer:

- A: `Wond|REMOTE`, "Wonder" still suggested (step 2 passes), and
  `Wonder er|` in step 8's order;
- B: `Wonder |` in step 8's order, and the caret still before
  `REMOTE` (the core half only) but the region cleared, so SwiftKey
  restarts over the joined text.

The maintainer chose A. The caret stays before a remote insert exactly
at it, and the word being typed keeps its suggestions. `Wonder er|` in
step 8's order is accepted.
Keep's own behaviour was not checked for either case.

# Goal

A remote insert at the caret leaves the caret before the inserted text,
and the word being typed keeps its suggestions.

# Acceptance Criteria

- Core: with the caret at the end of a line (`Wond|`), a remote insert
  at that point resolves the held caret to before the inserted text
  (`Wond|REMOTE`). A test in `keepclone-document/tests/session.rs` and
  one in `keepclone-core/tests/application_editor.rs` pin it; each is
  seen red against today's anchor.
- Core: an anchor at 0 still resolves, and an anchor whose character
  was deleted still resolves to where it was
  (`an_anchor_on_a_deleted_character_resolves_to_where_it_was` passes).
- Shell: remote letters landing at the
  caret's side of the composing word keep the region; a change inside
  the word clears it. `composing_region_test.dart` covers both.
- Shell: a carried region the caret does not touch is cleared. A test
  covers `Wond Wond` with the second word composing and a remote
  `Wond ` inserted at the start.
- `document.md` (anchors section, D14), the trait doc and `editor.md`
  state the new rule.
- The core gates and the mobile gates in `CLAUDE.md` are clean.
- Phone check: step 2 of `B070`'s phone check passes on the S23 with
  SwiftKey (`Wond|REMOTE`, "Wonder" suggested), and step 8's order
  gives `Wonder er|`.

# Evidence

- `B070`'s `50-result.md`, the phone check, step 2 (FAIL) and step 8
- `B070`'s `40-log.md`, "The phone's step 2, diagnosed"
- `core/crates/keepclone-document/src/loro/document.rs:449-464`
- `core/crates/keepclone-core/src/application/editor.rs:238-243`
- `mobile/lib/notes/editor/input/composing_region.dart`, `_joinsTheWord`
