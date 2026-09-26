# Log — T045

## Base and plan re-check

Branch `test/T045-a-pull-moves-the-view-by-one`, cut at ebeff18 (main
with B115's tie and B151's `ViewLog::restart`).

The plan's line numbers moved; its claims hold:

```yaml
KEPT:            view_log.rs:26 at the base (the comment above it
                 grew, so it is :42 now); absorb :86-97, holds :75
watch:           loro/document.rs:735-761, one TextChange per text
                 container per Loro event — unchanged
Loro import:     loro-internal 1.16.0 src/loro.rs:608-712 — one
                 calc_diff_internal old vv to new, one InternalDocDiff,
                 one emit_events per import; read at the line
one import/pass: account/notes.rs:488-519, refresh_open_note imports
                 export_delta(session version) once
B151 restart:    editor.rs:391, on a reset the log clears and the view
                 moves one past the highest; a reset pass is still one
                 step of the count, so the per-pass bound is unchanged
```

## Baseline (before the first edit)

```text
text_changes:      test result: ok. 9 passed; 0 failed
application_view:  test result: ok. 61 passed; 0 failed
git diff --stat -- mobile/ frontend/ backend/     (empty)
grep -n "per import" .../view_log.rs              exit 1, no hit
```

## A Loro fact the plan did not state

The title in the document test, typed as 70 commits each inserting at
0, comes back as one change whose delta is 70 separate `Insert(1)`
items, not `Insert(70)`: Loro does not coalesce adjacent inserts in
the delta. It is still one change per text, which is the claim; the
test sums the inserted lengths instead of matching the delta.

## Mutations (each reverted; the tree was clean of them before commit)

Mutation A, in `keepclone-document/src/loro/document.rs` `watch`: each
container's delta split into one `TextChange` per edit, so a change is
counted per remote edit rather than per import.

```text
an_import_of_many_commits_reports_one_change_per_text:
  panicked at text_changes.rs:113:5  left: [Body, Body, … Title, Title, …]
                                     right: [Body, Title]
one_pass_of_more_changes_than_the_log_keeps_moves_the_view_by_one:
  panicked at application_view.rs:624:5
  assertion `left == right` failed: one import, one change  left: 70  right: 1
```

Mutation A plus the view assertion removed from the facade test, to
show its second half bites on its own:

```text
panicked at application_view.rs:627:5:
Refused { failure: ViewOutOfDate { note_id: "…", view: 0, held: 70 } }
```

## Done gate

```text
cargo fmt --check                                  exit 0
cargo clippy --all-targets -- -D warnings          Finished, no warning
cargo test --no-fail-fast                          80 binaries, 1263 passed, 0 failed, 46 ignored
git diff --stat -- mobile/ frontend/ backend/      (empty)
src comment-only grep                              nothing (exit 1)
grep -n "per import" view_log.rs                   27:/// **An entry is one per import or commit per text, not one per remote
```

## Lead, before accept
- Tip a556344b on ebeff18; the fresh review accepted with no defects (text_changes 10, application_view 62; the per-edit mutation reddens both new tests).
