# Keep a keystroke typed against an older view before a remote insert at its offset

# Abstract

`B094` keeps the *held caret* before text another device inserted
exactly at it (`Wond|REMOTE`). It deliberately leaves the operation's
tie alone (its D3): a keystroke the shell computed against a view
older than that insert, at the same offset, still lands **after** the
remote text. Typed in the window between the pass that brought the
insert and the reconcile that shows it, the keystroke splits the word:

```text
Wond|  + remote REMOTE at 4  + `e` typed against the older view
caret after B094: Wond|REMOTE
text:             WondREMOTEe   (the e lands past the remote text)
```

# Context

```yaml
core, at f14ed83 (keepclone-core/src/application/view_log.rs):
  28-39   Anchoring: an insertion point is Forward - it "holds on to the
          text that followed it"
  107-130 ViewLog::rebase: the entry wins the tie in both calls
          (transform(entry, op, Left); transform(op, entry, Right)); the
          comment names it the rule Anchoring::Forward states
  217-265 rebase_operation: InsertText, SplitLine, TitleInsert and
          DeleteForward map Forward; Backspace maps Backward
core docs:
  core/doc/architecture/application-api.md:750-756 "The tie is
    answered the same way in both directions"
B094 (done, e511e93):
  10-description.md D3_operation_tie_stays: the window is one
    keystroke (the reconcile runs in the first gap between two
    answered keystrokes), and flipping the tie reopens the rebase's
    composition proof; "to be filed as its own finding"
  30-plan.md Risks: "D3's window: a keystroke typed between the pass
    and the reconcile still lands after the remote text and splits the
    word"
```

The tie decides only where this device's own insert is placed; Loro
merges it by identity, so either answer converges across devices.
The cost of changing it is the proof, not convergence.

Keep shows no remote caret and was not checked for this; nor was the
old client.

## Decision: the operation goes first

The maintainer decided on 2026-09-24 to fix it rather than document
the window (the former shape B; A, "leave it", is not taken). An
insertion point computed against a view older than a remote insert at
the same offset lands **before** that insert, by the rule `B094` gave
the held caret (`Application::held_offset`, `application-api.md` "A
held caret ties the other way"):

```yaml
the_rule, as B094 states it for the caret:
  default:        before the remote insert (Anchoring::Backward)
  a_line_start:   after it, where "before" is a line's start in the
                  document (a return on the item above leaves a
                  row-start keystroke on its row)
which_operations: >-
  the insertion points that type text - InsertText, TitleInsert (the
  title has no line start, so it is always before). SplitLine keeps
  Forward (the decision below). DeleteForward and every range keep
  their mapping: a forward delete placed before the remote text would
  delete a character nobody saw, which Anchoring exists to prevent
```

## Decision: a return keeps Forward, Keep's way

Preparation defaulted a return to the keystroke's rule (the plan's V1:
`Wond|` + `REMOTE` + a return reads `Wond\n|REMOTE`; a checklist return
at `milk|` after the other device appended ` 2L` reads `milk` / ` 2L`).
The maintainer chose the alternative on 2026-09-26: **`SplitLine` keeps
`Forward`**. The other device's appended text stays on its item and the
new row is empty, which is how Keep behaves: Keep's list items are
separate texts, and a return at an item's end makes a new item after it
whatever another device appended.

```yaml
Wond| + REMOTE at 4, return at 4:        WondREMOTE\n|
milk| + " 2L" appended, return at 4:     "milk 2L" / ""   (new row empty)
cost: a second rule beside the keystroke's, which is one match arm in
  rebase_operation (SplitLine maps Forward, and passes Forward to the
  rebase); a paste the shell sends as InsertText and SplitLine pieces
  is placed by two rules at its line break
```

**Both halves of the transform still compose.** `ViewLog::rebase` is
Jupiter's other half (B094's `30-plan.md`, the view log; `D3`): after
an operation is applied, every kept entry is transformed against it
and it against every entry, and today the entry wins the tie in both
calls (`transform(entry, op, Left)`, `transform(op, entry, Right)`),
which is the same answer `rebase_operation`'s `Forward` gives. Once
the operation goes first, both calls must say so, and with the
line-start exception the answer is per tie, not fixed: the tie
`rebase_operation` decided for an operation is the one `rebase` uses
for it, or an operation carried from one unseen entry to the next
sits an insertion off and the entry after it is read against a
position nothing stands at. The composition argument, the comment on
`rebase` and `application-api.md`'s tie paragraph are redone for it.

The tie decides only where this device's own insert is placed; Loro
merges it by identity, so either answer converges across devices.

# Goal

A keystroke typed against a view older than a remote insert at the
caret lands where the caret is drawn: before the remote text, except
on a line's start, as `B094` places the caret. A return at that tie
stays after the remote text, so the new row is empty, as in Keep.

# Acceptance Criteria

- A core test through the application API types at `Wond|`, absorbs a
  remote `REMOTE` at 4, then sends `e` against the older view: the
  text reads `WondeREMOTE` and the caret stands after the `e`. Seen
  red on today's code, and run in both peer orders.
- The reverse race: the other device, with its own view log, absorbs
  this device's `e` and sends `REMOTE` at the same offset against its
  older view; both devices read `WondREMOTEe` (the device that places
  second keeps its text at its caret). Both peer orders.
- A return at the tie keeps `Forward` (`SplitLine`, the maintainer's
  V1 decision of 2026-09-26): `Wond|` + `REMOTE` + a return reads
  `WondREMOTE\n`, the answer's caret at 11; a checklist return at
  `milk|` after the other device appended ` 2L` reads `milk 2L` and an
  empty row. A mutation flipping `SplitLine`'s arm to the keystroke's
  tie turns it red.
- A core test for `B094`'s line-start case (its D1, a row-start caret
  and a return on the item above): a keystroke sent against the older
  view lands where `held_offset` puts the caret, on its own row.
- A core test for the title: `TitleInsert` against an older view at a
  remote title insert's offset lands before it.
- A test pins that the two halves compose: two operations named
  against one older view, across two unseen entries with inserts at
  the operations' offsets, land where the caret is drawn and the view
  log's entries read against the text as it now stands (a third
  operation lands right).
- `DeleteForward` and range operations map as they did; every existing
  rebase and view-log test holds, or its change is the rule's and is
  named in the log. The ones the rule flips are known (the plan's
  Tests): row 3, the second operation through two unseen changes, the
  delete beginning where the other device inserted, and the property
  test's model. Row 13 (the note's start), row 22 (the automatic
  marker) and every `B094` test stay green.
- `view_log.rs`'s `Anchoring` doc and `rebase` comment, and
  `application-api.md`'s paragraphs "The tie is answered the same way
  in both directions" and "A held caret ties the other way" state the
  one rule for the caret and the keystroke, and why a return keeps
  `Forward`.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` clean. No message change.

# Evidence

- B094's `10-description.md` (D3) and `30-plan.md` (Risks)
- `core/crates/keepclone-core/src/application/view_log.rs:28-40,
  116-130, 218-272` (at d04fe2b)
- `core/doc/architecture/application-api.md:758-773` (the tie, and
  the held caret's)
- `core/crates/keepclone-core/src/application/editor.rs` `held_offset`
- The maintainer's decision of 2026-09-24: fix it, the operation goes
  first
- The maintainer's decision of 2026-09-26 (V1): a return keeps
  `Forward`, Keep's way
