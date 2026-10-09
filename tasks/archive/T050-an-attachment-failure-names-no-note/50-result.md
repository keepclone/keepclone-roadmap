# Result — T050

Branch `fix/T050-an-attachment-failure-names-no-note`, tip `295fee67`:
cut from main at 2654b76c as `ee0047bd`, rebased onto 7f9cafa3 with no
conflict and every check rerun clean. Committed under a lead, which takes over
`roady task start`, `roady task review` and every store commit.

## Commit

```text
fix(notes): let a failed new note claim no note it does not have

CreateNote mapped a failure to create through the note-scoped mapping
with an empty id, so a NoSuchNote from ranking the new note answered
"that note is gone" about a note that never existed. The account mints
the id and returns none on failure, so the refusal now goes through the
list's mapping, which carries no note id.

Pin AttachmentBytes answering PictureUnreadable for bytes that hash to
their address but do not open under the account's keys; T031 fixed
that read's mapping without the test.

Closes T050
```

## Summary

- `CreateNote`'s `create_note` failure now goes through the list's
  `refusal()` (V2). That mapping has no arm that builds `NoSuchNote`,
  `NoteNotOpen` or `NoteInTrash`, so a `NoSuchNote` from ranking becomes
  `Internal`. The `close_note` failure keeps `refused(error, &note_id)`:
  it has a real id.
- One test pins `AttachmentBytes` answering `PictureUnreadable`. The
  missing picture was already pinned.

## Acceptance Criteria

| Criterion | Evidence |
| --- | --- |
| No refusal carries an empty `note_id`; `CreateNote` maps through a mapping with no note-scoped variant | `git grep -nE 'refused\([a-z_]+, ""\)' 2654b76c -- core/crates/keepclone-core/src` finds `application/notes.rs:28`; the same grep on the working tree finds nothing (exit 1). A grep for `""` and `String::new()` under `application/` finds only a label lookup (`application.rs:888`). `refusal()` (`application.rs:1074-1089`) has no note-scoped arm. Shown at the code, not by a test (V6) |
| A test pins `AttachmentBytes` for a missing picture and for bytes that do not open | Missing: `a_hash_the_account_does_not_hold_is_its_own_refusal` (existing). Do not open: `a_picture_whose_bytes_do_not_open_is_its_own_refusal` (new). Removing `PictureUnreadable`'s arm from `picture_failure` made the new test fail with `Refused { failure: Internal { message: "the picture cannot be drawn: the blob is sealed under epoch 2, which this keyring does not hold" } }`; mutation reverted |
| No message in `messages.rs` changes; binding not regenerated | `git diff --stat 2654b76c ee0047bd` names only `application/notes.rs` and `tests/application_editor.rs` |
| fmt, clippy, test clean | `cargo fmt --check`: no output. `cargo clippy --all-targets -- -D warnings`: exit 0. `cargo test --no-fail-fast`: exit 0, 1754 passed, 0 failed, 58 ignored |

## Changes

- `core/crates/keepclone-core/src/application/notes.rs`:
  `create_note` maps a failure to create through `refusal()`; its doc
  comment says why no id is in reach.
- `core/crates/keepclone-core/tests/application_editor.rs`:
  `a_picture_whose_bytes_do_not_open_is_its_own_refusal`. A device of
  the same account with an epoch-2 keyring
  (`TwoDevices::device_with_a_newer_epoch`) attaches and uploads a
  picture; a device without epoch 2 asks for it, downloads bytes that
  hash to the address, and cannot open them. No new helper, no `src`
  seam.

## Tests

- `cd core && cargo fmt --check`: clean.
- `cd core && cargo clippy --all-targets -- -D warnings`: clean.
- `cd core && cargo test --no-fail-fast`: 1754 passed, 0 failed, 58
  ignored (the live tests).
- `cairn arch check` from the root: no findings.
- Nothing by hand or on a device.

## Documentation

- `core/doc/architecture/application-api.md` read at the three places V8
  names: the `CreateNote` line (75), the `Failure` paragraph (261-267)
  and the `AttachmentBytes` section (956-961). All stay true; nothing
  changed.
- No `trap:` block (V5).

## Follow-up

None.

## Noticed

- `BlobAddressMismatch` through `AttachmentBytes` is not pinned at the
  command; the sync crate's tests pin the detection
  (`keepclone-sync/tests/attachments.rs`) and the mapping is one arm (V7).
