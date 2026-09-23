# Plan — B075

## Analysis

```yaml
core path today (2bf9507):
  application.rs:378          Command::PurgeLabel -> Application::purge_label
  application/labels.rs:102   on_label: no_such_label (resolve_label ->
                              None = NoSuchLabel), then account.purge_label
  account/labels.rs:112       Account::purge_label -> Labels::purge, strips
                              carried ids off stored and open notes, one write
  document labels.rs:248      Labels::purge purges whatever resolve answers;
                              trash/restore (:203,:215) match their state
already purged:  resolve (:137) answers None for Purged and for an alias
                 ending in one -> NoSuchLabel today; untested for purge
serial handling: actor.rs:220 one thread, block_on(dispatch) per envelope;
                 dispatch(&mut self); pull only inside SyncPass; purge_label
                 is synchronous -> resolve and write cannot be split
premise is the bug: application_account.rs:401 purges `shopping` untrashed
shell: labels_screen.dart:186 _purge (Deleted labels rows only); :121
  _write re-reads only on success or NoSuchLabel; the test fake (:59,:97)
  purges any id. core_notes.dart:93 is the one sender; wasm unaffected
```

## Implementation Strategy

`Application::purge_label` resolves the id itself: nothing → `NoSuchLabel`
(as `no_such_label`); `LabelEntry::Trashed` → `account.purge_label` as
today; any other resolved entry → `Refused { LabelNotInTrash { label_id } }`
with the id as sent. A read error goes through `refusal()`. `resolve`
never answers `Merged`, so the test is "is it `Trashed`".

Rejected: **the check in `Labels::purge`** — the document layer answers
nothing a shell can read (trash/restore silently no-op), and the reply
must say why; **in `Account::purge_label`** — it is the record API that
`account_sync.rs`, `live_convergence.rs` and `application.rs:394` purge
through directly; **checking the raw entry (`Labels::entry`)** — an alias
reads `Merged` and would refuse the trashed label it names.

Shell: `_sentenceFor` gains `Failure_LabelNotInTrash()` → the sentence;
`_write` treats it as it treats `NoSuchLabel` (close the row, re-read), so
the row moves back among the active labels. The fake refuses a purge of
an untrashed label as the core does.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/:
  messages.rs: the variant after NoSuchLabel, documented; PurgeLabel's doc
  labels.rs:   purge_label and its doc
core/crates/keepclone-core/tests/application_account.rs: the tests
core/doc/architecture/application-api.md: :114, :862, and a paragraph
  beside DeleteForever's (:151)
generated: core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/** — by the generator only
mobile/lib/notes/labels/labels_screen.dart: the mapping, _write's doc
mobile/test/notes/labels/labels_screen_test.dart: the fake; the test
mobile/doc/architecture/labels.md: the refusals table, the purge paragraph
```

## Task Checklist

- [ ] Baseline: the core gate and the mobile gate, before any edit
- [ ] Add the variant; core test: restore a trashed label, purge it —
      refused, name and note's label intact; see it red against today's
      `purge_label`
- [ ] The check in `Application::purge_label`; green
- [ ] Core tests: never-trashed refused; a restore pulled from the other
      device refused (`TwoDevices`, as B068's
      `a_restore_pulled_from_another_device_is_refused_delete_forever`);
      trashed and alias-of-trashed purged; already purged → `NoSuchLabel`;
      the existing test trashes `shopping` first
- [ ] Document the variant on `Failure` and in application-api.md
- [ ] Regenerate the bindings; the second run and the collision check
- [ ] Shell: fake mirrors the core; mapping and re-read; widget test red
      first; labels.md. Then both gates

## Load-bearing tests (the claim; the mechanism is the executor's)

| claim | mutation that must turn it red |
| --- | --- |
| a restored label refuses `PurgeLabel`, keeps its name and its notes | drop the `Trashed` check in `purge_label` |
| a never-trashed label refuses `PurgeLabel` | same |
| a restore pulled from another device is refused (`TwoDevices`) | same |
| a trashed label, and an alias of one, is still purged | invert the check; check `Labels::entry` of the raw id |
| an already-purged id answers `NoSuchLabel` | call `account.purge_label` when resolve answers nothing |
| the refused row says the sentence and shows among the active labels | map `Failure_LabelNotInTrash` to `_`; drop its re-read |

## Boundaries

- No other `Command`, `Reply` or `Failure` change; no field rename (the
  bindings trap: a renamed field is an analyzer error at every site).
- `Labels::purge`, `Account::purge_label` and the document crate do not
  change — the open-note loop at account/labels.rs:130 is B080's.
- `TrashLabel`, `RestoreLabel`, `RenameLabel`, `CreateLabel` and their
  answers do not change.
- Mobile: only the mapping and its re-read; the busy guard, the confirm
  dialogs and `confirm_label_delete.dart` stay; no Empty trash for labels.
- Generated files only by the generator; never commit, never push.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
touch core/crates/keepclone-core/src/application/labels.rs \
      core/crates/keepclone-core/src/application/messages.rs
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  2>&1 | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd mobile/packages/keepclone_core && fvm flutter analyze  # no issues
cd mobile && fvm dart format .                            # 0 changed
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -rn "LabelNotInTrash" mobile/packages/keepclone_core/lib/src/rust \
  | wc -l                                                 # > 0
grep -c "LabelNotInTrash" core/doc/architecture/application-api.md
                                                          # >= 3 (two lines, a paragraph)
```

The generator inherits `CARGO_TARGET_DIR`; the target is shared, so the
sources are touched first (B068's log: a stale artifact answered once).

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | `LabelNotInTrash { label_id }` (id as sent), beside `NoSuchLabel` | `LabelNotTrashed`; carry the resolved id |
| V2 | the check in `Application::purge_label`, no shared transaction | in `Labels::purge` (silent no-op) or `Account::purge_label` |
| V3 | an already-purged id answers `NoSuchLabel` — today's answer, pinned | `Done`, idempotent (a behaviour change) |
| V4 | the shell mapping is in scope, with a widget test | a mobile follow-up (it compiles: `_` arm) |
| V5 | the refused row closes and the list is re-read, as for `NoSuchLabel` | say the sentence only; the row waits for the next read |
| V6 | the sentence is B068's, "Restored on another device — not deleted." | a label-worded one ("brought back") |
| V7 | a restore not yet pulled is ADR-0013 r4's, not B075's | a server-side conditional purge (wire change) |
| V8 | B080 stays its own task, in either order (below) | fold it in |

V8: B080 changes `Account::purge_label`, B075 `Application::purge_label`;
B080 regenerates nothing, so it can land while B075 waits for its slot,
and folding it in would bring its open undo question into this review.

## Risks

- Generator drift: the generated diff is `LabelNotInTrash` and the
  renumbered `Failure` tags after it, nothing else.
- A fake that purges untrashed labels hides a mapping never reached.
