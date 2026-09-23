# F142 plan: `CoreEvent::LabelsChanged`

## Analysis (at `5b6e62a`)

- `write_and_follow` (`application.rs:203`): `reproject`, a
  `NoteChanged { Local }` for a held-open note, `restate()`; a refusal
  raises nothing. A local `ViewChanged` reaches every listener.
- `pass` (`:234`): views, `changed_notes`, `raise_notices`, `restate`;
  a failed pass raises nothing. `transferred` (`sync.rs:273`) puts
  `AttachmentsArrived` after the notes, before the status. `restate`
  raises only when its answer differs from `SyncState::stated`.
- Labels move through five commands (`application/labels.rs`), and on a
  pass through the pull and `keep_labels`' repair and collapse
  (`keepclone-sync/src/account_records.rs:235`); a lifecycle flush
  (`sync.rs:190`) can pull too. `Account::labels()` answers the entries
  (`LabelEntry: PartialEq`).
- Mobile: `_readLabels` (`notes_list_screen.dart:156`) is the go-home,
  read at start, drawer open, return from labels. `OpenNotesView` is
  paused under a route (`isPaused`). `labels.md:115-123`: a label
  trashed and restored on the labels screen keeps its view.

## Implementation strategy

Core, restate's shape: the application keeps the label entries last
announced, seeded in `Application::new`. At a compare point it reads
`Account::labels()`, raises one payload-free `LabelsChanged` when they
differ (or none is held), and keeps them; a failed read raises nothing
and keeps the old. Compare points:
- a finished pass: after `changed_notes`, before `raise_notices`;
- a label command not refused, in `write_and_follow`: after the views,
  before `restate`. Only the five pay the read, never a keystroke.
A flush or failed pass that moved labels is announced by the next
finished pass, since the snapshot still differs. Pass order: views,
notes, labels, notices, status.

Rejected: per write (a no-op trash raises; a pull has no write to
hook); ids as payload (readers re-read anyway); before/after in
`Account::sync_pass` (loses a failed pass's or a flush's pull).

Shell: the list listens for `CoreEvent_LabelsChanged` and runs
`_readLabels`, which already goes home. While a route covers it (view
paused) it notes one is owed and reads when back.

## Files to modify

- `core/crates/keepclone-core/src/application/messages.rs`: the variant
  and its doc (when, once, order, why no payload).
- `…/application.rs`: snapshot field, seed, the two compare points;
  `…/application/labels.rs`: the compare.
- `core/crates/keepclone-core/tests/application_account.rs` (commands),
  `tests/application_sync.rs` or the two-device harness (passes).
- `core/doc/architecture/application-api.md` "The events": the yaml
  entry and the "order is fixed" paragraph.
- regenerated: `frb_generated.rs`, `keepclone_core/lib/src/rust/**`.
- `mobile/lib/notes/list/notes_list_screen.dart` (subscription, cancel,
  owed read, `_readLabels`' doc), its test; `mobile/doc/architecture/`
  `notes-list.md:532-540` and `labels.md:115-123`.

## Checklist

- [ ] Baseline: the done gate green before the first edit.
- [ ] Core tests below, each seen red first.
- [ ] Variant, snapshot, compare points; core gate green.
- [ ] `application-api.md` and the variant's doc comment.
- [ ] Regenerate; collision check. No stub: a variant, not an enum, so
      `tests/vocabulary_stubs.rs` stays exact.
- [ ] Widget tests below, red first; the subscription; the two docs.
- [ ] Mobile gate green; `50-result.md` names the follow-up.

## Load-bearing tests (claim | mutation that must turn it red)

- A pass pulling a label trash and an edit to a note open here raises
  one `LabelsChanged`, after that `NoteChanged`, before `StatusChanged`
  | remove the pass's compare; move it after `restate`.
- A pass pulling two label changes raises one | raise per entry.
- A pass pulling only a note edit raises none | raise unconditionally.
- A pulled merge (both devices made one name) raises it where it was
  collapsed, the listed names unchanged | compare names, not ids.
- Each of the five commands raises exactly one, before `StatusChanged`;
  a refused one, `AddLabel` and `SetPinned` raise none | drop the
  label-command guard; compare after a refusal.
- A flush that pulled a label trash is announced by the next pass |
  re-seed silently on a flush.
- Widget: a label trashed elsewhere sends its view home on the event,
  the drawer never opened | remove the subscription.
- Widget: trashed then restored on the labels screen, both events
  raised, the view is kept on return | act on the event while covered.

## Boundaries

- `restate`, `StatusChanged`, `SyncState` unchanged; no labels read on
  a note command (`T040` measures each writing command's cost).
- `Labels`' answer, `_kept`'s rule (a merge goes home: `B081`), and the
  start, drawer-open and return reads stay.
- The labels screen, `LabelSheet`, the editor's `#` picker untouched
  (the follow-up); `frontend/` never. No payload, no `Origin`.

## Definition of done

```sh
touch <each core source edited>   # the shared target dir sees the edit
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
# then doc/toolbox.md's collision line ("randomly pick one" | perl):
#   prints nothing
grep -rl labelsChanged mobile/packages/keepclone_core/lib  # lists
grep -rn "no event for labels" mobile core/doc        # nothing
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze                      # no issues
cd mobile && fvm flutter test                         # all green
```

## Risks

- Tests pinning exact event vectors change: each only by this event.
- Going home mid-`showAnother` (`B073`'s risk): the last asked wins.

## Open to veto

| # | Default | Alternative |
|---|---|---|
| V1 | payload-free, no `Origin` | changed ids; or `Origin` |
| V2 | raised when entries differ from last announced | per label write |
| V3 | pass: views, notes, labels, notices, status | after the notices |
| V4 | a local command raises it too, for every listener | pulls only |
| V5 | list only; an event under a route waits for return | home at once |
| V6 | runs alone after `B076` in v2 | after `B075`, as filed |
