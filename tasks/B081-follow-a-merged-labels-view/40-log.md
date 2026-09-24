# Log — B081

## Baseline (6a34cb1, before the first edit)

```text
cd core && cargo fmt --check                              exit 0
cd core && cargo clippy --all-targets -- -D warnings      exit 0
cd core && cargo test          1046 passed, 0 failed, 39 ignored
cd mobile && fvm flutter analyze    No issues found!
cd mobile && fvm flutter test       02:08 +1352: All tests passed!
```

Every cargo line ran with the lead's
`CARGO_TARGET_DIR={keepclone}/agent2/core/target`, the
core sources touched first, not the plan's hardcoded one (the same path,
as it happens, but assigned rather than assumed).

## Plan corrections

- The plan's line numbers were stale at 6a34cb1 (the lead's seam map
  had the current ones). `labels()` switched from `account.labels()` to
  `account.labels_snapshot()`, as `carried_marks` reads, so `listed`
  answers entries and aliases from one read of the record.
- The aliases are computed in the document crate
  (`Labels::aliases_by_survivor`, beside `carried_ids`) and reached
  through the existing `labels_snapshot`; the core's `account/labels.rs`
  needed nothing new.
- The plan's collision/idempotence line runs `git -C ../../..`, which
  the worktree guard refuses; the second regeneration was checked with
  a plain `git diff --stat` from the worktree root instead.
- The done gate's "grep known limit" line: `labels.md` holds none.

## Red before green

Document crate, `aliases_by_survivor` stubbed to `BTreeMap::new()`:

```text
test every_alias_is_named_under_the_label_its_chain_ends_at ... FAILED
  left: {}
 right: {"l0": {"l1", "l2"}}
```

Same, under the plan's second mutation (every `Merged` grouped by its
`into`, not resolved):

```text
test an_alias_ending_at_a_purge_or_in_a_loop_names_no_survivor ... FAILED
  left: {"a": {"b"}, "b": {"a"}, "gone": {"to-gone"}}
 right: {}
test every_alias_is_named_under_the_label_its_chain_ends_at ... FAILED
  left: {"l0": {"l1"}, "l1": {"l2"}}
 right: {"l0": {"l1", "l2"}}
```

Core, through `dispatch`, aliases stubbed empty:

```text
test a_merged_label_is_listed_once_naming_the_id_it_merged_away ... FAILED
  left: [("d891…", []), ("8a36…", [])]
 right: [("d891…", []), ("8a36…", ["8c4c…"])]
```

`a_purged_label_s_ids_are_no_label_s_aliases` passes under both
mutations at this level: a purged survivor is no entry, so an alias
grouped under it has nowhere to show. The purge mutation is pinned in
the document crate, above.

Mobile, `_kept` matching `label.id` only (the code before the fix):

```text
a label merged elsewhere keeps its view, under the survivor's name and mark [E]
  Expected: exactly one matching candidate
  Actual: _DescendantWidgetFinder:<Found 0 widgets with text "WORK" …
```

Mobile, the alias match not sent home on a trashed survivor
(`label.trashed && label.id == filter.labelId ? null : …`):

```text
a label merged into one in the label trash sends its view home [E]
  Expected: exactly one matching candidate
  Actual: _DescendantWidgetFinder:<Found 0 widgets with text "Notes" …
```

## Fixture churn

30 `Label(` sites in 10 test files, found by the analyzer, gained
`aliases: []`, or `aliases: label.aliases` where a fake copies a label;
`dart format` rewrapped them and changed nothing else.

## Done gate (a2b91d4)

```text
cd core && cargo fmt --check                              exit 0
cd core && cargo clippy --all-targets -- -D warnings      exit 0
  Finished `dev` profile [unoptimized + debuginfo] target(s) in 13.27s
cd core && cargo test          1050 passed, 0 failed, 39 ignored
flutter_rust_bridge_codegen generate, twice after the last api change:
  the second moved nothing (diff --stat and checksums equal);
  collision line printed nothing
cd mobile && fvm dart format .    Formatted 204 files (0 changed)
cd mobile && fvm flutter analyze  No issues found!
cd mobile && fvm flutter test     02:39 +1354: All tests passed!
cairn arch check   10 notices, all core `may_depend_on ... no import`,
                   the same ones main shows; none new
grep "known limit" mobile/doc/architecture/labels.md   nothing
```
