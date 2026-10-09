# T064 — plan

Prepared under a lead at `e5cdb09b`. Read, not run: no generator was
run in preparation; the collision list below is B187's and B209's.

## Open to veto

| # | Default taken | Alternative | Why the default |
| --- | --- | --- | --- |
| 1 | Move the document's four off the crate root into a module | Rename the messages' four (`NoteView`, `LineView`, …) | A rename changes generated Dart and every screen naming the types, needs the message slot, and churns `mobile/lib` for a risk that is latent. A move changes no message and no Dart. F110 made the same choice for `HeldRow` |
| 2 | The module is `keepclone_core::document_api` | `keepclone_core::document` | One pattern, one name: `account_api` already means "what this crate's own types speak, off the root". `document` reads as the document crate itself |
| 3 | Only `Note`, `Line`, `Heading`, `Mark` move; `Anchor`, `AttachmentRef`, `Checklist`, `ChecklistItem`, `Edit`, `LabelEntry`, `MetaKey`, `MetaValue` stay at the root | Move all twelve | `account_api` moved only the doubled seven and left `Account` and the rest at the root. Moving twelve churns every `Account` caller for names that collide with nothing |
| 4 | Add a committed check for the rule, in `keepclone-core`'s tests | Rely on the toolbox row | The row cannot see these four: the generator does not follow a cross-crate re-export. Without a check that fails, nothing proves the task and nothing stops the next one |
| 5 | `account_api`'s doc comment is corrected to state the rule as the generator needs it (unique at the root and in what the generator scans) | Leave it | It says "unique across this crate's public surface", which its own module already contradicts (`account_api::HeldRow` beside `application::HeldRow`). It is in the file this task edits |

## Analysis

```yaml
core/crates/keepclone-core/src/lib.rs:
  pub use keepclone_document::{Anchor, AttachmentRef, Checklist,
    ChecklistItem, Edit, Heading, LabelEntry, Line, Mark, MetaKey,
    MetaValue, Note}            native only; doc: "the note model ...
                                a shell renders"
  pub mod account_api { pub use crate::account::{AccountState, HeldRow,
    HoldReason, PassOutcome, QuarantinedRow, RecordKind, RowKind} }
                                native only; the precedent
  pub use application::{Application, NoAccountCause, Phase, Session}
                                the same items as messages' - one item,
                                two paths, not a collision
core/crates/keepclone-core/src/application.rs:
  pub use messages::{..., Heading, Line, Mark, Note, ...}
                                not touched
root importers of the four (whole core/, incl. bindings, playground):
  tests/application.rs          Heading as LineHeading, Mark
  tests/account_sync.rs         Heading
  tests/application_copies.rs   keepclone_core::Mark::Bold (path)
  tests/application_delete_race.rs  Note
  src/ and bindings/            none; frb_generated.rs names the
                                messages' types by full path
```

Why the root needs the four at all: `NoteOperation` (root, from
`account/notes.rs`) carries `keepclone_document::Mark` and `Heading`,
and `Account` hands back the document's `Note`. A caller of `Account`
needs them; a shell does not. So they move, they do not vanish.

What the generator sees: it runs `cargo expand` over the Flutter crate
and scans `crate::api` and `keepclone-core::application::messages`; it
reported `HeldRow` when the account's one stood at the root of
`keepclone-core` itself. It has never reported the document's four
(B187, B209), because their definitions live in another crate. The move
keeps that true and makes it true by construction.

## Implementation Strategy

1. In `lib.rs`, drop `Heading`, `Line`, `Mark`, `Note` from the root
   re-export and add a native-only `pub mod document_api` re-exporting
   them from `keepclone_document`, with a doc comment in the shape of
   `account_api`'s: what is in it, for whom, and why it is off the root.
2. Rewrite the root re-export's doc comment for the eight that stay
   (they are what an `Account` caller passes, not what a shell renders),
   and correct `account_api`'s statement of the rule (veto 5).
3. Point the four test files at `document_api`. Test bodies do not
   change; an alias may stay where a file names both `Heading`s.
4. Add the committed check (veto 4).
5. Regenerate the bindings and prove nothing generated moved.
6. Docs: `bindings.md`, the application slice page.

Rejected on the way: renaming (veto 1); a private module or a `#[cfg]`
to hide the re-export (a shell-facing facade must still offer the types
to `Account` callers); adding `#[frb(ignore)]` to the document's types
(the document crate must not know about a binding, and the Rust-side
confusion stays).

## Files to Modify

