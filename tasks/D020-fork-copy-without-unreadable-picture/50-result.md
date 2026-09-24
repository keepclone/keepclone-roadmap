# Result — D020

## Commit

```text
doc(sync): say a fork's copy goes without a picture it cannot read

The fork trap said the copy keeps its pictures and that nothing is
lost: untrue for a picture this device held no bytes or no key for,
which is left off the copy, so the note that stays is its only holder
and whatever takes it off that note deletes it. Accepted as rare (the
maintainer, 2026-09-23). A test pins the no-key branch, which nothing
drove: a missing key must still make the copy.

Closes D020
```

## Summary

The pages a reader of the fork or of a delete forever consults now say
that an unreadable picture is left off the copy and goes with the note
that stays; one test pins the no-key branch of `resealed`. No
behaviour change.

## Changes

- `core/doc/architecture/sync.md`: the trap "A note deleted for good
  takes nothing from its copy" names the exception and the accepted
  loss; "nothing to count" narrowed to what the copy holds. Heading
  and `binds:` unchanged.
- `doc/architecture/sync-loop.md`: "every one the note also shows"
  qualified; points at the trap.
- `core/doc/architecture/attachments.md`: a sentence under the table
  says the note that stays is the only holder; links the trap.
- `doc/adr/0014-attachments-as-content-addressed-blobs.md`: the Cost
  accepted copy line names the no-key case and the accepted loss
  (option B, no Revisions entry).
- `core/crates/keepclone-sync/src/fork.rs`: the doc table's third row
  only.
- `core/crates/keepclone-sync/tests/attachments.rs`: the no-bytes
  test's comment; new test
  `a_copy_is_still_made_when_no_key_here_opens_a_shared_picture`.

## Tests

`cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`
clean; `cargo test` 1069 passed (baseline 1068 + 1). The new test was
seen red with `resealed` turning a failed open into
`SyncError::Keyring` (output in the log). `cairn adr check` no
findings; `cairn context` on `fork.rs` still lists the trap.

## Documentation

As above. ADR-0027, `mobile/` (copy review, Delete-forever dialog) and
F147 left alone: each stays true of what the copy holds.

## Follow-up

None.
