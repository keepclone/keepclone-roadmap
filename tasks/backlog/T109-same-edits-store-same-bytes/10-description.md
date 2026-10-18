# Make the same edits store the same bytes

# Abstract

The same edits on the same note export different bytes from one run to
the next, because the value stored with each line, and with each
picture, is built in a map whose order is random, and the document
library (Loro) writes its entries in that order. The note reads back the
same and the byte count is the same, so no person sees it and no device
stores or sends more; but a developer cannot compare two exports or two
stored rows by their bytes, and every test that asks "did these two
paths write the same thing" has to decode and spell the operations
instead.

# Context

Found executing `T072` (its `40-log.md`, and `50-result.md`,
Findings), on 2026-09-27: its equivalence tests first compared
`export_delta` bytes and failed on every case. A probe ran the same
per-line writes twice on one peer from one stored state: equal length
(313 bytes), different bytes, and the decoded operations identical
but for `{"line": .., "value": ..}` against `{"value": .., "line": ..}`.
`T072` compares a spelled, sorted form of the operations instead
(`loro/operations.rs`, `LoroDocument::operations_since`); `T107` does
the same, "operation for operation, not byte for byte".

```yaml
read at f40e0adc:
  keepclone-document/src/loro/body.rs:
    :84-101 attribute_value: {value, line} and a placement's
            {parent, rank}, each built in a std HashMap (random seed per
            map), then LoroValue::from
    :161    type Attributes = HashMap: read side only, never encoded
  keepclone-document/src/loro/document.rs:
    :402-413 attachment_value: a picture's {mime, width, height}, the
            same std HashMap pattern
  loro-common 1.16.0 value.rs:
    LoroValue::from(HashMap) re-inserts the entries, in the std map's
    order, into an FxHashMap (no seed); on a hash collision the order
    they went in is the order they come out
  loro-internal 1.16.0 encoding/value.rs:1030-1038:
    a map value is written entry by entry, in that FxHashMap's order
  every other value the document writes is a scalar (bool, i64, text):
    title, body text, character marks, registers, labels, the account
    record's map
  rustc-hash 2.1.3: FxHasher works on usize, so the order can differ
    between a 64-bit and a 32-bit (wasm32) build
```

What "the same bytes" means here: the plain, unsealed exports of the
note document — the delta (`export_delta`), the checkpoint
(`export_checkpoint`, `export_checkpoint_at`) and what a device stores
(`export_local`) — for the same writes from the same state, on the same
peer, at the same commit stamps, on one build target. Not the sealed
row: it is sealed under a fresh content key every time
(`core/doc/architecture/sync.md`, "The sealed body"), and must differ. Not across peers: peer ids are part of every change. Not across
build targets (above).

Why it matters, and to whom: to no person. Storage and traffic do not
change, since the lengths are equal. It is for the developer: a test
can compare two paths by their bytes, and a tool can tell two stored
rows apart without decoding them.

Where `T112` begins: `T112` types a note's registers (pin, archive,
colour, place, dates, copy origin). Registers are scalars and are not
affected; `T112`'s plan leaves `loro/body.rs` and its maps to this
task. A register written through the core's API is covered by this
task's test, so `T112` inherits it as a guard.

Decided under the v2.1 lead, without the maintainer, on 2026-10-18;
each is open to veto in `30-plan.md`:

- Decided: byte identity is worth this small change (V1).
- Decided: "the same bytes" is the definition above (V2).
- Decided: a picture's value is fixed in the same pass (V3).
- Decided: a fixed order for Loro's map makes its bytes fixed. Read in
  Loro's source (above), not yet run; the test settles it.

# Goal

Two runs of the same writes from the same state, on the same peer and
build target, export the same delta, checkpoint and stored bytes, and
a test holds it.

# Acceptance Criteria

- The same writes of every kind the note document makes (title, text,
  character marks, each line attribute, registers, labels, a picture),
  from the same state on the same peer at the same stamps, export the
  same delta, checkpoint and stored bytes on one build target; a test
  in the ordinary suite holds it.
- Line attribute and picture values are built in a fixed order; their
  keys, value types and nesting are unchanged, so every note reads as
  before and every existing test passes.
- `core/doc/architecture/document.md`'s trap "Two exports of the same
  writes need not be the same bytes" and the docs of `operations.rs`
  and `operations_since` say what holds after the change.
- If a fixed order does not make one of the three exports fixed, the
  task says which and why, the trap keeps saying so for it, and nothing
  works around it.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean in `core/`.

# Evidence

- `T072`'s `40-log.md` (the probe and its output) and `50-result.md`,
  Findings, "A delta's bytes vary run to run for the same operations"
- `core/crates/keepclone-document/src/loro/body.rs:84-101`,
  `loro/document.rs:402-413` at f40e0adc
- `loro-internal-1.16.0/src/encoding/value.rs:1030-1038`,
  `loro-common-1.16.0/src/value.rs:489-497`
