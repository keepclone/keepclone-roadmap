# Retire an acked row from what the outbox still holds, not from the batch sent

# Abstract

`record_ack` retires every row of the batch it sent that the ack names,
whether or not the row is still in the outbox. A row a pull already
retired (its own echo, pulled back) is retired a second time, and a
delta's size is added to `deltas_bytes` twice, so the checkpoint rule
fires early. Harmless while one record pass is in flight; one guard
away from happening once the pass is parked (F151).

# Context

```yaml
push.rs:172-176 record_ack:
  for row in queued: if the ack names it -> retire(db, row)
  queued is the batch the push sent, read before the network wait
apply.rs:99-104 a pulled row of this device's own:
  own_sequences.remove(seq) -> nothing; else outbox_row(id) -> retire
apply.rs:375-391 retire:
  delete_outbox_row, then delivered_version = row.exported_version and,
  for a delta, deltas_bytes += envelope size
store.rs:391-399 delete_outbox_row:
  DELETE ... WHERE client_change_id = ?1; a missing row is a silent
  no-op, so retire cannot tell it is the second one
engine.rs:97-101 TailAsLargeAsCheckpoint:
  checkpoint when deltas_bytes >= checkpoint_bytes
seal.rs:377 feeds record.deltas_bytes to that question
```

Today the pass is the only thing moving the cursor and the outbox, so
no pull can retire a row between the push's send and its ack. D022's
trap in `core/doc/architecture/sync.md` ("One record pass is in flight
per device, and the engine does not refuse a second") names this among
what rests on one pass; F151 carries the guard. This task removes the
dependence at the source, so the guard is not the only thing standing
between a parked pass and a doubled count.

What a double count costs: a checkpoint sealed before the tail weighs
as much as the last one. More bytes uploaded and a record rewritten
early; nothing lost, because a checkpoint holds the whole document.

## Open questions

- Retire from the outbox (re-read each acked row in the ack's
  transaction and skip what is gone), or make `retire` itself report
  whether it deleted anything and skip the record update when it did
  not. The second also covers the pull's path.
- Whether the second retire's `delivered_version` write can move the
  record's delivered version backwards when a newer row was sent in
  between; check while fixing.

# Goal

A row the server stored counts toward its record's checkpoint rule
exactly once, whichever of the ack or a pull retires it first.

# Acceptance Criteria

- A test retires a delta through the pull's path, then feeds
  `record_ack` the batch that contained it: `deltas_bytes` grows by
  the delta's size once. Red at the base.
- The same the other way round (ack first, then the pull's echo) is
  covered or shown to be already safe.
- `retire` or its caller no longer treats a missing outbox row as
  retired again; the doc comment on `retire` says so.
- `cd core && cargo test` and `cargo clippy --all-targets -- -D
  warnings` are clean.

# Evidence

- D022's `50-result.md`, Deviations and Follow-up ("record_ack retires
  rows from the batch it sent, not from what is still in the outbox")
- `core/crates/keepclone-sync/src/push.rs:172-176`,
  `apply.rs:99-104`, `apply.rs:375-391`, `store.rs:391-399`,
  `engine.rs:97-101`, `seal.rs:377` (at 63f37ef)
- `core/doc/architecture/sync.md`, the trap D022 landed
- F151 (the one-pass guard that keeps it harmless meanwhile)
