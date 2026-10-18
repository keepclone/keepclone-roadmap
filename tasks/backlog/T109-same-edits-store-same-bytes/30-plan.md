# T109 plan: make the same edits store the same bytes

Prepared under the v2.1 lead on 2026-10-18, at main `f40e0adc`. One
crate (`keepclone-document`), two value builders, one test, three doc
passages. Nothing a person sees changes; nothing stored changes in
keys, types or size.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| V1 | Do the task | Two small builders; it makes a trap false and lets a test compare two paths by bytes; v2.1 asks for "tests that say what the code does" | Cancel it; `operations_since` stays the only way to compare, and the trap stays true |
| V2 | "The same bytes" = the plain, unsealed delta, checkpoint and stored export, for the same writes from the same state, on the same peer, at the same stamps, on one build target | The sealed row uses a fresh key by design; peer ids are in every change; Loro's map hasher is word-sized, so 32-bit and 64-bit builds may order a map differently | Also the same across build targets: needs a line value that is not a map, which changes what is stored (ADR-0039) — a decision for the maintainer, not this task |
| V3 | A picture's value (`attachment_value`, `loro/document.rs`) is fixed in the same pass | Same defect, same fix, four lines; adding a picture is an edit the title promises | `loro/body.rs` only; file the picture separately |
| V4 | Build each map value from a fixed sequence of entries collected into Loro's own map value (`loro::LoroMapValue` is `FromIterator`); no new dependency | Fixed insertion order into an unseeded hash map gives a fixed order out | A `BTreeMap` converted the same way: same effect, one more step |
| V5 | `operations_since` and `operations.rs` stay; only their docs change, to the reason that still holds (a failing comparison names the operation that differs; bytes still differ across peers and targets). Existing tests that compare spelled operations are not switched to bytes | `T107` (in progress) uses them; a spelled diff reads better than a byte offset | Switch `T072`'s tests to bytes and remove `operations.rs` |
| V6 | The trap in `core/doc/architecture/document.md` is rewritten, not removed: it states that the same writes give the same bytes only because every map value is built in a fixed order, and where that stops (V2) | A std `HashMap` put back into a builder would undo the task without failing to compile | Remove the trap and rely on the test |
| V7 | ADR-0039's `state-size.md` ("a wasm build writes the same bytes") is not edited; the result names it under Noticed | A page in the decision directory changes on the maintainer's word; its sizes stay true | Correct the sentence in this task |
| V8 | The `state_size` measurement is not re-run | The entries and their sizes do not change, only their order | Re-run it and write the table again |

## Analysis

Read at `f40e0adc`.

```yaml
the source of the variance:
  keepclone-document/src/loro/body.rs:84-101 attribute_value
    fields:    HashMap {value, line}            -> LoroValue::from
    placement: HashMap {parent, rank} (nested)  -> LoroValue::from
  keepclone-document/src/loro/document.rs:402-413 attachment_value
    fields:    HashMap {mime, width?, height?}  -> LoroValue::from
how it reaches the bytes:
  loro-common 1.16.0 value.rs:489-497  From<HashMap> walks the std
    map (random seed per map) and inserts into an FxHashMap (no seed)
  loro-internal 1.16.0 encoding/value.rs:1030-1038  a map value is
    encoded entry by entry in the FxHashMap's iteration order; on a
    collision that order follows insertion order
  rustc-hash 2.1.3 lib.rs:65  FxHasher { hash: usize }
which writes carry a map value:
  a heading, a tick, a key, a placement (every line attribute write:
    return, show/hide checkboxes, drag, indent, tick, paste of lines)
  adding a picture
which do not (scalars only):
  title, body text, character marks (bool), registers (meta, scalar),
  labels (sets.rs: scalar), the account record (map_record.rs:330-336)
read side, not encoded:
  body.rs:161 type Attributes = HashMap; read_lines, unpack, apply
commit stamps:
  LoroDocument stamps its commits with the stamp it holds
  (loro/document.rs:97-117, commit_stamped, carry_stamp); a document
  with no stamp (`blank`) leaves it to Loro. Sessions in tests run on
  a ManualClock (tests/support)
what compares bytes in production: nothing re-exports and compares.
  sync.md "The copy is keyed by the row it was decoded from" compares a
  row to the row it was decoded from, not to a new export
neighbours:
  T072 (done): built operations.rs and operations_since because bytes
    varied
  T107 (in progress): compares "operation for operation"; edits
    loro/document.rs and document.md, not body.rs
  T112 (backlog, blocked by RFC025): registers only; its boundary
    names "T109's: loro/body.rs and its HashMaps"
  B136 (done): keeps the in-memory copy on a write that changes
    nothing; keyed by row bytes, unaffected
  T053 (done): byte counts; lengths do not change
```

## Implementation Strategy

1. **Measure first, on the unchanged tree.** Write the test (below)
   and run it on today's code. It must fail on every run, not only
   sometimes: two random orders can agree by chance, so the test needs
   enough map values that a pass on today's tree is not credible. Log
   which of the three exports failed and how often over repeated runs.
2. **Fix the builders.** `attribute_value` and `attachment_value`
   build each map from a fixed sequence of entries (V4). Same keys,
   same values, same nesting, the picture's absent `width` and `height`
   still absent.
