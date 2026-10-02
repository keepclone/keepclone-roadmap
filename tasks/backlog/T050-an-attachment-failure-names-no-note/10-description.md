# Stop an attachment failure carrying an empty note id

# Abstract

When reading an attachment's stored bytes fails, the core reports the
failure with an empty note id. No error that call can produce today uses
the id, so nothing goes wrong yet; but if it ever fails for a reason
about a note, the app is told "no such note" about a note that does not
exist, and no test fails.

# Context

```yaml
core/crates/keepclone-core/src/application/editor.rs:271-279
  Err(error) => Reply::Refused { failure: editor_failure(error, "") }
core/crates/keepclone-core/src/application/editor.rs:719-728
  editor_failure writes the passed id into NoSuchNote and NoteNotOpen,
  and falls through to picture_failure for everything else
core/crates/keepclone-core/src/application/editor.rs:731-761
  picture_failure's variants carry a hash, not a note
core/crates/keepclone-core/src/account/attachments.rs:112-133
  today this call returns only blob and picture errors
```

The empty id is inert: no error this call can produce reaches the two
arms that would use it. It is a loaded branch rather than a live bug —
widen `attachment_bytes`'s error surface by one note-scoped variant and
a shell receives `NoSuchNote { note_id: "" }` with nothing to attribute
it to, and no test fails.

# Goal

A failure either names the note it is about or cannot claim to.

# Acceptance Criteria

- `attachment_bytes` maps its errors through something that cannot
  produce a note-scoped failure, or passes a real note id.
- If the branch is kept, the page it belongs to carries a `trap:` block
  naming these paths, per `doc/architecture/traps/schema.yml`.
- A test pins what this call answers for a missing blob and for an
  unreadable picture.
- `cd core && cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `F116`'s preparation — `AttachmentBytes` maps errors with
  `note_id: ""`
- `core/crates/keepclone-core/src/application/editor.rs:271-279`,
  `:719-761`
- `core/crates/keepclone-core/src/account/attachments.rs:112-133`
