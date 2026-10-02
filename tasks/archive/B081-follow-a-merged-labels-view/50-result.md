# Result — B081

## Commit

```text
fix(labels): follow a merged label's view to its survivor

Labels left merged ids out, so when a pull merged the label on view
into a same-named one the list found its id absent and went home,
reading a merge as a purge, though the core still filled the view
through the alias (ADR-0018: an id always resolves). Each label now
names its aliases, and the list re-opens its view on the survivor,
under the survivor's name, and marks it in the drawer.

Closes B081
```

## Summary

`Label` gains `aliases`: the merged ids whose chain ends at it, sorted,
empty for most. `Labels` answers entries and aliases from one read of
the labels record; the document crate resolves the chains
(`aliases_by_survivor`), so a purged or looping chain is under no
label. The list's `_kept` matches a view's id against a label's own id
or its aliases. An alias match re-opens the view under the survivor's
id, silently, with its title and drawer mark. The core's view is never
left on an alias, which a later rename on the alias could split off
again. A trashed survivor still sends the view home. V1, V2 and V4-V6
are implemented as decided; V3 (keep the open view) was reversed in
review.

## Changes

- `core/crates/keepclone-document/src/account/labels.rs`:
  `Labels::aliases_by_survivor`.
- `core/crates/keepclone-core/src/application/messages.rs`:
  `Label.aliases`, documented.
- `core/crates/keepclone-core/src/application/labels.rs`: `labels()`
  reads `labels_snapshot()`; `listed`/`label` fill `aliases`.
- Bindings regenerated: `core/bindings/flutter/src/frb_generated.rs`,
  `mobile/packages/keepclone_core/lib/src/rust/` (`frb_generated.dart`,
  `third_party/.../messages.dart`). No new type, no stub.
- `mobile/lib/notes/list/notes_list_screen.dart`: `_kept` follows an
  alias; `_readLabels` re-opens a followed view under the survivor.
- Tests: `core/crates/keepclone-document/tests/account_records.rs` (two),
  `core/crates/keepclone-core/tests/application.rs` (two),
  `mobile/test/notes/list/notes_list_screen_test.dart` (the fake's
  `mergeElsewhere`, two widget tests); 30 fixture sites in 10 test
  files gained `aliases`.

## Tests

New, each seen red first (`40-log.md`):

- a merged label is listed once naming the id it merged away (core,
  through `dispatch`); a purged label's ids are no label's aliases
- every alias is named under the label its chain ends at; an alias
  ending at a purge or in a loop names no survivor (document)
- a label merged elsewhere re-opens its view on the survivor, under
  its name and mark (one `OpenView` carrying the survivor's id, no
  snackbar, drawer marks the survivor, not Notes); a label merged into
  one in the label trash sends its view home (widget, driven by
  `LabelsChanged`)

The gate's result lines are in `40-log.md`. No emulator check; walked
on 2026-09-24, see Device check. On a device: two phones signed into
one account, each creating "work" offline, one showing its "work" view;
sync both; the phone whose id lost stays on "work", now under the
survivor's id and name, with the drawer's "work" tile marked and the
list back at its top.

## Documentation

- `core/doc/architecture/application-api.md`: `Labels` names each
  entry's `aliases`; purged and looping chains in none; a shell re-opens
  a view on an alias under its survivor.
- `mobile/doc/architecture/labels.md`: the merge limit is gone; the
  SD's `Label` record is open-ended.
- `mobile/doc/architecture/notes-list.md`: a merged label's view is
  re-opened under its survivor's id, silently, and why.

## Follow-up

None found.

## Device check

```yaml
date:    2026-09-24
by:      the maintainer
build:   a debug build of main at e6a87a6, APK sha256
         1db3685b2b597c9f6f9ea8ba6c74050a45f133bfbd6bae0cb724d5acd3171cc8
devices: the Galaxy S23 with SwiftKey, with emulator-5554 as the second
         device on the same account
frames:  none kept
```

- **Both devices create `work` offline, the phone on its view: PASS.**
  Both devices online and synced: the phone stayed on `work` (now the
  survivor's id) and did not go home, the drawer marked `work`, and
  the list was back at its top.
