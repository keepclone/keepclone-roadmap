# Plan: B111

Prepared 2026-09-27 against main `44dc3fab`, the maintainer away.
**Decided by the maintainer on 2026-10-03: A, as A1**, and the
defaults V1-V9 below, put to them in plain words the same day. The same session recorded the rule as ADR-0043 r5: a caret
the app keeps across a remote edit is a marker the core holds. The
section below keeps the options and why the others lost.

Checked on the devices on 2026-10-03, build dcb097b (a subagent): the
gap is unchanged in the code; 12 tries at the real timing never hit
it; with the app waiting 20 s before reading the note back after a
return, the emulator showed it every time (`Bread` became `BrXead`
when `X` was typed), and a remote line pulled before the return stayed
correct.

## Decided 2026-10-03: where the answered caret becomes an anchor

### What a person sees

A checklist `milk / bread / eggs`. The phone's caret is at the end of
`bread`; the person presses return and goes on typing `butter`. In the
same instant the emulator adds `tea` at the top.

```text
SD  today: the answer is drawn in coordinates the import moved
    (offsets in scalars; "|" is the caret)

 shell (phone)              core actor, one inbox           device B
 ─────────────              ─────────────────────           ────────
 _splitRow(at 10)
   Edit(SplitLine 10, v3) ─▶ split at the item's end:
                             "milk\nbread\n|\neggs\n"
                           ◀─ Edited { caret: 11 }          (document)
                                                        ◀── pass brings
                             Arrived: import "tea\n" at 0     "tea\n"
                             "tea\nmilk\nbread\n\neggs\n"
                           ─▶ NoteChanged(remote)
 _answeredCaret = 11
 _reconcileNow:
   Note ─────────────────────▶ the text above, view 4
   ResolveCaret(held@10) ────▶ CaretAt 14 (spent, not drawn)
   _show(caret: 11, answered)
     11 = "tea\nmilk\nbr|ead"   → caret in bread, which takes the focus
                                  wanted: 15, the new empty row
 "butter" lands in "br|ead"
```

The same with a line **removed** above puts the caret past its row,
into the row below; a join shows it at the seam's old offset.

### Why the shell cannot hold it against its view (former option B)

