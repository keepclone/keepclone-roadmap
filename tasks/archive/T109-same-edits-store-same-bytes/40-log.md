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
fixing the order changes no export's length: did not hold (corrected
  in review round 1). The delta keeps its length; the checkpoint and
  the stored note moved by a few bytes from run to run on the base and
  are fixed at one such length now. My argument rested on T072's probe,
  which measured a delta only (V8: state_size not re-run, on the sizes
  moving by a few bytes)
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

## Review round 1, 2026-10-18 (reviewer, agent3, tip `6cae172c`)

Exit: **back**, one finding. Every criterion is shown but AC3 (a false
sentence in the rewritten trap).

```yaml
criteria:
  AC1 same writes, same bytes; a test holds it:
    shown: yes. cargo test -p keepclone-document --test same_bytes at
      the tip: 20 runs of 20 green. Base builders (git restore
      --source 78e67c58 of body.rs and document.rs): red, 'left:
      ["delta", "checkpoint", "checkpoint at", "local"]'
  AC2 fixed order; keys, types, nesting unchanged; tests pass:
    shown: yes. A probe (temporary test, removed) spelled
      operations_since for a heading, tick, key, two placements (one
      with no parent and no rank), a register and three pictures
      (both sides, none, width only), on base builders and tip
      builders: every operation line identical (line/value,
      parent/rank, mime/width/height; an absent dimension absent).
      cargo test: 2041 passed, 63 ignored, 0 failed. No existing test
      file in the diff
  AC3 the trap and the operations docs say what holds:
    shown: partly; finding 1
  AC4 an export a fixed order does not fix is named:
    shown: yes, none is left; all four exports are equal at the tip
  AC5 fmt, clippy, test clean:
    shown: yes; all three exit 0. cairn arch check: no findings
mutations:
  picture value on a std HashMap: 20 runs of 20 red, all four exports
  line value {value, line} on a std HashMap: 5 runs of 5 red
  placement keys reversed, {rank, parent} (own, deterministic): the
    probe's delta and local bytes identical to the tip's. Confirms the
    executor: on Loro 1.16.0 those two keys leave Loro's map in one
    order whichever went in first; no test can see that builder
    alone, and the trap's sentence about it is true
  line value keys reversed, {line, value} (own): bytes differ from the
    tip's, and checkpoint/local lengths too (698/953 against 704/971)
boundaries:
  read side of body.rs, registers (meta_value), Loro pin, Cargo.lock,
  existing tests, doc/adr: untouched. Changed files: keepclone-document
  and core/doc/architecture/document.md only. Trap rewritten, not
  deleted. V7 named under Noticed. No byte post-processing
T107: git merge-tree 78e67c58 6cae172c 21ec17db: document.rs and
  document.md changed in both, no conflict markers; T107 adds no
  sentence that relies on bytes differing
tags.rs: confirmed by reading. fresh() writes "{:010}.{peer}.{counter}";
  the counter is not padded and attachments() sorts by the tag string,
  so in one change (one lamport) counter 10 sorts before counter 2
```

Finding 1. `core/doc/architecture/document.md:1113-1115` says a std
`HashMap` put back makes the same writes "export a delta, a checkpoint
and a stored note of equal length and different bytes, every run".
Only the delta keeps its length. The probe on the base builders, three
runs: `lengths delta 457 checkpoint 708 local 969`, `457 710 981`,
`457 721 990`; at the tip `457 704 971` on both runs. The same false
claim is in `50-result.md:19` and `:40` ("nothing stored changes in
... size"), in the log's assumption check ("fixing the order changes
no export's length: held"), and in the commit body. The sizes a device
stores and that the state-size page measured were one random draw;
the change fixes them at another (V8's premise does not hold for the
checkpoint and the stored export). Why the lengths move was not
checked; a compressed snapshot is the likely reason.
- 2026-10-18 lead: review round 1 at 6cae172c, exit back, 1 finding (document.md says the checkpoint and the stored note keep their length under a HashMap; only the delta does), reviewer ran its own probes; the tags.rs finding is confirmed real and the executor files it. Round 2 follows.

## Review round 2, 2026-10-18 (executor, agent3)

Finding 1: fixed. `document.md` now reads: "the same writes then export
a different delta, checkpoint and stored note on every run, on Loro
1.16.0. The delta keeps its length; the checkpoint and the stored note
also change length, by a few bytes, from one run to the next." Why
they move was not measured, so the doc does not say. The same claim
is corrected in `50-result.md` (commit body, Summary, V8 line, V7
note, Tests), in this log's assumption check, and in the commit body
(amended). Gates: fmt and clippy clean, `cairn arch check` no
findings, `same_bytes.rs` 5 runs of 5 passed. New tip `6f6b728f`.

The tags.rs finding is filed as `T121`, in no milestone. A second
probe (temporary test, removed): 12 pictures each committed, then 12
added through `Session::add_attachment`, read back in the order added.
Every production path (session, `editor/content.rs`, `copy.rs`)
commits after each add, so tags differ in their zero-padded lamport
and the counter never decides. The misorder needs several adds in one
uncommitted change, which no path makes today. So T121 is written for
a developer, not for the person using the app, and its title says
"when several are added in one change".

## Review round 2, 2026-10-18 (reviewer, agent3, tip `6f6b728f`)

Exit: **accept**.

```yaml
finding 1: closed.
  git diff 6cae172c 6f6b728f: document.md only, 4 lines; no code.
  document.md:1114-1117 now says every export differs, the delta
    keeps its length, the checkpoint and the stored note change it by
    a few bytes: matches my round-1 probe (base 457/708/969,
    457/710/981, 457/721/990; tip 457/704/971 twice)
  the commit body, 50-result.md (Summary, Tests, Noticed) and this
    log's assumption check say the same; V8 now rests on sizes that
    move by a few bytes
  same_bytes.rs at 6f6b728f: green
T121 reasoning: holds. Read at 6f6b728f: copy.rs rewrite_attachments
  and editor/content.rs write_pictures commit after each add, and the
  session adds one picture per edit; labels are added several per
  change, but a label's value is a scalar and labels() is a set, so
  tag order does not reach a reader there
```
- 2026-10-18 lead: round 2 at 6f6b728f, exit accept, 0 findings; reviewer ran its own probes both rounds. Rebased without conflict onto e9e8f54b (mobile changes only); core suites rerun by the lead in agent3.
- 2026-10-18 lead: tip 56613377; cargo fmt, clippy, cargo test --no-fail-fast (2041 passed, 0 failed, 63 ignored) and cairn arch check rerun in agent3.
