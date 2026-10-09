# B136 — result

Branch `fix/B136-keep-note-copy-when-nothing-changes`, cut from
31194dff (main, B147's merge), two commits, tip
**743eb61b11f539b37608fca081157db3c79b9a1f**. d1a49036 adds AC4's
test, which holds on the base; 743eb61b is the fix and carries
`Closes B136`. Under a lead: the lead ran `roady task ready` and
`start`, holds `roady task review` and the store commit, and gave
permission to commit on the task branch.

## Commit

```text
fix(sync): keep the open note's copy when a write changes nothing

A write into an open note that applied nothing threw away the engine's
decoded copy of the note: picking the colour the note already has made
the next keystroke decode the row again. A note opened and not typed
into, or one a pull had just written, never got a copy, so every sync
tick decoded it about ten times. That decode grows with the session,
to about 3 ms after 1,600 keystrokes.

A merge that applies nothing and leaves nothing waiting now puts back
the document it holds: the copy it took, or the row it decoded, taken
in for editing. That document is still exactly the row's decode. A
merge refused as waiting keeps nothing, as before.

Closes B136
```

## Summary

One behaviour change, in `keepclone-sync` `engine.rs`: `merge_edit`'s
`!imported.applied` branch calls a new `Kept::keep_unchanged`, which
keeps the merge's document under the unchanged row's bytes. A document
the merge decoded itself is first taken in for editing (`held_as`);
one `for_editing` refuses is not kept and the write still answers
`Ok(false)` (V3). The pending refusal stays above it, unchanged. A
record no shell holds open keeps nothing and builds no editing form,
as before. No caller, public item, message, binding, schema or Dart
change.

Where to look: `engine.rs` `Kept::keep_unchanged` and the `!applied`
branch; then the five new tests.

## Acceptance Criteria

```yaml
AC1_no_op_command_keeps_the_copy:
  evidence: application_sync.rs
    a_colour_the_note_has_leaves_the_next_keystroke_decoding_nothing
    (SetColour to the colour the note has, then a keystroke, through
    the facade)
  base: red, 3 note rows decoded (B136-red-core.txt)
  branch: green, 0
AC2_read_only_and_pulled_note:
  evidence:
    - application_sync.rs
      a_note_open_only_to_be_read_is_decoded_by_its_first_tick_at_most:
      the tick after the open's own pass decodes nothing
    - application_sync.rs
      an_open_note_a_pull_reached_is_decoded_by_that_tick_at_most: the
      tick after the pull decodes nothing, and the session reads
      "oat milk"
  base: red, 10 and 9 decodes (B136-red-core.txt)
  branch: green, 0 and 0
AC3_refused_edit_leaves_no_copy:
  evidence: engine.rs
    a_local_edit_refused_on_an_open_note_leaves_no_copy_to_merge_into:
    after a refused shallow-past edit, the next write decodes the row
    once and stores "km", none of the refused edit
  base: green (as the plan said)
  can_fail: red when the refused document is kept (2 decodes, 3 wanted;
    B136-mutation-keep-refused.txt) and when the !applied branch is
    moved above the refusal (answers Ok; B136-mutation-order.txt)
AC4_no_op_write_does_not_hide_a_pull:
  evidence: account_sync.rs
    a_missed_pull_reaches_the_session_after_a_write_of_nothing: a pull
    lands, the refresh fails, the session writes the colour it has, the
    next pass brings "oat milk"
  base: green (as the plan said)
  can_fail: red when kept_note_is_current skips the version compare,
    with B117's keystroke case (B136-mutation-version.txt)
AC5_B117_B050_tests_unchanged:
  evidence: git diff 31194dff shows no B117 or B050 test edited; the
    only edited test is V4's (rewritten, as the lead decided); the
    helper rows_a_tick_decodes now calls rows_a_quiet_tick_decodes,
    doing the same steps. All green in the full run
AC6_core_gate: fmt, clippy and cargo test clean (Tests)
V4:
  evidence: engine.rs
    a_write_that_applies_nothing_keeps_an_open_notes_copy_for_editing
    (one editing form built, at most 20 pieces over a 300-write row)
    and a_write_of_nothing_to_a_closed_note_builds_no_editing_form
  base: the first red (0 forms built, 1 wanted; B136-red-sync.txt)
```

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:
  - merge_edit: the !applied branch keeps the document (one line)
  - Kept::keep_unchanged: new; keeps the unchanged document, editing
    form for a decoded one, nothing when that form is refused
  - doc comments: KeptDocument, KeptDocuments::take and ::keep,
    Kept::held_as (the "asked only of a merge that applied" line
    removed), merge_edit
  - tests: V4's rewrite into two tests; AC3's test
core/crates/keepclone-core/src/account/notes.rs:
  nothing_reached's doc comment only
core/crates/keepclone-core/tests/application_sync.rs:
  rows_a_quiet_tick_decodes (new helper, used by rows_a_tick_decodes);
  AC1, AC2a, AC2b
core/crates/keepclone-core/tests/account_sync.rs: AC4
core/doc/architecture/sync.md: the kept-copy section; a new paragraph
  "A merge that applied nothing keeps its document too"
core/doc/architecture/application-api.md: the tick trap's yaml, a
  paragraph on the read-only note, the AC4 case and the counting tests
```

## Tests

```yaml
cargo fmt --check: clean (B136-fmt.txt)
cargo clippy --all-targets -- -D warnings: clean (B136-clippy.txt)
cargo test --no-fail-fast: 96 binaries, 1586 passed, 1 failed,
  55 ignored (B136-test.txt). main has 1581 passed; this branch adds
  6 tests, so 1587 in all. The one failure is T088's
  a_tick_costs_the_same_late_in_a_session (5.29 -> 26.60 ms under
  load); run alone it passes (B136-guard-after.txt)
cairn adr check: no findings (B136-adr-check.txt)
cairn arch check: no findings (B136-arch-check.txt)
T115's three greps (doc/toolbox.md): each printed nothing
tick guard a_tick_costs_the_same_late_in_a_session, --nocapture:
  base 4.29 -> 4.30 ms (B136-guard-base.txt)
  branch 5.04 -> 5.16 ms, alone (B136-guard-after.txt)
  both runs early to late about 1.0x. The absolute figures differ
  with host load: another core run shares the machine. The guard
  types into its note, so the read-only case does not reach it
```

All outputs are in the scratchpad the lead gave, prefixed `B136-`.

## Documentation

- `sync.md`: "Only a keystroke's merge ... puts back what it wrote"
  and "A merge that applied nothing keeps no copy" made true again;
  the new paragraph says why keeping is safe and which writes reach it.
- `application-api.md`: the tick trap's "next keystroke" entry, a
  paragraph on the note nobody types into, the AC4 case beside B117's.
- Left alone: `sync.md`'s waiting-row trap and "A local edit's import
  never waits" (Boundaries); no ADR.

## Steps the lead took over

`roady task start`, `roady task review`, the store commit; the branch
was cut from main's hash; the commit on the task branch is made here
with the lead's permission.

## Follow-up

- V3 is not tested: no note was found that reads but that
  `for_editing` refuses. The branch is one `.ok()` with its reason in
  `keep_unchanged`'s doc comment.
- V6: T031's line on `apply_to_note`'s unconditional write stays
  T031's; with this change that write no longer costs a decode.
