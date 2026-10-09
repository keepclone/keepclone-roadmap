# T064 — result

## Commit

`fd8b7c14` (rebased by the lead onto main 8d61bb13, no conflict; before the rebase `9ad7ba94` on `refactor/T064-duplicate-type-names-risk-wrong-binding`,
cut from `e5cdb09b`, one commit; committed by the executor under the
lead's permission.

```text
refactor(core): move the document's note off the crate root

keepclone_core::Note, Line, Heading and Mark were the document's types,
while application::{Note, Line, Heading, Mark} are the editor's view the
shells get. The binding generator keys types on the bare name and binds
an arbitrary one of two. It misses the document's four today only
because it does not follow a re-export from another crate, so its
collision row could not catch them.

The four now live in keepclone_core::document_api, beside account_api.
tests/root_names.rs fails while a root name is a different item from
the application::messages type of the same name, judging a rename by
the item it names, and on any glob at the root, whose names a text
reading cannot see. No message, binding or Dart change.

Closes T064
```

Steps the lead's brief took over: `roady task start` and `roady task
review` (not run), the store commit (none made), and the code commit.

## Summary

The document's `Note`, `Line`, `Heading` and `Mark` leave
`keepclone-core`'s root for `keepclone_core::document_api`, the way
`account_api` holds the account's seven. The other eight document
re-exports stay at the root. A new test reads `lib.rs` and
`application/messages.rs` as text. It fails while a root name is a
different item from a vocabulary type of the same name, and on any glob
at the root. Where to look: `lib.rs` (the move and three doc comments)
and `tests/root_names.rs`.

## Acceptance Criteria

```yaml
the four are off the root, reached through document_api:
  evidence: cargo test and clippy --all-targets compile every caller
    with the four imported from document_api; the root re-export no
    longer names them (lib.rs).
a committed check fails on a doubled name, passes on the tree:
  evidence: tests/root_names.rs, 6 tests, all passing on the tip.
    - With the base's root re-export of the four put back, the guard
      fails with ["Heading", "Line", "Mark", "Note"] and nothing else,
      so Phase and NoAccountCause (one item reached through
      application) pass.
    - With the reviewer's probes put back (`pub use
      keepclone_document::*;` and `pub use application::Session as
      Reply;`), it fails with ["keepclone_document::*", "Reply"].
    - Fragment tests: a re-export and an alias from another crate are
      named; a name from application under its own name is not; a
      rename from application is judged by its item (Session as Reply,
      Phase as Status named); any glob is named by its path, the
      vocabulary's included. The last two were seen red before the fix.
    - One test pins that the reading finds Account, Phase, Storage,
      version at the root and the four in the vocabulary.
    - Limits, stated in the test's module doc and in bindings.md: a
      nested group (`a::{b::{C}, D}`) and a `pub use` inside a macro
      call are not read. lib.rs has neither.
regeneration changes nothing; the collision row's keys are unchanged:
  evidence: md5 of the 9 generated files after each regeneration on the
    changed tree (two in round 1, one in round 2) equals the base's.
    Unfiltered "randomly pick one" keys: Account, Storage, Enrolment,
    SecureStore on the base and on every run. The perl filter prints
    nothing. git status shows no generated file changed.
bindings.md, lib.rs and the application slice page say what is true:
  evidence: bindings.md's bare-name section names document_api and the
    four beside account_api and the seven, says the gate line cannot see
    a cross-crate re-export, and says what the test refuses and what it
    does not read. application.md says where Note and Line are reached.
    lib.rs's account_api, document_api and root re-export comments say
    who each set is for and what the test fails on.
core gate and cairn arch check clean:
  evidence: below, under Tests.
```

## Changes

```yaml
core/crates/keepclone-core/src/lib.rs:
  the root re-export loses Heading, Line, Mark, Note; a native-only
  pub mod document_api re-exports them; account_api's comment states
  the rule as the generator needs it (one type per bare name across
  the root and application::messages) and what the guard fails on; the
  root re-export's comment says it serves an Account caller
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
cargo test --no-fail-fast:  98 suites, 1698 passed, 0 failed,
                            57 ignored (the live tests)
flutter_rust_bridge_codegen generate:    md5 equal to base; tree clean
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