```yaml
core/crates/keepclone-core/src/lib.rs:     the re-export, document_api,
                                           two doc comments
core/crates/keepclone-core/tests/application.rs:          imports
core/crates/keepclone-core/tests/account_sync.rs:         imports
core/crates/keepclone-core/tests/application_copies.rs:   one path
core/crates/keepclone-core/tests/application_delete_race.rs:  imports
core/crates/keepclone-core/tests/<new>.rs: the guard (name: the
                                           behaviour it holds)
core/doc/architecture/bindings.md:         the bare-name trap: the four
                                           and document_api beside the
                                           seven and account_api; the
                                           trap's binds unchanged
core/doc/slices/application/application.md:
                                           "The note model a shell
                                           renders (Note, Line, …) is
                                           re-exported" - say where
                                           Note and Line are reached
```

## Task Checklist

1. Before the first edit: run the toolbox's regeneration row on the
   base and record, in the log, the md5 list of the generated files and
   the **unfiltered** `randomly pick one` key list (not only the perl
   line's output).
2. Steps 1–3 of the strategy; `cargo test` compiles every caller.
3. The guard. **Claim:** it fails while any type
   `application/messages.rs` declares shares its bare name with a
   different item the crate root exports, and does not fail on one item
   reached two ways (`Phase`, `NoAccountCause` are at the root *as*
   the messages' items). Show it failing with the root re-export of the
   four restored, and passing without it. The mechanism is the
   executor's (a text read in the manner of
   `bindings/flutter/tests/vocabulary_stubs.rs`, or a compile-time
   glob-ambiguity probe); its doc comment says which rule it holds and
   names `bindings.md`.
4. Regenerate twice on the changed tree. **Claim:** every generated
   file's md5 equals the base's after each run, and the unfiltered key
   list equals the base's.
5. Docs (Files to Modify).
6. The gate (Definition of done).

## Boundaries

- **`application/messages.rs` does not change, doc comments included.**
  The generator copies its comments into the committed Dart (D040), so
  a sentence there is a regeneration and a binding change.
- **`core/bindings/flutter/src/api.rs` and its `third_party/` stubs do
  not change.**
- **Generated files are never edited by hand**:
  `core/bindings/flutter/src/frb_generated.rs` and everything under
  `mobile/packages/keepclone_core/lib/src/rust/`. If a regeneration
  changes one, stop and report to the lead: the task has become a
  binding change and needs the message slot.
- **`keepclone-document` does not change.** No rename, no attribute,
  no knowledge of a binding.
- **`application.rs`'s `pub use messages::{…}` does not change**:
  `keepclone_core::application::Note` stays the editor's view.
- **No test changes what it asserts.** Only imports and paths move.
- **The eight other document re-exports stay at the root** (veto 3).
- **`mobile/`, `backend/`, the wasm binding**: untouched. The root
  re-export is native-only, so the wasm build sees no change.
- **`doc/toolbox.md`'s collision row stays as it is**; its "run it
  after any change to `keepclone-core`'s public surface" already covers
  this task.

## Definition of done

Product checks (`doc/toolbox.md`), from the rows' own directories:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   twice, md5 of the generated files compared with the base's
#   (the regeneration row), and the collision row
cairn arch check
```

No mobile gate: no Dart changes. If one did, the task stops (Boundaries).

Assumptions about the tree, to check before the first edit:

- The only root importers of `Note`, `Line`, `Heading`, `Mark` under
  `core/` are the four test files above; nothing under `src/`,
  `bindings/` or `playground/`.
- The root's `Phase` and `NoAccountCause` are the messages' own items,
  and no other root name equals a messages type name.
- `fix/B179-stop-upload-of-removed-picture` and B167's
  `fix/B167-large-upload-cut-by-leaving-app` (`bb3f5756`) import none
  of the four from the root.
- The base's unfiltered collision list is `Account`, `Enrolment`,
  `Storage`, `SecureStore`.

## Shared with tasks in flight

```yaml
B179 (in progress, agent3; core transfer; no message change):
  shared files: none in the plans. Its branch has no commits yet.
B167 (held by RFC011; branch kept at bb3f5756):
  shared files: none (sync.rs, transfer.rs, application_transfer.rs,
  session.rs tests, application-api.md, attachments.md)
B165 (held by RFC010; plan only):
  shared files: none
message slot: not needed - messages.rs, api.rs and the generated files
  do not change; free since B209 landed
rebase rule: whichever lands second rebases onto main. T064 landing
  second re-runs the root-importer search over the rebased tree; one of
  them landing after T064 meets a compile error on a new root import of
  the four, fixed by importing from document_api. The guard catches a
  new message type that takes a root name.
```

## Risks

- **The guard passes for the wrong reason**: it must name the four on
  today's tree. The red run with the re-export restored is what shows
  it.
- **The guard flags one item reached two ways** (`Phase`,
  `NoAccountCause`) as a collision. The green run on the changed tree
  shows it does not.
- **The regeneration moves something** (generator drift, or a cached
  `cargo expand` of the old tree): the md5 comparison with the base
  shows it; stop per Boundaries.
- **A doc still says the shell renders the document's `Note`**: grep
  `core/doc` and `doc/` for the re-export's names after the edit.
