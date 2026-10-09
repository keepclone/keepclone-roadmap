# T064 — result

## Commit

`2c9d5f4e` on `refactor/T064-duplicate-type-names-risk-wrong-binding`,
cut from `e5cdb09b`; committed by the executor under the lead's
permission.

```text
refactor(core): give the document's note one name the shells do not use

keepclone_core::Note, Line, Heading and Mark were the document's types,
while application::{Note, Line, Heading, Mark} are the editor's view the
shells get. The binding generator keys types on the bare name and binds
an arbitrary one of two. It misses the document's four today only
because it does not follow a re-export from another crate, so its
collision row could not catch them.

The four now live in keepclone_core::document_api, beside account_api.
tests/root_names.rs fails while a root name is a different type from
one application::messages declares. No message, binding or Dart change.

Closes T064
```

Steps the lead's brief took over: `roady task start` and `roady task
review` (not run), the store commit (none made), and the code commit.

## Summary

The document's `Note`, `Line`, `Heading` and `Mark` leave
`keepclone-core`'s root for `keepclone_core::document_api`, the way
`account_api` holds the account's seven. The other eight document
re-exports stay at the root. A new test reads `lib.rs` and
`application/messages.rs` as text and fails while a root name is a
different item from a vocabulary type of the same name. Where to look:
`lib.rs` (the move and three doc comments) and `tests/root_names.rs`.

## Acceptance Criteria

```yaml
the four are off the root, reached through document_api:
  evidence: cargo test and clippy --all-targets compile every caller
    with the four imported from document_api; the root re-export no
    longer names them (lib.rs). On the base the four test files import
    them from the root, which now fails to compile.
a committed check fails on a doubled name, passes on the tree:
  evidence: tests/root_names.rs. With the base's root re-export of the
    four put back (T064-guard-red.txt), it fails with
    ["Heading", "Line", "Mark", "Note"] and nothing else, so Phase and
    NoAccountCause (one item reached through application) pass. On the
    changed tree: 4 passed. Two more tests pin the reading on
    fragments (a re-export and an alias are named; a name from
    application is not), and one pins that it finds Account, Phase,
    Storage, version at the root and the four in the vocabulary.
regeneration changes nothing; the collision row's keys are unchanged:
  evidence: md5 of the 9 generated files after each of two
    regenerations on the changed tree equals the base's (diff empty
    both times). Unfiltered "randomly pick one" keys: base Account,
    Storage, Enrolment, SecureStore; both runs the same four. The perl
    filter prints nothing on base and on both runs. git status shows
    no generated file changed.
bindings.md, lib.rs and the application slice page say what is true:
  evidence: bindings.md's bare-name section names document_api and the
    four beside account_api and the seven, and says the gate line
    cannot see a cross-crate re-export and which test can.
    application.md says where Note and Line are reached. lib.rs's
    account_api, document_api and root re-export comments say who
    each set is for.
core gate and cairn arch check clean:
  evidence: below, under Tests.
```

## Changes

```yaml
core/crates/keepclone-core/src/lib.rs:
  the root re-export loses Heading, Line, Mark, Note; a native-only
  pub mod document_api re-exports them; account_api's comment states
  the rule as the generator needs it (one type per bare name across
  the root and application::messages) and names the guard; the root
  re-export's comment says it serves an Account caller
core/crates/keepclone-core/tests/root_names.rs:   new; the guard
core/crates/keepclone-core/tests/application.rs,
  account_sync.rs, application_copies.rs, application_delete_race.rs:
  imports and one path only; no assertion changed
core/doc/architecture/bindings.md:   the bare-name section (trap binds
  unchanged)
core/doc/slices/application/application.md:   the note-model sentence
core/doc/slices/application/meta.yml:   the document edge's why, which
  said the crate re-exports the note model for a shell to render
```

## Tests

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean, 0 warnings
cargo test --no-fail-fast:  98 suites, 1696 passed, 0 failed,
                            57 ignored (the live tests)
flutter_rust_bridge_codegen generate:    twice; md5 equal to base
collision row:                           same four keys; filter empty
cairn arch check:                        no findings
cairn adr check:                         no findings
```

No mobile gate and no device step: no Dart changed.

## Documentation

Updated: `bindings.md`, `application.md`, the slice's `meta.yml`, the
doc comments in `lib.rs`. Left alone: `doc/toolbox.md`'s collision row
(Boundaries), `messages.rs`'s comments (Boundaries; its line 14 says
"conversions from the note model live beside `Application`", which is
still true).

## Follow-up

None. Noticed: `bindings.md` and `account_api`'s comment both said the
shells' seven "stay at the crate root"; they never did. Both corrected
here.
