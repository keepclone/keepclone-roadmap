# T109 result: make the same edits store the same bytes

Branch `test/T109-same-edits-store-the-same-bytes` in the keepclone
repository, cut from 78e67c58, tip `6f6b728f`. Executed under the v2.1
lead: the lead set the status and owns `roady task review`; the lead
gave permission to commit, so the change is committed on the branch
(not pushed) and this directory is committed in the store.

## Commit

```text
test(core): make the same edits store the same bytes

A line attribute's value and a picture's value were maps built in a
std HashMap, whose seed differs per map. Loro keeps a map value in its
own unseeded hash map and encodes the entries in the order it yields
them, which follows the order they went in where two keys collide. So
the same writes on one peer exported a different delta, checkpoint and
stored note on every run; the checkpoint and the stored note also
changed length by a few bytes.

Both values now collect their entries into LoroMapValue in one fixed
order; keys, value types and nesting are unchanged. A test exports
the same writes twice and compares the bytes, and the trap in
document.md says what holds and where it stops.

Closes T109
```

## Summary

`attribute_value` (`loro/body.rs`) and `attachment_value`
(`loro/document.rs`) build their map values from a fixed sequence of
entries collected into `loro::LoroMapValue`, where they used a std
`HashMap`. Same keys, same value types, same nesting; a picture's
missing width or height is still left out. A new test,
`tests/same_bytes.rs`, makes a write of every kind twice from one
stored note on one peer at one stamp and compares four exports by
their bytes. The trap in `core/doc/architecture/document.md` is
rewritten to the claim that holds now and its limits. Nothing a person
sees changes, and nothing stored changes in keys or types. The delta
keeps its length. The checkpoint and the stored note were a few bytes
longer or shorter from run to run, and are now fixed at one of those
lengths (reviewer's probe: base checkpoint 708/710/721, stored
969/981/990; tip 704 and 971 on both runs). Why the lengths move was
not measured.

V8 (state_size not re-run) now rests on the sizes moving by a few
bytes, not on their being equal.

## Acceptance Criteria

```yaml
AC1 the same writes export the same delta, checkpoint and stored bytes; a test holds it:
  evidence: tests/same_bytes.rs,
    the_same_writes_from_the_same_state_export_the_same_bytes. Writes:
    title, text insert and delete, a bold mark, heading, tick, key and
    placement (parent and rank) on 12 lines, a register (Pinned), a
    label, 20 pictures with dimensions and one without. Compares
    export_delta, export_checkpoint, export_checkpoint_at and
    export_local.
  base (builders unchanged): failed 20 runs of 20, each on all four:
    'left: ["delta", "checkpoint", "checkpoint at", "local"]'. These
    runs had one picture with dimensions; the 20 added later only add
    map values, which cannot make the base pass more often
  branch: the final test passed 20 runs of 20, and in the full suite
  the writes really happen: the_runs_compared_hold_every_write reopens
    the stored export and reads the title, the edited text, ticks,
    keys, a parent and rank, the register, the label and the pictures
    (with and without dimensions) back
AC2 fixed order; keys, types and nesting unchanged; existing tests pass:
  evidence: the diff of body.rs and document.rs (same key constants,
    same LoroValue variants, the placement still nested in the line
    value, filter_map drops a missing dimension); cargo test: every
    test that passed on the base passes, no existing test edited
    (git diff 78e67c58 --stat touches no other test file)
AC3 the trap and the docs of operations.rs and operations_since say what holds:
  evidence: document.md, "The same writes export the same bytes on one
    build target" (was "Two exports of the same writes need not be the
    same bytes"); binds gain loro/document.rs. operations.rs module doc
    and operations_since's doc comment now give the reasons the
    spelled form still has: a failing comparison names the operation,
    and sorted entries hold across build targets
AC4 an export a fixed order does not fix is named:
  evidence: none. All four exports are equal on the branch; the
    limits that stay (another peer, another build target, the sealed
    row) are written in the trap
AC5 fmt, clippy, test clean in core/:
  evidence: see Tests
```

