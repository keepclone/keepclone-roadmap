# Result — B037

## Commit

```text
doc(sync): say how a deleted label's name leaves the account, and prove it

The record's history is cut by the write that removes a name, and the
pages that described an account record as keeping all of it said the
opposite. security.md dropped the residual it listed and names the one
sync round in which a rename written before the purge still puts a name
on the server; history.md, account-records.md, the wire contract, the
backend's api page and the core's sync, document and storage pages carry
the cut, the rebuild, the dropped row, cuts_history and the pragma.
ADR-0040 gains r13 and the retention paragraph, ADR-0018 how its promise
is kept.

A device whose settings pointer was stale could take a record off the
account that the account was about to adopt, and two devices doing it to
each other took every label with them. The merge stays on every device;
the DELETE is the creator's, whose reading of the pointer race is the
only final one.

Closes B037
```

## Summary

Phase E of five: the documentation, the two decision records, the live
proof, and one bug found on the way.

**The docs.** Every page that described an account record as carrying its
whole history now says it carries it back to the last cut, and the pages
that own the parts describe them: what the server keeps for a push marked
`cuts_history`, how a device rebuilds on a cut and what the rebuild keeps,
why a row written before a cut is let go rather than quarantined, and what
that costs. `doc/security.md` no longer lists the residual this task
existed to remove, and says in the same paragraph that removal takes one
sync round when a rename raced the purge.

**The residual Phase D raised is fixed, not accepted.** A device whose
settings pointer was stale could delete a record off the account; two
devices with opposite views of an undecided pointer race each deleted the
record the other had adopted, and every label went with them. Every device
still merges a record the settings do not point at — no entry is lost —
but the DELETE is now its creator's alone. The creator is the only device
that holds every write that could name its own record, so its reading of
the race is final, and a deletion is not. The reasoning is in
`doc/architecture/account-records.md` as a trap and in the module doc
beside the code; the residual left over is named there too — a record
whose creator never syncs again keeps its rows, which is the case of a
device that is gone.

**The live proof** runs against a stack of this branch: a label deleted
for good leaves no copy of its name in any row the server holds nor in the
other device's database file, and the rename that device wrote offline,
against the history the cut drops, survives its rebuild. Both searches
carry a control name the account still has, so neither can pass because
the byte search never worked.

## Changes

```yaml
doc/security.md:
  the residual "A deleted label leaves a marker, and its name stays in
  the record's history" replaced by what happens instead, plus the window
  a rename racing a purge opens and that it closes in one sync round
doc/architecture/history.md:
  an account record's checkpoint reaches back to the last cut; a new
  section, "A removed name leaves the account" — the push, what the
  server then keeps, the rebuild, the dropped row and its replay, and the
  price
doc/architecture/account-records.md:
  a record the settings do not point at is merged and deleted rather than
  left unread; the merge replays entries, not changes; "A purge is
  final"; and the trap "Only the record's creator takes it off the
  account"
doc/architecture/wire-contract.md:
  cuts_history beside kind and pulled_through_seq — stored nowhere,
  refused cuts_history_unexpected on a delta, and what the push then
  keeps
backend/doc/architecture/api.md:
  the same, from the server's side: the field, the refusal, the depth of
  one, and that a cutting checkpoint is still a way out of a full account
core/doc/architecture/sync.md:
  the cut in "What is built" and in the pass; cut_due and cuts_history in
  the tables; a section with the SD for the cut and the rebuild; the trap
  that an account record lets go of any row it cannot reach back to,
  whatever its kind; adopt-and-republish rewritten
core/doc/architecture/document.md:
  MapRecord's cut and rebuild on the sync surface, BehindCut on import,
  and five traps — the crate's own cut check, a shallow document's full
  snapshot, a cut keeping each peer's frontier change, a rebuild driven
  by values undoing another device's write, and names being in a
  checkpoint's bytes in the clear
core/doc/architecture/storage.md:
  secure_delete, and that it is the connection's property so every open
  sets it; migrations 0003 and 0004 named
doc/adr/0040-…md:
  the account-record sentence, the retention paragraph, rationale r13,
  the Relations sentence carrying the change to ADR-0024, built_note, a
  Revisions entry
doc/adr/0018-records-on-the-wire.md:
  how tier 2's promise is kept — the cut, and the marker that makes the
  purge final — and a Revisions entry
core/crates/keepclone-sync/src/account_records.rs:
  republish deletes only a record this device created; the module doc
  carries why
core/crates/keepclone-sync/tests/account_records.rs:
  a pointer race that really reaches the server replaces the injected
  record; a new test that a non-creator leaves the record standing and
  the creator takes it off
core/crates/keepclone-core/tests/live_convergence.rs, live_support/mod.rs:
  the live proof, and the two readers it needs — every row the server
  holds opened with the account's keys, and a device's database file
```

## Tests

```yaml
cd core && cargo fmt --check:                clean
cd core && cargo clippy --all-targets -D:    clean
cd core && cargo test:                       465 passed, 0 failed, 20
                                             ignored (464/19 at baseline)
cd backend && ./gradlew test:                BUILD SUCCESSFUL; every task
                                             up to date, no backend source
                                             changed in this phase
cd core && wasm-pack build bindings/wasm:    builds
live_sync + live_convergence --ignored:      20 passed, 0 failed, against
                                             a stack of this branch
cairn adr check:                             no findings
cairn arch check:                            10 "unused" notices, the
                                             branch's baseline, unchanged
roady task check:                            no findings
the narrow grep lines:                       each as the gate asks
by hand, not in any gate:                    backend/tool/smoke_test.py,
                                             116/119 — the three CORS
                                             preflight checks assume the
                                             default web port
```

The guard on the delete is load-bearing: neutered, two tests fail.

## Documentation

Everything above under *Changes* except the two test files and
`account_records.rs`. Deliberately left alone: `doc/prototype.md` and
`doc/recovery.md` (nothing they describe moved), `doc/architecture.md` and
the component indexes (no page was added or renamed), `frontend/` in its
entirety, and ADR-0024, which ADR-0040 refines in prose rather than being
edited — the reverse edge is never written.

## Follow-up

- **A record whose creator never syncs again keeps its rows on the
  server.** Its names are in the adopted record too, so nothing is hidden
  from the user, and nothing reads it; but the account carries it until
  the account is deleted. Taking it off needs something the client cannot
  know today — that no pointer write can still name it — which is a field
  in the settings record rather than a rule.
- **One branch of Phase C is still unpinned**: `record.cut_due |=
  row.cuts_history` in `reseal_after_pull` and
  `fold_queued_into_checkpoints`, which no test could be made to reach
  (Phase C's log says why).
- `built` stays `partial` on ADR-0040 and ADR-0018: no shell syncs
  through the core (F099, F100).
