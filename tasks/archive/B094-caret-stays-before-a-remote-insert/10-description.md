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
  (`core/crates/keepclone-document/src/loro/document.rs:453-468` at 929c11a).
  Loro resolves that id to the character's index whatever the side.
- Every line ends in its `\n`. `Wond` is `Wond\n`, so the caret at 4
  anchors the newline.
- A remote insert at the end of the line lands before that newline. The
  anchor then resolves to after the inserted text. Inside a word it is
  the same: the character at the caret is the one after it.
- `hold_caret` asks for the anchor with `Anchoring::Forward`
  (`core/crates/keepclone-core/src/application/editor.rs:238-243`).
- The shell's carry sees letters glued to the end of the composing word
  and clears the region, so SwiftKey restarts over `WondREMOTE`.

Mobile's screen tests cannot see this: the fake core answers the anchor
with the offset the test chose (`resolvesTo = 4`). Only a core test
can pin it.

## The fix, as found in the review, and as prepared

The review's shape, kept: the anchor names the character **before** the
caret and resolves one past it, or to where it was when that character
was deleted (`an_anchor_on_a_deleted_character_resolves_to_where_it_was`
keeps passing). `hold_caret` maps the shell's offset with
`Anchoring::Backward`, so a remote insert the core absorbed before the
hold gives the same caret as one imported after it.

Loro cannot do this for us: `Cursor::side` is ignored for a live
character (`loro-internal` 1.16.0, `state.rs` `get_relative_position`
resolves the id to its index whatever the side), so the bias has to be
the character the anchor names, not the side it carries.

Preparation found one case the review's shape gets wrong, and closes it
with a default (open to veto, below): **at a line's start the character
before the caret is the previous line's `\n`**. With checkboxes shown a
return on the item above writes its new `\n` exactly there (after the
item's own), so a caret on the start of a row — an empty row just made
by a return, above all — would follow the character before it into the
other device's new row, and take the focus there. At a line's start the
anchor keeps naming the character after the caret, as today; the
note's start is a line's start, so no sentinel for `at == 0` is needed.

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
Keep's own behaviour was not checked for either case. Google Docs is
believed to keep a collaborator's caret before text inserted at it;
that is unverified, and so is Keep, whose notes do not show another
device's caret at all.

## Defaults set in preparation (2026-09-24), open to veto

```yaml
D1_line_start:
  rule: >-
    the caret keeps to the character before it; at a line's start (the
    note's start included) to the character after it
  why: a remote return or a new item above never pulls the caret out of
       its own row; A's case (a word being typed) is never at a line start
  cost: a remote insert at the very start of the caret's line lands
        before the caret (`REMOTE|tea`), and on an empty row another
        device typing into the same row pushes the caret after its text
  alternative: the character before, everywhere — the caret on a row's
    start follows a remote return on the row above into the new row
D2_glue_rule_goes:
  rule: >-
    a change against either end of the composing word keeps the region;
    only a change reaching into it clears it
  why: A keeps it on the caret's side (`Wonder er|` accepted); on the far
       side (`xWond|`, `headWond|`) a kept region loses nothing either — a
       suggestion replaces `Wond` and doubles no letter
  alternative: keep the rule on the side away from the caret
D3_operation_tie_stays:
  rule: >-
    what the shell typed against a view older than a remote insert at
    the same offset still lands after it (application-api.md, "The tie
    is answered the same way in both directions"); this task moves the
    held caret, not the operation's tie
  why: the window is one keystroke (the reconcile runs in the first gap
       between two answered keystrokes), and flipping the tie reopens
       the rebase's composition proof
  cost: a keystroke typed inside that window lands after the remote text
        and the word splits; to be filed as its own finding
```


# Goal

A remote insert at the caret leaves the caret before the inserted text,
and the word being typed keeps its suggestions.

# Acceptance Criteria

- Core: with the caret at the end of a line (`Wond|`, which is also the
  note's end) or inside a word (`Wo|nd`), a remote insert at that point
  resolves the held caret to before the inserted text. Tests in
  `keepclone-document/tests/session.rs` and
  `keepclone-core/tests/application_editor.rs` pin it; each is seen red
  against today's anchor.
- Core: the same holds when the insert was absorbed before the hold (a
  caret held against an older view, `application_view.rs`), seen red
  against today's `Anchoring::Forward`.
- Core (D1): a caret at a row's start, an empty row's included, stays on
  its row when a remote return on the item above, or a new line, lands
  at its position; the caret at the note's start still resolves.
- Core: a remote delete spanning the caret, or taking the character
  before it, resolves to where the deleted text stood
  (`an_anchor_on_a_deleted_character_resolves_to_where_it_was` passes).
- Core: after this device typed at a position another device also
  typed at, the caret stands right after this device's own text,
  whichever order the merge gives the two.
- Shell (D2): letters landing against either end of the composing word
  keep the region; a change inside the word clears it.
  `composing_region_test.dart` covers both, and a screen test over the
  fake core shows `Wond` still composing, caret 4, after the body
  becomes `WondREMOTE`.
- Shell: a carried region that the caret does not touch is cleared. A
  test covers `Wond Wond` with the second word composing and a remote
  `Wond ` inserted at the start.
- `document.md` (anchors section, D14), the trait doc, `view_log.rs`'s
  `Anchoring` doc and `editor.md` state the new rule; a trap names the
  line-start case.
- The core gates and the mobile gates in `CLAUDE.md` are clean.
- Phone check: step 2 of `B070`'s phone check passes on the S23 with
  SwiftKey (`Wond|REMOTE`, "Wonder" suggested), and step 8's order
  gives `Wonder er|`.

# Evidence

- `B070`'s `50-result.md`, the phone check, step 2 (FAIL) and step 8
- `B070`'s `40-log.md`, "The phone's step 2, diagnosed"
- `core/crates/keepclone-document/src/loro/document.rs:453-468` (at 929c11a)
- `core/crates/keepclone-core/src/application/editor.rs:238-243`
- `mobile/lib/notes/editor/input/composing_region.dart`, `_joinsTheWord`
