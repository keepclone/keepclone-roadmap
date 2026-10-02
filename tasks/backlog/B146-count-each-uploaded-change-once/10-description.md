# Count each uploaded change once, so a note's full copy is not sent early

# Abstract

When the server confirms an upload, the device marks every change it
sent as delivered, even one it already marked when that change came back
in a download. Such a change's size then counts twice toward the point
where the app replaces a note's run of small changes with one full copy,
so that full copy is uploaded early: more bytes sent, nothing lost. It
cannot happen today only because the app never runs two syncs at once
(a second request joins the one running); this task removes the double
count itself, so that rule is not the only protection.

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
