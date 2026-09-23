# Plan — B081

## Analysis

- `application/labels.rs:25-40, :137` drops `Merged`/`Purged` from
  `Labels`; `Label` (`messages.rs:1423`) is `{ id, name, trashed }`.
- A merge is only pulled: `keep_labels` runs `collapse_duplicate_names`
  (active, same folded name, lowest id survives). `resolve` (document
  `labels.rs:137`) follows chains; purged or looping is None.
- The view resolves its filter (`resolve_carried`), so the losing id's
  view keeps its cards; a merge moving no card raises no `ViewChanged`.
- `_kept` (`notes_list_screen.dart:180`): absent or trashed -> home.
  Setting `_showing` without `_show` retitles and re-opens nothing.

## Implementation strategy

`Label` gains `aliases: Vec<String>`: every merged id whose chain ends
at this entry, sorted, empty for most. Built from one read of the
labels record per answer, through the document crate's `resolve` —
never `Account::resolve_label` per id (a record read each) and never a
second chain walk in the application. `_kept` matches `label.id ==
labelId || label.aliases.contains(labelId)`; a match returns
`NotesDestination.label(label)`, which carries the survivor's id, so
the drawer marks it and a later re-open (sort, return) opens it; the
open view is left as it is — its cards are the survivor's already.

Rejected:
- B, the view names its resolved label: a merge moving no card fires no
  `ViewChanged`, so B needs a channel per open view, and the title two
  sources (Labels for a rename, the view for a merge) F099 repeats.
- A separate `[{ id, into }]` on `Reply::Labels`: a new type (collision
  check, T064) and a new return type for every `labels()` reader.
- Re-opening on the survivor: a scroll reset for identical cards.

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V1 | shape A, `aliases` field on `Label` | B; a separate alias list |
| V2 | follow silently: retitle, no snackbar (same name up to case; Keep has no merges) | say "Merged into …" |
| V3 | keep the open view; `_showing` takes the survivor's id | re-open on the survivor |
| V4 | an alias of a trashed survivor goes home (B073's rule) | follow into a trashed label |
| V5 | shell half in scope: `_kept` and its tests | core only, shell in a follow-up |
| V6 | v2, after `B087`, runs alone; no depends_on | after `F117` as filed |

## Seam with F142 (ready, lands first)

F142's `LabelsChanged` re-reads `Labels` through `_kept`; B081 changes
only what `_kept` decides, so the event follows a merge with no code
here. The tests drive whichever read exists (the drawer's does).

## Files to modify

- document `account/labels.rs`: aliases by survivor, one view (beside
  `carried_ids`); core `account/labels.rs` exposes it.
- core `application/labels.rs`, `messages.rs`: the field, documented.
- core `tests/application.rs` (beside `a_merged_label`): core tests.
- Bindings and `mobile/packages/keepclone_core/`: regenerated only.
- `mobile/lib/notes/list/notes_list_screen.dart`: `_kept` and its doc.
- `mobile/test/**`: every `Label(` gains `aliases:` (the analyzer names
  each site); the fake in `notes_list_screen_test.dart` learns a merge.
- Docs: `application-api.md` ("Merged and purged ids are in no list",
  the `Labels` row); `mobile/doc/architecture/labels.md:117-124` (the
  limit goes) and `notes-list.md:532-539`.

## Task checklist

- [ ] Baseline: core gate and mobile gate green before the first edit.
- [ ] Core tests written and seen red (see below).
- [ ] Aliases by survivor, one read; `Label.aliases`; core gate green.
- [ ] Regenerate; collision check prints nothing.
- [ ] Mobile: fixtures compile; widget tests written and seen red.
- [ ] `_kept` follows an alias; mobile gate green.
- [ ] Docs above made true; grep for "known limit" and "merged away".

## Load-bearing tests (each red first; the mutation a reviewer repeats)

- After a pulled merge, `Labels` lists the survivor once with the
  losing id in `aliases`. Mutation: fill `aliases` with `vec![]`.
- A purged id is in no `aliases`, and an untouched label has none.
  Mutation: collect every `Merged`/`Purged` id without resolving.
- Widget: the list on the losing label, merge read -> survivor's
  title, drawer marks the survivor, no new `openView`, not `Notes`.
  Mutation: `_kept` matches `label.id` only.
- Widget: an alias whose survivor is trashed goes home. Mutation: drop
  the `label.trashed ? null` branch on the alias match.

## Boundaries

- No change to `resolve`, `collapse_duplicate_names`, `keep_labels` or
  which id survives; no note rewritten (ADR-0018).
- `Labels` stays one entry per active or trashed label; an alias is
  never an entry of its own (a picker must not offer it).
- No new `CoreEvent`, no field on a view reply; `LabelsChanged` is F142.
- Drawer, labels screen, label sheet, editor picker: behaviour unchanged.
- `_kept` compares ids, never names. `frontend/` untouched.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
# then the toolbox's collision line: prints nothing
cd mobile && fvm dart format . && fvm flutter analyze && fvm flutter test
grep -n "known limit" mobile/doc/architecture/labels.md  # nothing
```

Touch sources before each cargo run (shared target); no new type, so
no stub in `core/bindings/flutter/src/third_party/`.

## Risks

- A purged or looping chain listed as an alias: the purge test shows it.
- Fixture churn hiding a change: each edited `Label(` gains
  `aliases: []` and nothing else.