Mutations run on the branch (each put back with `git restore`, and
`git diff` checked after):

```yaml
picture value built from a std HashMap again, line values fixed:
  first test (one picture with dimensions): failed 4 runs of 5, passed
    1 by chance; the test now adds 20 such pictures
  final test: failed 20 runs of 20, on all four exports
line value {value, line} built from a std HashMap again:
  failed 5 runs of 5, on all four exports
placement {parent, rank} built from a std HashMap again, alone:
  passed 5 runs of 5. On Loro 1.16.0 these two keys leave Loro's map
  in one order whichever went in first, so no test can see this
  builder alone today; it is fixed anyway (plan step 2) and the trap
  says the claim rests on no two keys' hashes
```

## Changes

```yaml
core/crates/keepclone-document/src/loro/body.rs:
  attribute_value builds the line value and the placement through
  map_value, a fixed-order collect into LoroMapValue. The read side
  (Attributes, read_lines, Reader, unpack, apply, marks_of) untouched
core/crates/keepclone-document/src/loro/document.rs:
  attachment_value: mime, width, height in that order into
  LoroMapValue, a missing dimension left out; HashMap import dropped.
  operations_since: doc comment
core/crates/keepclone-document/src/loro/operations.rs:
  module doc only
core/crates/keepclone-document/tests/same_bytes.rs:
  new: the byte test and the check that its writes landed
core/doc/architecture/document.md:
  the trap rewritten, binds gain loro/document.rs
```

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:
  base 78e67c58: 2039 passed, 0 failed, 63 ignored
  branch 6cae172c: 2041 passed, 0 failed, 63 ignored (the two new
    tests in same_bytes.rs)
cargo test -p keepclone-document --test same_bytes: 20 runs on the
  base (all failed), 20 on the branch (all passed), plus the mutations
round 2, tip 6f6b728f (a doc sentence changed, no code): fmt and
  clippy clean, same_bytes.rs 5 runs of 5 passed
cairn arch check: no findings
not run: state_size (V8: the entries do not change, and the sizes
  move by a few bytes); the wasm32 test run (no target-specific code
  changed)
```

## Documentation

Updated: the trap in `core/doc/architecture/document.md`, the module
doc of `operations.rs`, the doc comment of `operations_since`, a doc
comment on `map_value` and on `attachment_value` saying why the order
is fixed.

Left alone: `doc/adr/` (Boundaries, V7).

## Follow-up

`T121`, filed at the lead's request (see Noticed).

## Noticed

- V7, for the maintainer: ADR-0039's
  `doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md`,
  lines 8-10: "Loro's encoding does not depend on the target, so a
  wasm build writes the same bytes and the native number is the
  number." The sizes are one draw of lengths that moved by a few bytes
  from run to run (see Summary); "the same bytes" may not hold for a
  map value's entry order, which follows a word-sized hash
  (rustc-hash's FxHasher on usize). Read, not run on wasm32. Not
  edited (V7).
- Filed as `T121`, in no milestone: pictures added in one change read
  back out of the order they were added once two of their tags
  straddle a power of ten. No person sees it today: a second probe
  showed pictures committed one by one, and added through
  `Session::add_attachment`, read back in order, and every production
  path commits after each add. So T121 is written for a developer.
  Proposed place: v2.2 or later, beside the first batch-add path (an
  import); nothing is lost, the order is wrong. An add-wins set's tag
  (`tags.rs`) ends in a counter
  that is not zero-padded, so `….10` sorts before `….2`, and
  `attachments()` reads pictures in tag order. Run once with a
  temporary assertion in `same_bytes.rs` (removed): 20 pictures added
  in one change, after one label, read back as `sized-8 … sized-17,
  sized-0, sized-18, sized-19, unsized, sized-1 … sized-7`. The same
  sort picks a member's newest add (D2a). Not fixed here: `tags.rs`
  and the stored tag are outside this task's Boundaries. The test
  looks pictures up by hash for this reason.

Tip after the rebase onto e9e8f54b: 56613377 (the same change; core suites and cairn arch check rerun green by the lead).
