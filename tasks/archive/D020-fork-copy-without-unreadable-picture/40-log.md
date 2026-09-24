# Log — D020

## Baseline (at d02135f, before any edit)

```text
cairn adr check                               No findings
cairn context .../fork.rs                     lists "A note deleted for good takes nothing from its copy"
grep "no key" core/doc/architecture/sync.md   no hit
grep "nothing is lost by dropping" fork.rs    :130
grep "costs nothing" tests/attachments.rs     :827 (the plan said :799; the file grew since 929c11a)
cargo test                                    1068 passed, 0 failed, 39 ignored
```

## The no-key test

`a_copy_is_still_made_when_no_key_here_opens_a_shared_picture`: the
phone seals the picture under a keyring the account does not hold and
writes it with `write_note_with_blob`; the laptop downloads the bytes
(`download_blob` checks the address and never opens them), so
`bytes_of` holds them and `open_blob` fails. No helper was added: the
one call site builds the sealed entry inline.

Red: `resealed` mutated to
`open_blob(keyring, &held).map_err(|_| SyncError::Keyring)?` (a bare
`?` does not compile: `SyncError` has no `From<BlobOpenError>`):

```text
test a_copy_is_still_made_when_no_key_here_opens_a_shared_picture ... FAILED
test a_copy_is_still_made_when_a_shared_picture_has_no_bytes_here ... ok
thread '...no_key_here_opens_a_shared_picture' panicked at
crates/keepclone-sync/tests/support/mod.rs:245:62:
the keyring does not derive the settings record's id
test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 27 filtered out
```

The failed pass is what the test guards: the pull errors instead of
making the copy. Restored from a backup; green after.

## Gate (after)

```text
cargo fmt --check                              clean (exit 0)
cargo clippy --all-targets -- -D warnings      Finished, no warnings
cargo test                                     1069 passed, 0 failed, 39 ignored (baseline + 1)
cairn adr check                                No findings
cairn context .../fork.rs                      still lists the trap
grep "no key" sync.md                          :499, inside the trap
grep "nothing is lost by dropping" fork.rs     no hit
grep "costs nothing" tests/attachments.rs      no hit
diff --stat against d02135f, core/crates       fork.rs 6 (doc table row), tests/attachments.rs 49 (comment + the test)
ADR diff Revisions/revised lines               0
```

Checklist step 6 (F147 open question 3): every new sentence says
"whatever takes it off the note that stays" or "when that note loses
it"; none names a delete forever as the only way.

## Plan note

The plan's Boundaries still say "no new test" and "every test body
stays", written before the lead's flip; its Strategy and gate carry
the flip. The new test changes no existing test body, so both hold.
