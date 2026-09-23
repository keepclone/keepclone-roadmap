# Plan — T056

## Analysis

- `fork.rs:77-121` `keep_as_copy` builds the copy with
  `LoroDocument::from_local(peer, &note.document)`: the device's whole
  document of the note, history included, under a new random id. Its
  first row is a checkpoint (`tests/notes.rs:246` pins that).
- `forked_from`, `copy_cause`: text marks no non-test code reads. The
  copy review copes with the original gone (`copy_review_screen.dart:120`).
- A purge (`engine.rs:580` `delete_record`; `apply.rs:85-98` for an
  arriving tombstone) forgets one record and queues the deletes of the
  pictures that record names. `reseal_shared_pictures` has already given
  the copy its own address for every picture both notes show (ADR-0014 §4).
- A copy exists only when the device's history ends behind the arriving
  checkpoint's cut (`BehindCut`), so the shared past is older than the
  horizon: state in the copy, history in neither note.
- So what a purge takes from a copy is nothing, by construction. The
  stale claims are `ADR-0027` r4 and §4 (history referenced, lost on
  purge), `confirm_delete_forever.dart:7-9`, `notes-list.md:591-592`.

## Implementation Strategy

Record the answer, pin it with two tests, build no count. Rejected: a
`TrashDueUnder`-style read and a field on the Delete-forever
confirmation; both would answer zero for every note, always.

## Open to veto (defaults taken; the maintainer confirms at `ready`)

| Question | Default | Alternative |
| --- | --- | --- |
| Count or no count | No count; T056 closes as answered | Keep a zero-returning read for T067 |
| T067 | Cancelled: nothing to warn about | Keep it, reworded as "history goes with the note" (the dialog says that already) |
| ADR-0027 (carries preference r5, so escalated) | Dated revision (T056); remove r4 from `rationale`, as ADR-0040 removed its r8; §4 prose stays as the snapshot-era record | Leave r4 and add the revision alone |
| ADR-0040 | Extend the *Relations* sentence on ADR-0027: the copy carries its own document, so a purge of the note takes nothing from it | Revision entry only |
| History view past the horizon (F089, unbuilt) | Reads a record's own document and retained checkpoints, never through `forked_from` | Follow `forked_from` into the original's retained checkpoints, reviving a (small) count |
| Where the trap lives | `core/doc/architecture/sync.md`, bound to `fork.rs` and `mobile/lib/notes/list/widgets/confirm_delete_forever.dart` | Root `sync-loop.md` only |

## Files to Modify

```yaml
core/crates/keepclone-sync/tests/notes.rs:        test 1
core/crates/keepclone-sync/tests/attachments.rs:  test 2
core/doc/architecture/sync.md:     trap "A note deleted for good takes
                                   nothing from its copy", after the
                                   fork section
doc/architecture/sync-loop.md:     fork step 1 "history and all", a link
doc/adr/0027-fork-detection-and-resolution.md:  revision; r4; revised:
doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md:
                                   Relations sentence
mobile/lib/notes/list/widgets/confirm_delete_forever.dart:7-9  comment
mobile/doc/architecture/notes-list.md:591-592                  sentence
```

## Task Checklist

1. Baseline: run the done gate before the first edit.
2. Test 1, `tests/notes.rs`, beside the fork test — claim: *a note
   deleted for good takes nothing from the copy that forked off it*. After
   the original is purged and every device has passed, the copy reads the
   text and version it had on the device that made it, and a device that
   never held the original reads the same.
3. Test 2, `tests/attachments.rs`, beside the reseal test — claim: *a
   picture the copy shared with its original survives the original's
   purge*: it still opens on the copy after the purge's picture deletes
   have gone out.
4. Both pass today; each mutation below fails them; revert.
5. Docs and ADR edits per the defaults; the mobile comment and page: a
   copy owns its history, so there is nothing about copies to say.
6. Done gate; `50-result.md` names T067 for cancellation and F127, whose
   description cites r4 as standing.

## Boundaries

- No change to `fork.rs`, `engine.rs`, `apply.rs`, `messages.rs` or any
  core source: this task adds tests only in `core/`.
- No message, no generator run, no Dart beyond the comment.
- `frontend/` is read-only; the design notes are dated and not edited.
- ADR-0027 §4's prose is not reworded; the revision carries the change.
- T067 and F127 are not edited here; the result names them.
- The tombstone that drops an owed edit (`B088`: an owed edit for a note
  purged elsewhere is lost with the record row) is not fixed.

## Definition of done

```sh
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target \
  cargo test -p keepclone-sync --test notes --test attachments  # first
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings   # target dir as above
cd core && cargo test                                  # target dir as above
cd mobile && fvm flutter analyze                       # no issues
grep -rn "counts no fork descendants" mobile/          # nothing
grep -n "T056" doc/adr/0027-fork-detection-and-resolution.md  # revision
cairn context mobile/lib/notes/list/widgets/confirm_delete_forever.dart
  # lists the new trap
cairn adr check && cairn arch check                     # clean
```

## Load-bearing tests and their mutations

| Test | Mutation a reviewer repeats | Must |
| --- | --- | --- |
| a note deleted for good takes nothing from the copy that forked off it | `apply.rs` tombstone branch also forgets every note whose `forked_from` names the record | fail |
| a picture the copy shared with its original survives the original's purge | `reseal_shared_pictures` returns `Ok(())` first | fail |

## Risks

- Test 2 passing under its mutation means no picture delete went out;
  it must see one first. Fixtures extend test helpers, never production.
