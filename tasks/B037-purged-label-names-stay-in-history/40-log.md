# Log — B037

## Phase A — the cut in the document

Baseline before the first edit, on the branch's tip: `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test`
green (433 passed, 0 failed, 19 ignored — the live tests).

### What Loro actually does, measured before the code was written

Three facts were probed against loro 1.16 rather than assumed. They
decide the shape of the cut check and belong in `document.md` in Phase E:

- **A device holding the pre-cut history merges a cut checkpoint
  cleanly** — no error, nothing pending, and the merge leaves that device
  still holding the changes the cut exists to drop. So the refusal has to
  be the crate's own: `MapRecord::import` compares the blob's
  `start_frontiers` with `shallow_since_frontiers()` and refuses anything
  else with `BehindCut`. Reachability, which a note's `horizon::reaches_cut`
  checks, is the wrong question here — a reachable cut is exactly the
  dangerous case.
- **`ExportMode::Snapshot` on an already shallow document exports a
  ShallowSnapshot at the same root.** A record that has cut therefore
  keeps its root through `export_local` → storage → `from_local`, and its
  own cut echoed back from the server compares equal and imports as a
  no-op. Without that, every pass would rebuild (the plan's "cut chases
  its own tail" risk).
- **A full-history checkpoint carries the label name in the clear in its
  raw bytes** (Loro does not compress it away at these sizes), so the
  byte-search proof does not pass vacuously: the same `holds(bytes, name)`
  helper finds the name in the uncut checkpoint and not in the cut one.

### Where the plan was adapted

- **A purged id accepts the `purged` entry, not "no write at all".** The
  plan says every write path refuses a purged id. Taken literally that
  breaks the rebuild: a device that purged beyond the cut replays both
  the marker and the bare entry, and with the marker written first the
  entry write was skipped, leaving the *cut's* `active:<name>` in the
  record's state. Caught by
  `a_purge_made_before_the_cut_survives_the_rebuild`. The rule
  implemented is "a purged id takes nothing but the purge", which also
  lets the purge itself and the repair go through the one `write`
  choke point instead of a second bypassing one.
- **`Labels::rename` answers `false` for a purged id** rather than
  answering `true` while the guard silently drops the write.
- **One `MapRecord::cut()`** does the export and replaces the record by
  the bytes it answers, instead of a separate `export_cut` plus a
  compaction step: the seal needs the pushed row and the stored document
  to be the same cut, and two calls would only re-derive it.
- `tests/sync_surface.rs` was left alone: it drives a note through
  `Session`, and the map record's surface is covered in
  `tests/map_record.rs`. No other file in *Files to Modify* for this
  phase went untouched.

### What Phase B needs to know

Nothing from this phase: no backend file was touched, and `cuts_history`
on the wire is Phase B's to add. The one thing worth carrying over is the
Phase C consequence below — the server keeping a cutting record's single
checkpoint is what makes the older, name-carrying checkpoints go away,
and the client side of it is now in place.

### What Phase C picks up

The document crate's surface, all of it new and unused so far:

```yaml
MapRecord::cut() -> Vec<u8>:
  the bytes for the outbox row, and the record replaced by them. Store
  `to_local()` after it in the same transaction.
MapRecord::rebuild(&cut) -> Rebuild { record, replayed }:
  blank ⊕ cut on this device's peer, plus `ReplayedEntries`
  (key -> this device's value) for the keys whose changes the cut does
  not hold. The keys come from the changes, never from comparing states.
Labels::replay / Devices::replay / Settings::replay(&replayed, at):
  write the replay back through each view's own rules.
Labels::repair_purged(at) -> bool:
  writes `purged` back over a name left under a marked id; run it where
  `collapse_duplicate_names` runs. It removes a name, so the record is
  `cut_due` when it answers true.
MapRecord::import:
  now `Err(BehindCut)` for a checkpoint cut anywhere but this record's
  own root — that is the signal to rebuild. Reaches the engine through
  `RecordDocument::import` unchanged.
```

Two consequences for the engine:

- `Labels::purge` now writes **two** keys (the marker and the entry), so
  a purge is two changes, and a record's entry set no longer equals its
  key set. Anything counting keys has to skip `purged/…`.
- A record that has cut exports **every** later checkpoint at that cut's
  root. A device that has not yet rebuilt refuses such an ordinary
  checkpoint with `BehindCut` too, and has to rebuild on it. The rebuild
  path is therefore not reached only by a row marked `cuts_history`.

### Gate

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  clean
cd core && cargo test                                 448 passed, 0 failed,
                                                      19 ignored
```

Not run, and why: `./gradlew test` (no backend code in this phase),
`wasm-pack build` (the storage pragma is Phase D), the live sync and
convergence tests (Phase E, and they need a stack), `cairn adr check`
(Phase E's decision pass).

`cairn arch check` ran in the commit hook: **10 findings, all of the
"unused" kind** — `may_depend_on` edges in the core's slice registries
with no import going through their `via`. That is the branch's baseline
this phase inherited, unchanged by it, and it is what the *Definition of
done* means by "nothing beyond the unused notices already there".
