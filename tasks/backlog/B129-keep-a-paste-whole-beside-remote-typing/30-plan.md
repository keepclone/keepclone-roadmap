# Plan: B129

Prepared against `86f316a7`; line numbers are from that commit. **The
plan stops at a fork**: two design questions, each with more than one
sound shape, go to a design-sparring round before execution ("The
fork"). Everything outside the fork is written to hold whichever shape
the round picks.

## Open to veto (defaults taken in preparation)

```yaml
V1_the_fork_is_not_decided_here:
  default: both questions go to a design-sparring round
  rejected: a preparer's default for each
  why: the paste options touch B115's V1 (the maintainer's, 2026-09-26)
    and the shell's paste; the replacement options touch the tie per
    unseen change that B115 rejected. Neither is an obvious default
V2_one_task_for_both_cases:
  default: the round decides both, and the task stays one
  rejected: split now into the replacement and the paste
  why: the two share the tie code, the tests and the doc paragraph; if
    the round takes P-a (it adds the mobile shell), the lead may split
    the paste off then
V3_the_replacements_expected_text:
  default: wond + REMOTE replaced by Wonder reads WonderREMOTE, at the
    note's start and on a later line (both fork options give it)
  rejected: REMOTEWonder (today)
  why: the other device typed after the word; Keep keeps it after
V4_the_aWXXc_regression_stays_in_this_task:
  default: named in the description, fixed here if the round takes R-b
  rejected: a task of its own
  why: same cause (the side of this device's deletion is lost), same
    code, same tests
V5_components:
  default: core only until the round; mobile is added if it takes P-a
V6_no_device_check:
  default: no phone or emulator check gates it
  why: the window is milliseconds and cannot be produced by hand
    (B115's Risks); the core's tests drive the real boundary
```

## Analysis

```yaml
the tie (core/crates/keepclone-core/src/application/editor.rs):
  289-319 edit: rebased() maps the operation, then account_for() hands
          the same tie to the log's rebase
  426-442 caret_tie: Backward, unless the two mappings differ and
          `before` is a line's start in the document *now*
          (account.note_starts_a_line); HoldCaret and InsertText share it
  653-665 typed_tie: caret_tie for InsertText, Backward for the rest
  592-596 absorb_unseen; 677-700 account_for (absorbs what the
          operation wrote beyond itself, D3: the list marker)
the log (core/crates/keepclone-core/src/application/view_log.rs):
  151-175 ViewLog::rebase: every kept entry against the applied
          operation, both halves with one tie (the trap "An insertion's
          tie is decided once, and both halves of the rebase read it")
  276-337 rebase_operation; 344-350 tie_of: InsertText and TitleInsert
          take the typed tie, SplitLine and the rest Forward
  510-559 transform: a deletion never ties; the entry keeps no record
          of which side of a deleted span its insertion stood on
  entries are keepclone_document::TextChange (deltas of lengths, no
          text, no origin)
the shell (mobile/lib/notes/editor/input/body_operations.dart):
  26-32   a replacement is a delete, then an insert
  71-80   a paste is pieces: InsertText, SplitLine per \n, InsertText
the core already takes a \n inside InsertText
  (keepclone-document/src/editor/text.rs:24-25, 51-54): it splits the
  line as a return does, without a marker's continuation;
  core/doc/architecture/document.md:588-593 are its paste rules
docs stating today's answer:
  core/doc/architecture/application-api.md:1346-1373 (the paste cost
    named as a cost), 1375-1395 (the trap)
  core/doc/architecture/document.md:1243-1247, 1268-1278 (the trap's
    last sentence: decide "the same way against the document")
```

Traced and probed (description, Context): the paste splits because its
text takes the typed tie and its return V1's Forward; the replaced word
moves because the delete leaves the other device's insertion on a
line's start, and `caret_tie` reads the line start after this device's
own delete. The probe also showed the mid-line mirror,
`milk |wond` + `REMOTE` at 5 replaced by `Wonder` reading
`milk WonderREMOTE`; `aWXXc` pins it today.

**No message changes under any option below.** `Operation::InsertText`
already carries a `\n`; no binding is regenerated. The view log lives
in memory, so no stored shape and no wire format moves.

## The fork

`|` is the caret the shell drew; the remote text landed unseen before
the operations, which all name the older view.

### Fork A: the replaced word

```yaml
R-a, a line-start mark at absorb:
  shape: each unseen insertion carries whether it landed on a line's
    start, decided against the document when it is absorbed (an import
    in absorb_unseen, the marker in account_for); caret_tie reads the
    mark of the insertion at the tie instead of the document now
  gives: wond| line start -> WonderREMOTE; milk\nwond| -> WonderREMOTE
    on line 2; |wond + REMOTE at 0 -> REMOTEWonder; marker and D1 stay
  leaves: milk |wond + REMOTE -> milk WonderREMOTE and aWXXc (wrong by
    Keep, as today); ZXXWbc unchanged
  costs: one bool per insertion through transform; the trap's "against
    the document" becomes "against the document as the insertion
    landed"
R-b, a side-of-own-deletion mark:
  shape: when the log's rebase meets this device's deletion, an unseen
    insertion at the deleted span's end is marked "after", one at its
    start "before"; caret_tie answers Backward for "after" and Forward
    for "before", over the line-start rule; unmarked insertions keep
    today's rule
  gives: every replacement row of the probe as Keep reads it, the
    mid-line mirror included (milk REMOTEWonder); aWXXc -> aXXWc
  sub-choice: with insertions of both marks between the two mappings
    (ZXXWbc: Z before the deleted a, XX after it), one tie cannot land
    between them. R-b1 keeps one tie there (today's answer); R-b2 ties
    per unseen change (ZWXXbc, Keep's), which is the shape B115
    rejected as "a third rule the caret does not follow" - the caret
    would have to follow it, through the same per-entry list
  costs: a mark through transform, set at the rebase; flips aWXXc
    (and ZXXWbc under R-b2); the property test's model learns it
rejected:
  a Replace operation on the wire: a message change and a binding
    regeneration for what the log can carry
  the shell sending insert-then-delete: every shell would carry it,
    mark expansion at the insert point changes, and the mid-line
    mirror stays wrong
  reading the document as it was before this device's pending
    operations: a copy of an old version per keystroke, the alternative
    ADR-0043 rejected
```

### Fork B: the paste with a line break

```yaml
P-a, one operation, tied as a return:
  shape: the mobile shell sends an inserted run holding a \n as one
    InsertText (a lone \n stays SplitLine); typed_tie answers Forward
    for an InsertText holding a \n, as a return
  gives: WondREMOTEa\nb - Keep's answer in a text note and in a list
    (REMOTE stays on the item); a paste is one undo step (as pieces
    it is several today, since a return ends the typing step,
    document.md 1286-1294 - read, not probed); a paste without a \n
    keeps the typed tie
  costs: a shell change in a core task; the paste's breaks follow the
    core's insert_text rules (no marker continuation; document.md
    588-593 on a checklist) instead of SplitLine's; the test
    a_paste_with_a_line_break_at_an_items_end_makes_three_items
    describes pieces and is rewritten
P-b, a run keeps its tie:
  shape: the core remembers where this device's last insertion against
    a view ended and its tie; an InsertText or SplitLine at exactly
    that end, against the same view, takes the same tie
  gives: Wonda\nbREMOTE; core only
  costs: e typed, then a return, in the window reads Wonde\nREMOTE, not
    WondeREMOTE\n - the maintainer's V1 answer moves for a return after
    typing; in a list REMOTE goes to the new item, which Keep never
    does; one more piece of state per note
P-c, leave it:
  gives: WondaREMOTE\nb - Keep's list answer, not its text note's
  costs: the first acceptance criterion is dropped; the cost paragraph
    in application-api.md stays
rejected:
  SplitLine taking the typed tie: undoes V1, the maintainer's
```

### Recommendation

**R-b1 and P-a.** R-b is the cause: the log loses which side of this
device's deletion the other device's text stood on, and the line start
is only where that shows. It fixes the two rows the task names and the
mid-line mirror B115 introduced, each to Keep's answer, with one tie
still decided once. R-b2 adds the note-start mixed case at the price of
a per-entry tie; the round decides whether that is worth it. P-a is
the only option that matches Keep in both a text note and a list, and
it makes a paste one undo step; its cost is the shell change and the
paste rules moving to the core's own. P-c is the fallback if the round
does not want a shell change in this task.

Interaction, for the round: a paste holding a `\n` over a selection
(R-b's "after" mark, P-a's Forward) needs one precedence; R-b's mark
first (the replacement takes the deleted text's place) is the default
this plan would take.

## Implementation Strategy

Holds for any option:

1. **The tie is still decided once, before the operation runs**, in
   `editor.rs`, and handed to both halves of the rebase (the trap at
   `application-api.md:1375`). A mark read by `caret_tie` is read
   there, never recomputed in `account_for`.
2. **HoldCaret and the typed insertion keep one rule.** Whatever moves
   the keystroke moves the held caret at the same point, so the caret
   is drawn where the next character lands.
3. **Marks live in the view log**, beside the entries, never in
   `keepclone_document::TextChange` or `TextEdit`.
4. Written after the round: the chosen shapes, their steps, and the
   tests list below cut to them.

## Files to Modify

```yaml
any option:
  core/crates/keepclone-core/src/application/editor.rs: caret_tie and
    typed_tie read the new answer
  core/crates/keepclone-core/tests/application_view.rs: the new tests,
    the flipped ones, the property model
  core/doc/architecture/application-api.md: 1346-1373, the trap at 1375
  core/doc/architecture/document.md: 1243-1247 and the trap's last
    sentence (1276-1278)
R-a or R-b:
  core/crates/keepclone-core/src/application/view_log.rs: the mark on
    an unseen insertion, carried through transform and rebase
P-a:
  core/crates/keepclone-core/src/application/editor.rs: typed_tie for
    an InsertText holding a \n
  mobile/lib/notes/editor/input/body_operations.dart and its tests
  mobile/doc/architecture/editor.md if it describes the pieces
P-b:
  editor.rs or view_log.rs: the last insertion's end and tie per note
```

## Tests: the claims

Each through `Session::dispatch`, in `application_view.rs`; the
executor picks the mutation that turns each red.

```yaml
the paste lands whole on the side the round picked, both peer orders
a word replaced at the note's start reads WonderREMOTE, and on a later
  line milk\nWonderREMOTE
the other device typing before the word at a line's start still reads
  REMOTEWonder
a caret held at the replacement point resolves where the replacement
  then lands
B115's rows that must not move: the automatic list marker
  (1. milk\n2. oats), D1 (milk\noats\nxtea), a lone return at the tie
  (WondREMOTE\n and the checklist "milk 2L" / ""), the title rows
under R-b: milk |wond replaced reads milk REMOTEWonder; aWXXc becomes
  aXXWc (its name and doc say what W's place now follows)
under R-b2: ZXXWbc becomes ZWXXbc
under P-a: a paste with a \n is one undo step; the checklist paste test
  states the core's paste rule
every_character_ends_up_where_the_two_devices_put_it: its model states
  the new rule, seeds unchanged
```

## Task Checklist

0. **Design-sparring round** (the lead arranges it): decide Fork A and
   Fork B; write the outcome into this plan (Strategy, Files, Tests,
   the veto table) and the side into the first acceptance criterion;
   add `mobile` to `components` if P-a.
1. Baseline the three core gates on the untouched tree.
2. Write the new tests; record each red, or the green the list says
   must stay, in `40-log.md`.
3. The chosen mark or rule; B094's and B115's tests green.
4. Flip the named existing tests and the property model; record each
   old and new answer.
5. Docs and the traps; the gates (and the mobile gates under P-a).

## Boundaries

```yaml
messages.rs, core/bindings/:
  untouched under every option above; a shape that needs them is
  back to the lead
keepclone-document (TextChange, TextEdit, anchor, resolve,
  starts_a_line, insert_text):
  untouched - the marks are the view log's; the anchor's line-start
  rule is B094's
B115's V1 (a lone return ties Forward):
  must not move, unless the round takes P-b and says so
the current-view path:
  an operation naming the view the core holds reads no document,
  decides no tie and sets no mark (one comparison)
Backspace, DeleteForward, DeleteText, TitleDelete, marks, over():
  their anchoring and spans do not move
mobile/ outside body_operations.dart and its tests:
  untouched, and all of mobile/ unless the round takes P-a
B222 (line operations refused after a body change):
  separate; ViewIsStale stays as it is
```

## Definition of done

Product checks the paths imply:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile && fvm dart format .          # P-a only
cd mobile && fvm flutter analyze        # P-a only
cd mobile && fvm flutter test           # P-a only
```

Assumptions about the tree, for the executor to check first:

```yaml
- caret_tie is the one place the typed and the held tie are decided
  (editor.rs:426), and typed_tie its only caller for operations
- ViewLog::rebase is the only place an entry is transformed against
  this device's operation
- bodyOperations is the only path that turns a pasted \n into a
  SplitLine (a return from the keyboard goes through _splitRow and
  sends SplitLine itself)
- no other test in core/ pins the paste or the replacement answers
  besides the ones named above
```

## Risks

```yaml
a mark set in one frame and read in another: an entry rebased against
  a later operation must carry its mark, and lose it when the span it
  refers to is no longer this device's deletion; the two-operation and
  property tests are what would show it
the caret and the keystroke parting: if the mark is read for the
  keystroke and not for HoldCaret, the caret is drawn on one side and
  the text lands on the other
P-a, the document as judge: if insert_text with a \n on a checklist
  reports a delta other than one insertion of the text's length,
  account_for counts the paste as unseen and the shell reconciles;
  what follows in flight is then read through it
P-a, paste rules: a paste in a "1. " list stops continuing the marker
  and follows document.md 588-593 on a checklist; the round should
  know it is a visible change
```

## Re-score

```yaml
impact: 2                 # unchanged: one window, no text lost
confidence: 5             # unchanged
ease: 2                   # was 3: the recommended shapes reach the
                          # log's transform and, under P-a, the shell
ICE: 20
evidence_confidence: 9    # was 7: both cases reproduced at 86f316a7
ai_confidence: 3          # two forks open for the design-sparring round
```
