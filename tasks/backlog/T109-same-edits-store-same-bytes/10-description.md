# Make the same edits store the same bytes

# Abstract

The same edits on the same note export different bytes from one run to
the next, because the value stored with each line is built in a map
whose order is random, and the document library (Loro) writes its
entries in that order. The note reads back the same, so devices still
agree, but no test or tool can compare two exports or stored rows by
their bytes. Nothing on the board needs that today; the task is worth
doing only if byte identity is wanted somewhere.

# Context

Found executing `T072` (its `40-log.md`, and `50-result.md`,
Findings), on 2026-09-27: its equivalence tests first compared
`export_delta` bytes and failed on every case. A probe ran the same
per-line writes twice on one peer from one stored state: equal length
(313 bytes), different bytes, and the decoded operations identical
but for `{"line": .., "value": ..}` against `{"value": .., "line": ..}`.
`T072` compares a spelled, sorted form of the operations instead
(`loro/operations.rs`, `LoroDocument::operations_since`), and its
reviewer decides whether "operation for operation" meets its
criterion's "byte for byte".

```yaml
code, at 44dc3fab:
  core/crates/keepclone-document/src/loro/body.rs:32   use std::collections::HashMap
  core/crates/keepclone-document/src/loro/body.rs:84-100 attribute_value:
    placement: HashMap (90), fields: HashMap (97) -> LoroValue::from
  core/crates/keepclone-document/src/loro/body.rs:161  type Attributes = HashMap
    (a read-side type; not in the encoding path as far as seen)
  core/crates/keepclone-document/Cargo.toml:20          loro = "=1.16.0"
```

What byte identity would buy, none of it asked for yet: a test that
pins an encoding by bytes (as `T072` first tried); a tool that tells
two stored rows or checkpoints apart without decoding them; a
deduplication or cache keyed by content hash.

## Open questions

- Is byte identity wanted anywhere? If not, this is closed as not
  worth it, and `T072`'s spelled comparison stays the way to compare.
- Does a `BTreeMap` (or any fixed insertion order) make Loro's
  encoding fixed, or does Loro re-hash the map value internally? The
  finding assumes the former; a two-run probe answers it.

# Goal

Two runs of the same operations from the same state export the same
delta bytes, and a test holds it.

# Acceptance Criteria

- A test in the ordinary suite applies the same line-mark writes twice
  from one state and asserts equal `export_delta` bytes; seen red on
  today's `HashMap`.
- `attribute_value` builds its map values in a fixed order; nothing
  else in the document's encoding changes, and every existing test
  passes.
- If a fixed order does not make Loro's bytes fixed, the task says so
  and is closed with that finding rather than worked around.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean in `core/`.

# Evidence

- `T072`'s `40-log.md` (the probe and its output) and `50-result.md`,
  Findings, "A delta's bytes vary run to run for the same operations"
- `core/crates/keepclone-document/src/loro/body.rs:32, 84-100`
