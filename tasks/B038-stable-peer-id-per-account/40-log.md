# Log

## Phase 1 — a peer id, and no document without one

**Baseline, before the first edit** (`cd core`): `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, `cargo test` 464 passed
/ 0 failed / 20 ignored. `cairn arch check` 10 findings (unused) — the
number the plan names.

**Done.** The peer id is a required constructor parameter on `MapRecord`
and `LoroDocument` and the first parameter of `from_checkpoint` and
`from_local` on `Document`, `SyncSurface` and the blanket impl. Both
`set_peer`s and `impl Default for MapRecord` are gone; `cut`, `rebuild`
and `reopened_as_self` construct on `self.doc.peer_id()`.
`crates/keepclone-document/tests/peer_id_range.rs` pins loro 1.16.0's
accepted range (it refuses `u64::MAX` and accepts `0`, `1`, `42`,
`1 << 32`, `u64::MAX >> 2`, `u64::MAX >> 1`, `(u64::MAX >> 1) + 1` and
`u64::MAX - 1`) and proves both document types write under the peer they
were built with, across a cut and across a horizon compaction.

**Divergence: the threading came with phase 1, not phase 2.** The phase
gate this session was given was the full `cd core` gate, green — not the
narrowed form the plan's phase 1 carries — and no constructor takes zero
peers any more, so the workspace does not compile until every caller has
one. So `SyncEngine` already carries `peer: u64` with `pub fn peer()`,
`RecordDocument::blank`/`from_local`/`empty_version` take it, and it is
threaded through `apply` (on `Reader`), `seal` (on `Sealer`), `compact`,
`fetch`, `fork`, `rebuild`, `account_records`, `merge_edit` and
`cadence_millis`; `keepclone-core` reads `self.engine.peer()` at the three
`unwrap_or_default()` sites, `notes.rs` and `labels.rs`; the playground
seeds on an explicit peer and `Pane::new` passes its own.

**What phase 2 still owes, and the one line to replace.**
`crates/keepclone-sync/src/peer.rs` holds `draw()` (a random `u64`
masked with `u64::MAX >> 1`) and `masked()`; `SyncEngine::new` calls
`peer::draw()?` right after `storage.migrate()`. That is a peer **per
engine**, not per account: phase 2 replaces that one call with
`read_or_mint(&mut storage)` over the `meta` row and keeps the masking,
and writes every proof the strategy names — none of the version-vector
claims is tested yet. Until then a second engine over the same database
is a second peer, and the growth the task removes is bounded to one entry
per *engine*, not one per device.

**A device must never hold two documents on one peer.** Several tests
wrote a second document beside the device's own and relied on Loro drawing
a different random peer for it; with the engine's peer they collided —
`keepclone-document`'s `arrives()` (two records exchanging rows), and in
`keepclone-sync` three notes tests whose "straggler" copy is another
device. The harness now says so: `Device::stored_note_as(peer, id)`,
`Device::record_or_empty`, `Device::peer()`, and `ANOTHER_DEVICE` /
`A_THIRD_DEVICE` in `tests/support/mod.rs`.

**Finding: loro 1.16.0 panics when a document reopened on its own peer
undoes.** `split_span_based_on_deps` unwraps a dag node the shallow
snapshot dropped (`oplog.rs:806`), and the process aborts. It predates
this task — `reopened_as_self` (a note's horizon compaction) has always
kept the peer — and no test reached it because every reopen used to land
on a fresh random peer. Repro, both of which abort:

```rust
// (a) compaction, the path that exists today
let mut note = LoroDocument::new(1, AT);
note.insert_text(0, "food\nbread\nmap\npins")?; note.commit();
editor::show_checkboxes(&mut note)?; note.commit();
note.stamp_commits_at(AT + 10);
Document::compact_to(&mut note, AT + 5)?;
note.delete_text(2..9)?; note.commit();
note.undo()?;                      // panics

// (b) a checkpoint reopened on its own peer
let checkpoint = Document::export_checkpoint(&note)?;
let mut reopened = <LoroDocument as Document>::from_checkpoint(1, &checkpoint)?;
reopened.delete_text(2..9)?; reopened.commit();
reopened.undo()?;                  // panics
```

Without the checkbox marks neither panics. `tests/support/mod.rs`'s
`reopened()` therefore keeps opening the fixture on a peer of its own
(`OBSERVER`), which is what it did before this change; making it the
author's peer aborts four checklist tests. This is a hazard the stable
peer makes reachable in production — a device opens a record from a
checkpoint on its own peer, edits and undoes — and it is not phase 1's to
fix. It needs the maintainer's call: a task against loro's undo on a
shallow document, or a rule that an undo stack is dropped when a document
is reopened on its own peer.

**Phase gate, after the change** (`cd core`): `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, `cargo test` 474 passed
/ 0 failed / 20 ignored. `cairn arch check` still 10 findings (unused).
Not run, and not owed by this phase: the doc checks and the
`devices_screen.dart` verdict (phase 3), and everything outside `core`.

**The loro undo finding is fixed, outside this task.** keepclone
`bca654b` on `agent2`, a standalone commit with no task footer. The
cause is not loro's undo on a shallow document as such: `UndoManager`
was built over the blank document before the checkpoint was imported, so
its mark stood at counter 0 and the first edit after the import was
recorded as a step reaching back over the whole checkpoint. The stack is
now installed after the import (`opened_over` in `loro/document.rs`), on
every path that truncates history — `from_checkpoint`, `from_local` and
the reopen `compact_to` does. Both reproductions above are tests in
`crates/keepclone-document/tests/undo.rs`, and both abort at
`oplog.rs:806` with the fix taken out.

`tests/support/mod.rs`'s `reopened()` **was reverted to `AUTHOR`**: the
fixture opens on the author's peer again, and the four checklist tests
pass. Phase 2 needs nothing here. Gate after it: `cargo fmt --check`
clean, clippy clean, `cargo test` 476 passed / 0 failed / 20 ignored
(474 plus the two new), `cairn arch check` still 10 findings (unused).
