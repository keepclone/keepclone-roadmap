# T064 — review

## Round 1

Reviewed `2c9d5f4e` (one commit over `e5cdb09b`) in slot `agent2`,
detached; every probe below was undone, and the tree was left clean.

```yaml
criteria:
  - criterion: the four are off the root, reached through document_api
    shown:     yes
    by: >-
      lib.rs:87-90 lists only the eight; document_api (lib.rs:77-79)
      re-exports the four; no glob at the root. The four test files
      import from document_api and compile (clippy --all-targets, cargo
      test). grep for keepclone_core::(Note|Line|Heading|Mark) over core,
      doc, mobile/lib, mobile/doc, backend: no hit.
  - criterion: a committed check fails on a doubled name, passes on the tree
    shown:     partly
    by: >-
      Mutation 1 (base re-export of the four put back at lib.rs:87):
      no_root_name_is_a_different_type_... FAILED with
      ["Heading", "Line", "Mark", "Note"], not Phase or NoAccountCause.
      Mutation 2 (`pub use keepclone_document::LabelEntry as ViewSort;`
      and `pub struct Operation;` at the root): FAILED with
      ["ViewSort", "Operation"]. Passes on the tip (4 passed). Two root
      exports it does not see: see finding 1.
  - criterion: regeneration changes nothing; collision keys unchanged
    shown:     yes
    by: >-
      flutter_rust_bridge_codegen generate from
      mobile/packages/keepclone_core, exit 0; git status shows no
      generated change. Unfiltered keys: Enrolment, Storage, Account,
      SecureStore. The toolbox's perl filter prints nothing.
  - criterion: bindings.md, lib.rs and the slice page say what is true
    shown:     yes, but for one sentence (finding 1)
    by: >-
      Read bindings.md:264-291, application.md:114-127, meta.yml:26-30,
      lib.rs's three comments. Each matches the code. bindings.md:289-291
      repeats the guard's claim that finding 1 shows too wide.
  - criterion: core gate and cairn arch check clean
    shown:     yes
    by: >-
      cargo fmt --check exit 0; cargo clippy --all-targets -D warnings
      exit 0, 0 warnings; cargo test --no-fail-fast 98 suites, 1696
      passed, 0 failed, 57 ignored; cairn arch check and cairn adr check
      "no findings". Wasm rows: cargo build and clippy --target
      wasm32-unknown-unknown -p keepclone-wasm, exit 0 both.

boundaries:
  messages.rs, application.rs, api.rs, frb_generated.rs, mobile/,
    keepclone-document: not in `git diff e5cdb09b..2c9d5f4e --stat`
  tests: imports and one path only; no assertion changed
  the eight other document re-exports: still at the root (lib.rs:87-90)
  80-character lines: none over 80 in the changed hunks

findings:
  - what: >-
      The guard passes while the root exports a document Note through a
      glob, or a different item under a vocabulary name renamed from
      `application`. AC2 says it fails while a messages type shares its
      bare name with a different item the root exports; both are
      counterexamples. `re_exports` (root_names.rs:126-138) yields "*"
      for a glob, which matches no name; `doubled_names`
      (root_names.rs:77-85) exempts by the path alone, so
      `application::Session as Reply` counts as the vocabulary's Reply.
      The module doc (root_names.rs:13-16) and bindings.md:289-291 state
      the wider claim and name neither limit.
    shown_by: >-
      Added at lib.rs after `pub use keepclone_sync::Clock;`:
      `pub use keepclone_document::*;` and
      `pub use application::Session as Reply;` (native cfg). Then
      `cargo test -p keepclone-core --test root_names`: "test result:
      ok. 4 passed". With `type ProbeNote = keepclone_core::Note;` and
      `type ProbeReply = keepclone_core::Reply;` added to the test, the
      build resolves Note and fails only on Reply with "missing generics
      for struct `keepclone_core::Session`": both names are at the root
      as the other item.
    to_close: >-
      Either the reading refuses these (a glob from a path other than
      the vocabulary's counts as a failure; an alias from application
      is exempt only when it keeps the item's own name), each with a
      fragment test beside the two there; or the module doc and
      bindings.md say what the reading does not see. Re-run the probe
      above.

signals: []

noticed:
  - lib.rs:59 "fails when a root name comes back" reads as history; it
    could say what it fails on.
  - The commit subject says the document's note gets "one name the
    shells do not use"; it keeps the name Note and moves to a module.

judgement of the text reading:
  comment:          `//` and `///` lines are skipped; a `pub use` inside
                    an unindented `/* */` would be read, which fails safe
  cfg:              ignored, so every target's exports count; fails safe
  multi-line use:   joined until `;`; mutation 1 was multi-line, caught
  rename `as`:      the alias is taken; caught from another crate
                    (mutation 2), missed from `application` (finding 1)
  not probed:       nested groups `a::{b::{C}, D}` and an indented
                    `pub use` inside a macro would also be missed
  matters?          The regression the task is about (an explicit
                    re-export of a document type at the root) is
                    caught. The glob is the one gap a plausible edit
                    could hit; the rest are unlikely. Cheap to close.

exit: back
```

## Round 2

Re-checked `fd8b7c14`: the amended commit, rebased onto `8d61bb13`
(B057, shell only). Read `git diff 8d61bb13..fd8b7c14` and how it
differs from `2c9d5f4e`. Every probe was undone; the slot is left
detached and clean.

```yaml
finding 1 (glob, and a rename from application):
  closed: yes
  shown_by: >-
    The round-1 probe again: `pub use keepclone_document::*;` and
    `pub use application::Session as Reply;` (native cfg) added after
    `pub use keepclone_sync::Clock;`. `cargo test -p keepclone-core
    --test root_names`: no_root_name_... FAILED with
    ["keepclone_document::*", "Reply"]; 5 passed, 1 failed. Two new
    fragment tests cover each case. A glob is refused by its path, and
    that includes the vocabulary's own path. A rename is judged by the
    item it names, and `Note as Note` from application passes.
  docs: >-
    The module doc (root_names.rs:13-23) and bindings.md:289-296 now
    say what the reading refuses and what it does not read: a nested
    group, and a `pub use` inside a macro. lib.rs has neither.
    lib.rs:59-60 says what the guard fails on, with no history.

mutation 1 again (the four put back at the root):
  the guard FAILED with ["Heading", "Line", "Mark", "Note"]

regeneration:
  flutter_rust_bridge_codegen generate, exit 0; git status shows no
  generated change; unfiltered keys Account, Enrolment, Storage,
  SecureStore; the toolbox's perl filter prints nothing

gate after the rebase:
  cargo fmt --check:                        exit 0
  cargo clippy --all-targets -D warnings:   exit 0, 0 warnings
  cargo test --no-fail-fast:   98 suites, 1698 passed (1696 + the two
                               new guard tests), 0 failed, 57 ignored
  wasm build and wasm clippy rows:          exit 0 both
  cairn arch check, cairn adr check:        no findings

boundaries: >-
  The diff stat lists the same nine files as round 1. messages.rs,
  application.rs, api.rs, the generated files, mobile/ and
  keepclone-document are untouched. No line in the changed files is
  over 80 characters. The commit subject now says the four move,
  which settles the round-1 note on the subject.

findings: []
signals:  []
exit: accept
```
