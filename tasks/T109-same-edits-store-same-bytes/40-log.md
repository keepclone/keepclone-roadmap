- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in agent3 from 78e67c58, beside T107 (same two files, other places); whichever lands second rebases. V7 (the state-size page's wasm sentence) is for the maintainer to read at the accept.

## Execution, 2026-10-18 (agent3, branch `test/T109-same-edits-store-the-same-bytes` from 78e67c58)

Under the v2.1 lead: the lead set the status, owns `roady task review`, and gave permission to commit on the task branch and to commit this directory in the store.

Plan assumptions, checked against 78e67c58 before the first edit:

```yaml
std HashMap -> LoroValue only in attribute_value and attachment_value: held.
  grep over core/crates: the other HashMaps are body.rs's read-side
  Attributes, model.rs key_holders (a lookup), keepclone-sync wire.rs
  and the fake server; none becomes a LoroValue
every other value written is a scalar: held. meta_value, map_record.rs
  loro_value, labels (true), character marks (true) are scalars; set
  tags (tags.rs) are minted from lamport, peer and a counter, no
  randomness
two runs can be held to the same stamps: held. stamp_commits_at before
  the writes; set_record_timestamp(false) leaves no clock to Loro
a document opens twice from the same bytes on the same peer: held
  (from_local(peer, bytes))
loro::LoroMapValue exported by loro 1.16.0, FromIterator<(String,
  LoroValue)>: held (loro lib.rs:79, loro-common value.rs:191)
fixing the order changes no export's length: held by argument, not
  measured. The fixed order is one of the orders a random run could
  draw, and T072's probe showed every such order the same length; the
  entries and their encoding are otherwise untouched (V8: state_size
  not re-run)
nothing in production compares a fresh export to stored bytes: held.
  grep for export_local, export_delta and export_checkpoint over
  keepclone-sync/src and keepclone-core/src: each result is stored,
  sealed or imported, never compared with ==
```

Cause confirmed by running it: `tests/same_bytes.rs` on the unchanged
builders failed 20 runs of 20, every run on all four exports compared
(`["delta", "checkpoint", "checkpoint at", "local"]`).

Fix: both builders collect into `LoroMapValue` in a fixed order. The
test then passed 20 runs of 20.

The first test had one picture with dimensions. With only the picture
builder put back to a std `HashMap` it passed one run of five by chance.
It now adds 20 pictures with dimensions; that mutation then failed 20
runs of 20. Kept in the test's comment.

Found by mutation: a placement's `{parent, rank}` built from a std
`HashMap` again (the line value left fixed) passes 5 runs of 5. On
Loro 1.16.0 those two keys come out of Loro's map in one order
whichever went in first, so the test cannot see that builder alone.
It stays fixed, as the plan says, so the claim does not rest on two
keys' hashes; the trap says so.

`operations_since` and `operations.rs` keep their code (V5); their docs
now give the reasons that still hold: a failing comparison names the
operation, and sorted entries hold across build targets.

The final test (20 pictures) passed 20 runs of 20 on the branch.
`cargo test --no-fail-fast`: base 78e67c58 2039 passed, 63 ignored;
branch 2041 passed, 63 ignored, 0 failed. Branch tip `6cae172c`.

Side finding, not fixed (outside the Boundaries): a set tag's counter
is not zero-padded, so pictures added in one change read back out of
order once tags straddle a power of ten. Shown once with a temporary
assertion (removed); the order it printed is in `50-result.md`,
Noticed. Passed to the lead to file or drop.
- 2026-10-18 lead: executor handed back at 6cae172c; reviewer in agent3. The executor's finding outside the task (pictures added in one change read back out of order: the tag counter in tags.rs is not zero-padded) is filed by the lead after the review confirms it.
