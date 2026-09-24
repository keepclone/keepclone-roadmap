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
B094 (in progress):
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

## Open question: whether to change the tie

```yaml
A_leave_it:
  what: document the window beside B094's caret rule; nothing moves
  for:  one keystroke, only while another device types at the caret
  cost: the split word stays possible, and the caret and the keystroke
        disagree about which side of the remote text they are on
B_the_operation_goes_first:
  what: an insertion point computed against an older view lands before
        a remote insert at its offset, agreeing with B094's held caret;
        both halves of the transform flip together, so they still
        compose
  for:  the caret and the text the person types agree
  cost: the rebase's composition argument and its tests are redone;
        Anchoring's doc and application-api.md's tie paragraph change
```

# Goal

A keystroke typed against a view older than a remote insert at the
caret lands where the caret is drawn, or the window is documented as
accepted, by the maintainer's choice.

# Acceptance Criteria

- A core test through the application API types at `Wond|`, absorbs a
  remote `REMOTE` at 4, then sends `e` against the older view, and
  asserts the chosen text.
- If B: every existing rebase test holds, and a test pins that the two
  halves of the transform still compose across two unseen entries.
- `view_log.rs`'s tie comment and `application-api.md` state the rule.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` clean.

# Evidence

- B094's `10-description.md` (D3) and `30-plan.md` (Risks)
- `core/crates/keepclone-core/src/application/view_log.rs:28-39,
  107-130, 217-265`
- `core/doc/architecture/application-api.md:750-756`
