# Log — B080

## Execution

Branch `fix/B080-purge-outside-undo`, cut from 2054129 (main at the
start; the plan was written against 2bf9507, and the landings between
are Dart only, so the purge loop the plan names is unchanged there).

Gate run against `CARGO_TARGET_DIR=<main checkout>/core/target`, not
the plan's agent2 target: another core agent held that one. The gate's
diff-stat is taken against 2054129, the branch's base.

### Baseline, before any edit

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:                                 all green, 0 failed
diff-stat core/bindings, mobile rust dir:   nothing
```

### Red first, on today's loop (a remove_label per id)

```yaml
purging_a_label_leaves_an_open_note_no_undo_step_and_no_id_to_undo:
  red: "Undo answered Edited { changed: true, can_undo: true, .. }"
an_edit_made_before_a_purge_is_one_undo_away_and_brings_back_no_id:
  red: "title after one Undo: left \"oat milk\", right \"milk\" — the
        undo took back a purge step, not the typing"
```

### Mutations, each alone on the finished code, then restored

```yaml
1 (the loop calls session.remove_labels(&carried)?.changed — option A):
  purging_a_label_leaves_an_open_note_no_undo_step_and_no_id_to_undo:
    red, "Edited { changed: true, can_undo: false, can_redo: true }"
  (an_edit_made_before_a_purge_... red too)
2 (Session::strip_labels: document.commit() for commit_outside_undo()):
  an_edit_made_before_a_purge_is_one_undo_away_and_brings_back_no_id:
    red, title after Undo left "oat milk"
  (purging_a_label_leaves_... red too)
3a (editor::strip_labels answers Ok(changed || true)):
  stripping_ids_the_note_does_not_carry_answers_false_and_writes_nothing:
    red, "assertion failed: !stripped_here"
3b (Session::strip_labels: `if stripped || true` — always commit):
  green: an equivalent mutant. The session commits before the strip,
  so nothing is pending, and commit_outside_undo with nothing pending
  writes nothing (Document's contract). No test can tell it apart.
4 (the open loop skipped: `if false && session.strip_labels(..)`):
  purging_a_label_takes_it_off_every_note_carrying_it (account_sync):
    red, panicked at account_sync.rs:209
  purging_a_merged_label_takes_its_alias_off_a_stored_note: green (the
  stored branch); application_account: green
```

### The typing-step question, measured

Probe (a throwaway test, since turned into
`typing_on_after_a_strip_is_a_step_of_its_own`), without ending the
typing step in `strip_labels`: "tea" typed, the strip, "sou" typed
inside the interval, then undo twice.

```yaml
after one undo:  ["tea"], labels {home}, can_undo true
after two:       [""],    labels {home}, can_undo false
```

The strip folds into no group: one undo takes the typing whole and
brings back no id. The typing before and after the strip undo as two
steps, but "sou" undid as one, not three: Loro 1.16 splits the step at
a commit outside undo and keeps the group open (the reviewer's reading,
confirmed below). So `strip_labels` does not end the typing step; an
end-step call there was first added on a misreading (that Loro closed
the group) and dropped in review as redundant: with it gone,
`typing_on_after_a_strip_is_a_step_of_its_own` passes unchanged, and a
strip that takes nothing off writes nothing and splits nothing.

### Review round (accept, three low items)

```yaml
1 an unconditional end-step split the typing for a purge the open note
  did not carry: the call is dropped (above), and the doc comment and
  document.md's trap say what Loro does. Pinned by
  a_strip_of_ids_the_note_does_not_carry_leaves_the_typing_one_step:
  mutation `self.end_typing_step();` first in strip_labels: red, one
  undo left ["tea"], not [""]
2 V4 pinned (pending toggle and armed edit survive a strip):
  a_toggle_pressed_before_a_strip_still_shapes_the_next_keystroke and
  the_backspace_after_a_strip_still_takes_the_automatic_edit_back:
  mutation `self.pending = None; self.armed = false;` in strip_labels:
  both red ("assertion failed: bold_at(&session, 0)"; left ["•"],
  right ["* "])
3 application-api.md's 104-character line rewrapped
```

document.md's typing-step list lost the entry saying a strip ends the
step, since it does not.

### Beyond the plan's file list

`application-api.md` "A list command on an open note is an undo step"
cited `purge_label` as working that way; it no longer does, so the
example is dropped. A different paragraph from the purge one B075
shares; a text merge either way.

### Rebased onto e9f2ba1 (the coordinator, before review)

Main moved past 2054129 with B073 (Dart) and F125 (core). One conflict,
the import list of `keepclone-core/tests/application.rs`: F125 added
`Delivery`, this branch `Operation`; both kept. After the review
round the branch is again one commit, on e9f2ba1. Gate rerun with
sources touched: fmt clean, clippy clean, `cargo test` 899 passed and
0 failed, and the diff-stat of the generated files against e9f2ba1
prints nothing.
