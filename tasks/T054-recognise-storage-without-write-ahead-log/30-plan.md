# Plan: give a refused write-ahead log its own kind

The refusal already has a name in the storage crate
(`JournalModeRefused { granted }`). The facade folds it into
`Database(text)`, and the binding turns every open failure into
`CoreUnavailable { CannotOpen }`. This task keeps the name through
both, so `start` throws `CoreUnavailable { JournalModeRefused }`.
No words on screen change.

## Open to veto

Defaults taken under a lead; each can be vetoed.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| 1 | Where the kind lives | A new variant `JournalModeRefused` on `CoreUnavailableKind`, and the same on `CoreStorageErrorKind` | The app only meets what `start` throws (`actor.rs:263-275`). The handle mirrors the facade's variants, and its exhaustive `From` must decide anyway. A plain `kind` enum is the binding's pattern (`bindings.md`, "An enum with fields in `api.rs` demands `freezed`") | A `cause` field on `CoreUnavailable`: a second enum and an `Option` for one case. Only `CoreStorageErrorKind`, as first written: the app never opens that handle |
| 2 | Its name | `JournalModeRefused` at every layer | One concept keeps one name; the storage crate already uses it | A new name such as `StorageWithoutLog` |
| 3 | Fall back to a rollback journal | No. The core still refuses to open | `storage.md` ("a refusal is an error"); ADR-0016's revision of 2026-09-21 trades the last seconds of typing for the log's speed; the rollback journal costs about a hundredfold per keystroke and a durability nobody tested | Open on `delete` + `FULL` and run slower |
| 4 | Where the kept mode goes across the bridge | In `message` only; the facade variant keeps `granted` | The binding's errors carry `kind` and `message`, nothing else; the mode is for the log, not for a branch | A `granted` field on `CoreUnavailable` |
| 5 | How a test makes the refusal | The unnamed location `""`: SQLite's temporary database answers `delete` | It is already the storage crate's stand-in, and it leaves no file to clean up | `file:<path>?vfs=unix-none`, a VFS with no locking or shared memory: faithful, and it answered `delete` on the host's SQLite in preparation; the executor may use it instead. A read-only directory: a different failure (SQLite raises "attempt to write a readonly database"), which stays `CannotOpen`. A fake storage error: `Storage` is concrete; a seam for it is scope |
| 6 | What the shell says | Nothing changes on screen. The WARNING line names the new kind on its own (`bridge_core_client.dart:85-87` prints `kind.name`) | The start's reason never reaches the screen today; carrying it there is `B049`. Google Keep has no equivalent: it shows no storage-failure screen. Sentence proposed for `B049`: "This phone's storage cannot keep keepclone's notes." | Draw a sentence here: needs `B049`'s change first |
| 7 | Landing order | Alone, rebased onto `F124`'s landing (and `T043`'s if it lands first), regenerated on top of them | `api.rs` and both generated halves are a serial merge point (`bindings.md`) | Fold into `B049`: one regeneration, but `B049` grows by a core change |

Messages: `application/messages.rs` and `Failure` do not change.
`api.rs` does, so `frb_generated.rs` and the Dart under
`mobile/packages/keepclone_core/lib/src/rust/` are regenerated.

## What the later tasks add on this

```yaml
B049: carries start's refusal to the screen; adds SchemaAhead beside
      JournalModeRefused on CoreUnavailableKind, by the same mapping
      in actor::open; gives StartStop a case and a sentence per kind
B176: offers "clear this device" for CannotOpen and SchemaAhead, never
      for JournalModeRefused: clearing leaves the same storage
B040: nothing from this task. Its failure comes after the database
      opened (session.rs, Held::Moving); no file in common
```

## Analysis

```yaml
storage crate:  lib.rs:215-237 raises JournalModeRefused { granted };
                tests/storage.rs pins it with Storage::open("")
facade:         storage.rs:91-104 has no such variant; :115-117 fold
                it into Database(refused.to_string())
binding, app:   actor.rs:263-275 maps every Storage::open error and
                every Session::new error to CannotOpen
binding, handle: api.rs:495-509, exhaustive match on the facade enum
other matches:  none. account.rs, device.rs and enrolment.rs wrap the
                facade enum with #[from]; the wasm binding uses `?`
                into JsError (its Display)
shell:          no exhaustive switch on either kind enum in mobile/lib
                or mobile/test
```

## Phases

1. Facade: add `StorageError::JournalModeRefused { granted }` with the
   storage crate's message; map it one to one; drop the fold and its
   comment.
2. Binding: add the variant to both kind enums with a doc line each.
   Map the facade's variant to it in the handle's `From`, and in
   `actor::open` for `Storage::open`'s error only. Every other open
   failure stays `CannotOpen`.
3. Regenerate both halves; run the bare-name collision check.
4. Tests, for the claims below.
5. Docs: `core/doc/architecture/storage.md` ("The answer is read
   back…") says the refusal crosses as its own kind;
   `core/doc/architecture/bindings.md`, "`start()` answers a `Future`
   of its `Stream`, and throws its refusal", says this refusal has a
   kind of its own.

## Claims the tests must prove

- The facade answers `JournalModeRefused` with the mode SQLite kept,
  not `Database`.
- `start` over that database throws `JournalModeRefused`, with the mode
  in its message (the kind a shell receives; the slot stays empty, as
  for any failed start).
- A database ahead of this build, and any other open failure, still
  arrive as `CannotOpen` through `start`.
- The `CoreStorage` handle's `open` refuses the same database with
  `JournalModeRefused`.

## Boundaries

- `keepclone-storage` does not change: not `choose_the_journal`, not
  what counts as a refusal (`memory` stays accepted), no fallback.
- `mobile/lib/` and `mobile/test/` do not change: the swallow in
  `BridgeCoreClient`, `StartStop` and the screen's words are `B049`'s
  and `B176`'s. The generated Dart is regenerated, never hand-edited.
- `application/messages.rs`, `Failure` and the wasm binding do not
  change.
- `CannotOpen` keeps every other cause: the runtime, `Session::new`,
  a schema ahead.
- Nothing else in `api.rs` moves in this change.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
   # twice, with the md5 comparison the row gives; and its
   # 'randomly pick one' check
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `JournalModeRefused` is matched only in `keepclone-core/src/storage.rs`
  and the storage crate's own files.
- The facade's `StorageError` is matched exhaustively only in
  `api.rs`'s `From`.
- No Dart outside the generated package switches on
  `CoreUnavailableKind` or `CoreStorageErrorKind`.
- `Storage::open("")` still answers `JournalModeRefused { "delete" }`.

## Risks

- `F124` or `T043` lands while this is open: the generated files
  conflict. Shows as a rebase conflict; regenerate on top, never merge
  the generated text.
- A new variant name collides with a bare type name the generator
  scanned. Shows in the collision check.
