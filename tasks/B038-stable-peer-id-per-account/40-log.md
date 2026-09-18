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

## Phase 2 — one peer for the account, end to end

**Baseline, before the first edit** (`cd core`): `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, `cargo test` 476 passed
/ 0 failed / 20 ignored. `cairn arch check` 10 findings (unused).

**Done.** `SyncEngine::new` no longer draws: `peer::read_or_mint(&mut
storage, &settings_id)` reads the account's `meta` row or mints one there,
right after `storage.migrate()`. The stored peer is per account per
device, as the plan says; `draw` is private again and has no other caller.

**The row carries the account it was minted for.** Nothing else in the
core ties a database to an account, and the Dart wipe is enrolment-driven
and does not obviously reach `meta`, so a surviving row would have let two
accounts on one device write under one peer — the correlation the task
exists to remove. The account identity is `settings_id(&keyring.id_key)`,
which `SyncEngine::new` already computes two lines above the mint
(ADR-0018: the one id every client can compute). Nothing new had to be
invented and no signature moved. The row reads
`"<settings-id> <decimal peer>"`; a row naming another account, a row that
does not parse, and a row outside the mintable range are all treated the
same way — mint again and overwrite. So the row holds exactly one
account's peer at a time, and an account that lost its row to another
mints a *new* one rather than recovering its old peer. That is the honest
shape of a single row and is asserted as such.

**Phase 3's wording has to say this.** The plan's `doc/security.md`
paragraph and `core/doc/architecture/sync.md` (b) describe the row as a
random `u64` and no more. Both now also owe: the row names the account it
was minted for, and an account that finds another's there mints again —
which is what makes "two accounts on one device are not correlatable by
it" true whatever a wipe clears. The `trap:` in `document.md` should name
`crates/keepclone-sync/src/peer.rs` (the plan already does) and the wrong
"tidy" of dropping the account tag belongs in its list.

**Divergence: `keepclone_document::peers_in_version`.** The version-vector
proofs have to count the peers a stored record names, and they live in
`keepclone-sync`, which must never name the CRDT behind `SyncSurface`
(`Cargo.toml`, and the sync slice's `may_depend_on document` — "Never the
CRDT behind them"). A `loro` dev-dependency there would have broken that,
and the crate has no `#[cfg(test)]` module anywhere to reach `peer.rs`'s
internals from. So the document crate exposes one function,
`peers_in_version(&[u8]) -> Result<Vec<u64>, DocumentError>`, in the new
`src/loro/version.rs` — the only module that names `loro`, which is where
decoding a version belongs. `tests/peer_id_range.rs` now calls it instead
of decoding a second time.

**Divergence: the mask is proven on the read path, not from a draw.** The
plan asked for the all-`0xff` input driven through the pure function.
`masked` was crate-private and the core has no unit-test modules at all,
so the proof would have meant making an internal public. Instead
`a_stored_row_this_build_could_not_have_written_is_minted_again` writes
`u64::MAX` into the `meta` row through `Storage::set` — a real boundary —
and asserts the engine comes up on a peer inside the range anyway.
`keepclone-document/tests/peer_id_range.rs` already pins that Loro refuses
`u64::MAX` and accepts every value up to `u64::MAX >> 1`, so between them
no engine can come up on a peer Loro refuses.

**The proofs, and that they can fail.** `crates/keepclone-sync/tests/peer.rs`,
eleven tests, all through the engine. Both mutations were run against
them:

| mutation | what failed |
| --- | --- |
| `read_or_mint` always mints | the four session-spanning claims — read-back, five sessions for a map record, five for a note, and the cut |
| the stored row's account is ignored | both account-binding claims |

The two-device claims and the compaction claim hold under either, by
design: they are the guards that keep the one-entry claims from being true
for the wrong reason.

**Phase gate, after the change** (`cd core`): `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, `cargo test` 487 passed
/ 0 failed / 20 ignored (476 plus the eleven new). `cairn arch check`
still 10 findings (unused). The Definition of done's greps already read
as it requires: no `fn set_peer`, no `impl Default for MapRecord`,
`read_or_mint` in `peer.rs` plus exactly one call in `engine.rs`, and no
`peer` anywhere in `keepclone-crypto/src/`.

**What phase 3 owes.** Only the documentation: `doc/security.md`,
`core/doc/architecture/document.md` (a)–(e) with the `trap:`,
`core/doc/architecture/sync.md` (a)–(b) — each adjusted for the account
tag above — the `devices_screen.dart` verdict, the whole Definition of
done, and `50-result.md`. No code is left.

## Phase 3 — what the pseudonym reveals

**Baseline, before the first edit** (`cd core`): `cargo fmt --check` clean,
`cargo clippy --all-targets -- -D warnings` clean, `cargo test` 487 passed
/ 0 failed / 20 ignored. `cairn arch check` 10 findings (unused).

**Done.** `doc/security.md` carries the residual, `core/doc/architecture/
document.md` (a)–(e) with the `trap:`, and `core/doc/architecture/sync.md`
(a)–(b). No code changed; the diff is three documentation pages.

**The plan's wording, extended in two places.** Phase 2's stored row and
the maintainer's reading of the limit both post-date the plan:

- *The account tag.* `security.md` and `sync.md` (b) now say the row names
  the account it was minted for and that a row naming another one is
  re-minted rather than adopted — which is what makes "two accounts on one
  device are not correlatable" true whatever a wipe clears. The `trap:`
  grew a fourth wrong "tidy" for the same reason: dropping the tag reads
  like removing a redundant prefix on a device-local value.
- *The limit.* The plan's paragraph named elimination and pattern; the
  wording now says why elimination works (the peer set is readable from the
  data, so a peer no seized device claims belongs to the one left, a wiped
  device most clearly of all), gives pattern three instances, and closes
  them as instances rather than a list, in `security.md`'s own accepted-risk
  voice — the one `encryption.md`'s "What this does not defend against"
  uses: name it, say it is not addressed, say why in a clause.

**Also corrected under (e).** The page still spelled the constructors
without their peer: `LoroDocument::new()` and `LoroDocument::new(at)` are
now `new(peer, at)`, and `LoroDocument::blank()` is `blank(peer)`.

**The `devices_screen.dart` verdict: unchanged, and it should be.** The
removal dialog reads "It stops syncing straight away. Notes already on that
device stay there — removing it here cannot reach it."; the sign-out branch
reads "This device will be signed out. Its notes stay on it until you sign
out from the account screen." Both scope their claim to the device's own
copy. Neither says anything about the account's records, and neither offers
a sync round or a waiting period after which a removed device's traces are
gone — which is the one thing the limit forbids a screen to imply. No copy
change, and no CRDT vocabulary added to a removal dialog.
`git diff --stat frontend` is empty.

**Definition of done, all of it** (`cd core` for the three cargo lines):
`cargo fmt --check` clean; `cargo clippy --all-targets -- -D warnings`
clean; `cargo test` 487 passed / 0 failed / 20 ignored. `grep -rn "fn
set_peer" core/crates/keepclone-document/src/` nothing; `grep -rn "impl
Default for MapRecord" core/crates/` nothing; `grep -rn "read_or_mint"
core/crates/ | grep -v "/tests/"` two lines, `peer.rs:36` and the one call
at `engine.rs:151`; `grep -rni "peer" core/crates/keepclone-crypto/src/`
nothing. `cairn context` on `map_record.rs` lists the trap "A peer id is
minted once per device and never leaves it", and it reaches `peer.rs` and
`engine.rs` too. `cairn arch check` 10 findings (unused), the baseline.
`cairn adr check` and `roady task check` no findings.