`Edited.caret` is counted in the document as the operation left it
(`edited()` passes the document's `Edit.caret` through untouched).
`HoldCaret(at, view)` maps `at` from the view through every unseen
change. The two agree only when nothing unseen was there before the
operation:

```text
SD  B's failure: the import is served BEFORE the return

 Arrived: import "tea\n"            (unseen; view log +1)
 Edit(SplitLine 10, v3)  → rebased to 14; split; Edited { caret: 15 }
 B: HoldCaret(15, v3)    → mapped through "tea\n" again → 19 → "eg|gs"
 today: Note, draw 15    → the new row: correct
```

B trades today's race for one of the same width that today's code
gets right. It is rejected.

### The options

```yaml
A_the_answer_carries_a_token:          # recommended
  what: >-
    The core holds an anchor at the caret it answers, in the document
    where it computed it, and Reply::Edited carries its token beside
    the caret (anchor_id: Option<u32>). The reconcile resolves that
    token instead of drawing the raw offset.
  person: the caret stays on the new row, whenever the import lands
  for: >-
    no coordinate translation at all: the anchor exists in the same
    step that computed the caret, so there is no window. Anchoring is
    the document's existing rule (B094's line-start tie), the same as
    every held caret
  cost: >-
    a message change: one reply field, a regeneration, the golden-path
    fixture. The bindings are a serial merge point
    (bindings.md, "api.rs and the two generated halves are a serial
    merge point"); B084 has landed, so this one lands alone and
    waits for no other
  shape_inside_A (A1 taken by the maintainer, 2026-10-03):
    A1_one_answered_anchor_per_note: >-
      every Edited that answers a caret carries a token; the core keeps
      at most one such anchor per open note, the next answer's
      replacing it. One reply field, no Command change, no leak; one
      anchor per keystroke that answers a caret (B109 measured a
      HoldCaret at 3-5 µs, and the shell already holds one per
      keystroke)
    A2_the_shell_asks: >-
      Command::Edit gains hold_caret: bool, set from B103's
      decidesCaret; only those answers carry a token. No per-keystroke
      cost; two fields, 39 Rust construction sites of Command::Edit and
      the fixture's commands; a token superseded before the reconcile
      is never spent (T043's class, one per return, not per keystroke)
C_the_caret_in_the_views_coordinates:
  what: >-
    The core maps the answered caret back through the view log's
    unseen entries into the view the operation named, and the shell
    holds it with HoldCaret(answered, _view) on the answer, then
    resolves that anchor at the reconcile.
  person: the same as A
  for: no vocabulary change, no regeneration; B084 is not in the way
  cost: >-
    a new inverse of map_offset (document → view), which is ambiguous
    for a caret inside or at the edge of unseen text — a join and a
    return at an item's end are both written down as unseen, so their
    carets are exactly there; the meaning of Edited.caret changes for
    every reader (mobile editor.md says "the body as it now stands");
    the shell has to skip the hold when it sent another operation after
    the answered one, since HoldCaret reads `at` in the view plus
    everything sent. The tie bugs B094, B115 and B129 lived in exactly
    this kind of mapping
D_leave_the_window:
  what: document the millisecond race and stop
  person: the caret jumps into the row above, rarely, while two devices
    edit one checklist
  against: >-
    a known production limit is a bug, not a follow-up; the fix is
    small once the fork is picked
```

**Recommendation: A, as A1.** It is the only shape whose correctness
does not depend on a mapping: the caret is anchored where it was
computed. C buys the absence of a regeneration with a new inverse
mapping in the code that has produced this area's last three tie bugs.
B084 has landed, so A waits for nothing. ADR-0043 r5 records A1's
rule; ADR-0039 r7 (the input layer is the shell's) and r12 hold, and
where the caret lands after a merge stays a document rule (the
anchor), carried to the shell as a token (U009/F113's rule that an
anchor never crosses the bridge holds).

## Analysis

```yaml
shell (mobile/lib/notes/editor/open_note_editor.dart):
  _sendEdit / _applied / _answered: B103's decidesCaret; _answered sets
    _answeredCaret while the rows are drawn, "every answer sets it,
    null included"
  deciding paths: _splitRow (SplitLine; holds no anchor first),
    _joinRow (holds one at the row's start first), _acceptRow with a
    line break, _operation (buttons), _picture
  _reconcileNow: note(), then _resolvedCaret() (the held anchor), then
    _show(caret: answered ?? caret, caretAnswered: answered != null);
    the notOpen path drops _anchorId after OpenNote
  _showRows / _placeCaret: caretAnswered is what lets the caret take
    the focus into another row
core (keepclone-core/src/application/editor.rs):
  edit(): absorb_unseen, rebase through the view log, run, account_for,
    edited() → Reply::Edited { caret: edit.caret, .. } in document
    scalars
  edited() is shared by edit, undo and redo
  hold_caret(): absorb, map through the view log, note_anchor, token
    into Editors.held; close_note drops the note's held carets
  resolve_caret(): spends the token
document (keepclone-document): Edit.caret; split at an item's end
  answers end + 1 (lines.rs split); anchor on a line's start names the
  character after (document.md, "An anchor names the character on the
  caret's side of its line")
body without checkboxes: _answered reads no caret; not affected
```

## Implementation Strategy (for A1)

1. **Core.** `Reply::Edited` gains `anchor_id: Option<u32>`: the token
   that spends a caret held at `caret`, `Some` exactly when `caret` is.
   `edited()` anchors `edit.caret` with `note_anchor` on the document as
   it stands after the operation — no view, no mapping — and the anchor
   replaces the note's previous answered one. A failed anchor answers
   `anchor_id: None` and does not refuse the edit, which has already
   been written. Undo and redo go through `edited()` and follow the same
   rule. `close_note` and `close_every_editor` drop it as they drop
   every held caret.
2. **Regeneration**, alone; the golden-path
   fixture and `mobile/test/support/golden_path.dart` gain the field.
3. **Shell.** `_answered` keeps the token beside `_answeredCaret`, by
   the same rule (the deciding answer's, null otherwise). The reconcile
   resolves it and draws that; where it is absent or refused, the raw
   answer as today. The held anchor is still resolved (spent) as today.
   `caretAnswered` stays "an operation decided this caret", so the
   focus rule does not move. The notOpen path drops the answered token
   with `_anchorId`.

**If C is picked instead:** step 1 becomes an inverse of `map_offset`
in `view_log.rs` used by `edited()` for the named view, no
`messages.rs` change and no regeneration; step 3 holds
`HoldCaret(answered, _view)` from `_answered` when no operation was
sent after the answered one, and the reconcile resolves that anchor.
The tests below are the same claims. **If A2:** step 1 answers a token
only when `Command::Edit.hold_caret` is set; the shell sets it from
`decidesCaret && showsCheckboxes`.

Rejected on the way: B (above); the shell predicting the caret itself
(which row a return makes and where the caret goes is the core's —
`lines.rs` answers `end + 1` at an item's end and a marker's length
after a continued list); pipelining the `Note` read behind the `Edit`
(a pass can still be served between them); `serde(default)` for the new
field (nothing in `messages.rs` uses one; the fixture is updated).

## Files to Modify

```yaml
doc/adr/0043-an-edit-is-counted-in-the-note-the-app-showed.md:
  built: full, the built_note removed (what B111 builds is its gap)
doc/adr/README.md: the ADR-0043 row says "Accepted, built"
core/crates/keepclone-core/src/application/messages.rs:
  Reply::Edited.anchor_id, its doc comment (a regeneration, D040)
core/crates/keepclone-core/src/application/editor.rs:
  edited() anchors the answered caret, one per note, replacing
core/crates/keepclone-core/tests/application_editor.rs:
  the core tests below, in the TwoDevices harness the held-caret tests
  use
core/crates/keepclone-core/tests/*.rs, bindings/flutter/examples:
  the few full Reply::Edited literals gain the field
core/crates/keepclone-core/fixtures/golden-path.json: the reply field
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**: regenerated, not edited
mobile/lib/notes/editor/open_note_editor.dart:
  _answered keeps the token; _reconcileNow resolves it; the notOpen
  path drops it
mobile/test/notes/editor/note_checklist_body_test.dart:
  the tests below; _Checklist answers and resolves the answered token
mobile/test/support/golden_path.dart: decodes the field
mobile/test/**: Reply.edited( constructions gain the field
core/doc/architecture/application-api.md:
  the editor session's SD and the reply's caret; a trap (below)
mobile/doc/architecture/editor.md:
  "The caret after a checklist operation is the core's answer" says
  the answer's caret is carried by its token
```

## Task Checklist

1. Baseline on main: the core gate, the mobile gate, and the counts in
   the done gate, recorded in `40-log.md`.
2. Mobile tests first, each seen red on today's code where marked. The
   fake has to answer what the core answers: a token with every caret
   it answers, resolved through what the test says landed **after**
   the answer, and a replaced token refused as the core refuses it.
   Claims:
   - a return answered with a caret, then a line added above before
     the reconcile reads the note: the new row has the focus and the
     caret at its start (red)
   - a join answered with a caret, then a line removed above: the
     joined row has the focus, the caret at the seam (red)
   - a row value with a line break, then a line added above: the tail
     row has the caret (red)
   - a line that landed before the return was served, the answer
     counting it: the new row has the caret (green before and after)
   - B103's return, join and composing-row tests keep their claims
     (only the answer can put the caret there; a typed character's
     answer is not drawn)
   - a note without checkboxes draws no answered caret (unchanged)
3. Core: the field and `edited()`'s anchor. Core tests:
   - the caret a return answers is carried across a remote insertion
     that lands after the answer
   - the caret a return answers, with a remote insertion absorbed
     before the return, resolves to the caret answered (not moved
     twice)
   - an edit's answered token is refused once the next edit has
     answered (one per note)
   - closing the note drops the answered anchor
   - an edit that answers no caret answers no token
4. Regenerate the bindings, fixture and decoder.
5. Shell: `_answered`, `_reconcileNow`, the notOpen path; the tests of
   step 2 green.
6. Docs: `application-api.md` (SD, the reply's caret, the trap below),
   `editor.md`'s "which answers count" section. The trap: **the caret
   an edit answers is counted in the document, not in the view the
   edit named** — holding it with `HoldCaret` against that view moves
   it by every unseen change twice; binds `editor.rs` and
   `open_note_editor.dart`, and names ADR-0043 r5. ADR-0043 then says
   `built: full`: its `built_note` goes, and so does the rest of its
   row in `doc/adr/README.md`.
7. Emulator walk and phone steps (below), then `50-result.md`.

## Boundaries

- **The document crate does not change** (`keepclone-document/`): the
  anchor's tie is B094's and stays.
- **`view_log.rs` does not change** under A, and neither does
  `caret_tie`, `typed_tie`, `rebased` or `account_for` in `editor.rs`
  (B115's and B129's ties).
- **`hold_caret` and `resolve_caret` keep their contract**; the
  answered anchor lives in the same held map and is spent the same way.
- **B103's rule of which answers count stays in the shell**
  (`decidesCaret`), and `_placeCaret`'s focusing rule does not move: a
  remote edit alone still never raises the keyboard.
- **`_holdCaret` is untouched**: every keystroke still holds its
  anchor before a pass can run.
- **No release command, and T043 is not done here**: the answered
  anchor is bounded by replacement, not released.
- **`composing_region.dart`, `_writeRow` and the body path
  (`_showBody`) are not touched.**
- **The regeneration lands alone** (the serial merge point); no other
  message changes in this task.
- Nothing under `frontend/`.

## Defaults (taken by the maintainer, 2026-10-03)

| # | Default | Why |
|---|---|---|
| V1 | A1: one answered anchor per open note, replaced by the next answer; no `Command::Edit` field | one field, no leak; the cost per keystroke is a HoldCaret's, measured negligible (B109) |
| V2 | The field is `anchor_id` on `Reply::Edited`, `Some` exactly when `caret` is | one concept, one name: `CaretHeld.anchor_id` is the token's name |
| V3 | An anchor that cannot be taken answers `anchor_id: None`; the edit is not refused | the edit is already written; refusing would lose a keystroke to a caret |
| V4 | Undo and redo follow the same rule through `edited()` | one reply, one rule; the shell ignores what it does not draw |
| V5 | The reconcile falls back to the raw answer when the token is absent or refused, then to the held anchor | today's behaviour is the floor; a refused token after a replacement is never the newest answer's |
| V6 | The held anchor is still resolved at every reconcile | every token the reconcile holds is spent, as today |
| V7 | No separate test for `_operation` and `_picture`: they reach the token through the same `_answered` | the path is shared; a test per caller pins the call, not the rule |
| V8 | The trap goes on `core/doc/architecture/application-api.md`, beside "An offset is counted in the view the operation names" | that page is the reply's subject |
| V9 | `depends_on` stays empty | B084, the message change it once waited for, has landed |

## Definition of done

```sh
cd core && cargo fmt --check                                   # clean
cd core && cargo clippy --all-targets -- -D warnings           # clean
cd core && cargo test                                          # green, the new tests among them
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
                  # run twice: the second run changes no file the first wrote
                  # (git diff --stat of the generated halves is the same after it)
cd mobile && fvm dart format .                                 # 0 changed
cd mobile && fvm flutter analyze                               # No issues found!
cd mobile && fvm flutter test                                  # green; baseline + the new tests
git diff --stat 44dc3fab -- core/crates/keepclone-document \
  core/crates/keepclone-core/src/application/view_log.rs \
  mobile/lib/notes/editor/input frontend                       # empty
grep -c "anchor_id" core/crates/keepclone-core/src/application/messages.rs  # baseline + 1 or more
cairn context mobile/lib/notes/editor/open_note_editor.dart    # lists the new trap
```

The red-before-green list in `50-result.md` names each test of step 2
marked red with the value it drew on today's code.

## Device check

**The emulator alone cannot show the race**: it needs a second client
editing the note inside one bridge round trip, and no second client
can be had by an agent (B103: the web app is not signed in and its
password is not an agent's to type). On the branch's debug APK, walk
the local paths the change reroutes: a return at an item's end and in
the middle, typing into the new row, a join, a return typed by the
keyboard as text; the caret goes where the answer says each time.

**Phone steps for the next check page** (phone and emulator on one
account, synced). The race cannot be timed by hand, so these are a
regression check of the carry, not a reproduction:

1. A checklist `milk`, `bread`, `eggs`. On the phone, caret at the end
   of `bread`; on the emulator, have `tea` typed as a new first item
   and ready to sync.
2. Press return on the phone and, at once, let the emulator's item
   arrive (a sync on the emulator). On the phone: the caret is on the
   new empty row under `bread`, the keyboard stays up, and typing
   `butter` fills that row — `bread` is untouched.
3. Repeat with the emulator deleting `milk` instead; then with a
   backspace at the start of `eggs` on the phone (a join): the caret
   stays at the seam of `breadeggs`.

## Risks

- **A token of a replaced anchor reaches the reconcile** — only if the
  shell kept an older answer's token, which B103's "every answer sets
  it" rule prevents; the replaced-token test in step 3 and V5's
  fallback cover it.
- **The fake answers what the core does not** (a token when no caret,
  a token surviving the next edit): the tests would pass on a shape the
  core refuses. The fake follows the core tests' claims of step 3.
- **B103's tests that force the held anchor to row 0** (`rebase = (_)
  => 0`) would, with one rebase for every anchor, move the answered
  one too: the fake has to let the answered token and the held anchor
  move differently, or those tests lose their claim.
- **The regeneration conflicts with another message change** if both
  are in flight: the boundary keeps this one alone.
