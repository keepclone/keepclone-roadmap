# Stop any refusal carrying an empty note id

# Abstract

When the core cannot make a new note, it can answer the shell with
`NoSuchNote { note_id: "" }`: "that note is gone", about a note that
never existed, with no id to look up. A shell developer reading that
failure in a log learns nothing from it. The same defect in reading a
picture's bytes was already fixed on main; that fix still lacks the test
this task asked for.

# Context

"Refusal" here is `Reply::Refused { failure }`, the answer a shell gets
when the core will not do a command. `Failure` is the enum of reasons;
`NoSuchNote` and `NoteNotOpen` are the variants that carry a `note_id`.

```yaml
the picture read (AttachmentBytes), fixed by T031 in d79394cd:
  core/crates/keepclone-core/src/application/editor.rs:1086-1098
    bytes_reply maps every error through picture_failure, then the
    list's refusal(); neither builds a failure with a note id
  failures it can answer today:
    BlobNotYetStored, BlobDeleted, BlobAddressMismatch,
    PictureUnreadable, Offline, ServerUnavailable, UpgradeRequired,
    SignedOut, Internal
  pinned by a test: BlobNotYetStored (application_editor.rs:1745),
    BlobDeleted (application_editor.rs:1912, application_sync.rs:1408)
  not pinned through the command: PictureUnreadable — stored or
    downloaded bytes that do not open under the account's keys
    (account/attachments.rs:638-644)

the new note (CreateNote), still open:
  core/crates/keepclone-core/src/application/notes.rs:26-29
    Err(error) => return refused(error, "")
  core/crates/keepclone-core/src/application/notes.rs:166-178
    refused writes the passed id into NoSuchNote for NoSuchNote and
    RecordDeleted, and maps the rest through the list's refusal()
  core/crates/keepclone-core/src/account/notes.rs:273-285
    create_note mints the id itself; a failure leaves the caller no id
  core/crates/keepclone-core/src/account/notes.rs:1371-1383, :338-356
    creating ranks the note above every other one, which reads every
    held note; a read of another note that fails with NoSuchNote
    reaches the empty id
```

What the shells do with the id today:

- Mobile's tile for a picture never reads a note id
  (`mobile/lib/notes/pictures/blob_image.dart`, `drawsBroken`).
- Mobile's new-note path shows "That note could not be made" for any
  refusal but `AccountFull` and `SignedOut`, and ignores the id
  (`mobile/lib/notes/list/notes_list_screen.dart:520-524`).

So nothing a person sees is wrong today. The empty id reaches a log, a
bug report, or a later shell that trusts `NoSuchNote` to name a note.

# Goal

A refusal either names the note it is about or cannot claim to be about
one.

# Acceptance Criteria

- No refusal the core answers carries an empty `note_id`: `CreateNote`
  maps its failure through a mapping that cannot build a note-scoped
  variant.
- A test pins what `AttachmentBytes` answers for a missing picture and
  for a picture whose bytes do not open.
- No message in `messages.rs` changes; the Flutter binding is not
  regenerated.
- `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings` and `cargo test` are
  clean.

# Evidence

- `F116`'s preparation — `AttachmentBytes` mapped errors with
  `note_id: ""`
- `T031`'s result — "A refusal of `AttachmentBytes` never carries an
  empty `note_id`", fixed in d79394cd
- `core/crates/keepclone-core/src/application/notes.rs:28` on f3c63e77