3. **Run the test again.** If one export still differs, find which
   and why (Loro's own state, a stamp, the peer), and stop there for
   that export: say so in the result and the trap (AC 4). No sorting of
   bytes, no re-encoding, no post-processing of an export.
4. **Docs.** The trap (V6), the module doc of `operations.rs` and the
   doc comment of `operations_since` (V5), and a one-line comment on
   each builder saying why the order is fixed.

Rejected on the way:

- A line value that is not a map (a list, two marks): changes what is
  stored and ADR-0039's body shape. Out of scope (V2).
- Sorting or re-encoding an export after the fact: works around Loro
  instead of feeding it a fixed order.
- A crate-wide ban on `HashMap`: the read side and `model.rs` use hash
  maps for lookups that never reach the encoding.

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/body.rs:
  attribute_value and its nested placement: fixed entry order; the
  `use std::collections::HashMap` stays only if the read side's
  `Attributes` still needs it
core/crates/keepclone-document/src/loro/document.rs:
  attachment_value: fixed entry order (V3)
core/crates/keepclone-document/src/loro/operations.rs:
  module doc: the reason the spelled form exists, as it holds after (V5)
core/crates/keepclone-document/tests/<the executor's file>:
  the byte test; a new file or beside the export tests, executor's pick
core/doc/architecture/document.md:
  the trap "Two exports of the same writes need not be the same bytes":
  heading, binds and prose to the claim that holds after (V6); its
  binds gain loro/document.rs
```

`operations_since`'s doc comment is in `loro/document.rs` too.

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the test. Claims it must prove:
   - the same writes of every kind the note document makes (title,
     text, a character mark, each of the four line attributes with a
     placement that has a parent and a rank, a register, a label, a
     picture with and without dimensions), from one stored state, on
     one peer, at fixed stamps, export equal `export_delta` bytes;
   - the same holds for `export_checkpoint` (or `export_checkpoint_at`)
     and `export_local` after those writes;
   - on today's tree the test fails on every run (log the repeat count
     and the result).
3. Fix `attribute_value` and `attachment_value` (V3, V4).
4. The test passes; every existing test passes unchanged.
5. Docs: the trap, `operations.rs`, `operations_since`.
6. The gates in Definition of done.
7. Result: under Noticed, `state-size.md`'s wasm sentence (V7).

## Boundaries

- **What is stored does not change.** The keys (`value`, `line`,
  `parent`, `rank`, `mime`, `width`, `height`), their value types, the
  nesting, and an absent dimension staying absent. ADR-0039's body
  shape holds.
- **The read side of `body.rs` is not touched**: `type Attributes`,
  `read_lines`, `Reader`, `unpack`, `apply`, `marks_of`. The read rule
  is B237's.
- **Registers are T112's**: `meta_value`, `MetaKey`, `MetaValue`,
  `NoteWrite::Meta`, the stored register names and the order of writes
  in `create_note` and the copy. Untouched.
- **No workaround**: no sorting, re-encoding or rewriting of exported
  bytes; no change to Loro's pin (`keepclone-document/Cargo.toml`,
  `loro = "=1.16.0"`); no new dependency.
- **Existing tests stay as they are**: `T072`'s and `T107`'s
  comparisons through `operations_since` are not switched to bytes
  (V5).
- **Only `keepclone-document` and `core/doc/architecture/document.md`
  change.** `keepclone-sync`, `keepclone-core`, `bindings/`, `mobile/`,
  `frontend/`, `backend/` and `doc/adr/` are untouched (V7).
- **The sealed row is not in the claim.** Nothing in `seal.rs` or the
  crypto crate changes.

## Definition of done

Product checks, from `core/` (`doc/toolbox.md`, `core/CLAUDE.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

No measurement row: the `state_size` example (`doc/toolbox.md`,
"`cd core && cargo run -p keepclone-document --release --example
state_size`") is run only if an export's length changes, which the
assumptions below say it does not (V8).

Assumptions about the tree, to check before the first edit:

- A std `HashMap` that becomes a `LoroValue` exists only in
  `attribute_value` (`loro/body.rs`) and `attachment_value`
  (`loro/document.rs`) across `core/crates`.
- Every other value the document writes is a scalar.
- Two runs can be held to the same commit stamps: every write path
  the test drives commits under the stamp the document or session
  holds, never one Loro takes from the system clock.
- A document can be opened twice from the same bytes with the same
  peer id.
- `loro::LoroMapValue` is exported by `loro` 1.16.0 and collects from
  `(String, LoroValue)` pairs.
- Fixing the order changes no export's length.
- Nothing in production code compares a fresh export to stored bytes.

## Risks

- **A test that passes on today's tree by chance.** Two random orders
  agree sometimes; with few map values the "red first" proof is weak.
  Shown by a pass in the repeated runs on the unchanged tree.
- **A stamp or a peer that differs between the runs.** The test would
  fail for a reason that is not this one. Shown by a byte difference
  that persists after the fix while the spelled operations differ in a
  change's timestamp or peer line.
- **Loro varies a checkpoint or snapshot for its own reasons.** Then
  AC 4 applies to that export. Shown by the delta passing while the
  other export fails.
- **A merge with `T107`**, which edits `loro/document.rs` and
  `document.md` in other places. Shown by a conflict on rebase.
- **A 32-bit build orders maps differently.** Out of the claim (V2);
  the trap says so.
