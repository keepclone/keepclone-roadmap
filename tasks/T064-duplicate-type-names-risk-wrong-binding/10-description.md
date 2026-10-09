# Stop four duplicate type names risking a wrong Dart binding

# Abstract

`keepclone_core::Note` is the stored note from the document crate, and
`keepclone_core::application::Note` is the editor's view the app gets
over the bridge: two types with one name, and the same holds for `Line`,
`Heading` and `Mark`. The Dart binding generator tells types apart by
bare name alone; if a later change lets it see both, it binds one of
them at random and says so only in a log line, and for `Heading` and
`Mark`, whose variants match, the wrong pick can compile. Today it does
not see the document's four, so the binding is right; the rule written
in `lib.rs` and `bindings.md` that prevents this is broken, and a
developer reading `use keepclone_core::{Note, …}` gets the other `Note`.

# Context

No user-visible behaviour today. Who meets it is a developer:

```yaml
today, writing Rust against the facade:
  keepclone_core::Note          the document's stored note: title, meta,
                                lines of RichText with key/parent/rank
  keepclone_core::application::Note
                                the editor's view: view number, spans,
                                checklist rows, can_undo
  symptom:  tests/application.rs imports `Heading as LineHeading` to tell
            them apart; tests/application_delete_race.rs takes the
            document's Note from the root beside the application's types
after a change that lets the generator see both (a flutter_rust_bridge
bump that follows cross-crate re-exports, the document crate added to
rust_input, a document type moved into keepclone-core):
  the generator keys Note on its bare name, logs "randomly pick one" at
  INFO and exits 0
  - a pick of the document's Note/Line: frb_generated.rs fails to build
    with type errors that do not name the cause
  - a pick of the document's Heading/Mark (same variants, no serde tag):
    may compile, and a Dart class is then bound to the wrong Rust type,
    as HeldRow once was with can_retry simply missing
```

Read at `e5cdb09b`:

```yaml
core/crates/keepclone-core/src/lib.rs:
  the root re-exports keepclone_document's Anchor, AttachmentRef,
  Checklist, ChecklistItem, Edit, Heading, LabelEntry, Line, Mark,
  MetaKey, MetaValue, Note (native only)
  account_api: the precedent - F110 moved the account's seven doubled
  names off the root into a module; its doc states the rule
core/crates/keepclone-document/src/model.rs:  Heading :22, Mark :94,
  Line :258, Note :721
core/crates/keepclone-core/src/application/messages.rs:  Mark :586,
  Heading :1639, Note :1655, Line :1699; application.rs re-exports all
  four as keepclone_core::application::{Note, Line, Heading, Mark}
core/doc/architecture/bindings.md:
  "A type's bare name has to be unique across everything scanned"
doc/toolbox.md:  the "randomly pick one" row
importers of the four from the root: four test files in
  core/crates/keepclone-core/tests/, nothing under src/ or bindings/
```

**The collision is latent, not live.** B187's and B209's regenerations
recorded the generator's unfiltered collision list as only the four
known one-item keys (`Account`, `Enrolment`, `Storage`, `SecureStore`):
the generator expands `keepclone-core` and does not follow its
`pub use keepclone_document::…`. So the toolbox row prints nothing
before this change as well as after, and cannot be the evidence that it
worked.

Decided (defaults taken under a lead, open to veto in `30-plan.md`):

- **Move, not rename.** The document's four leave the crate root for a
  module, `keepclone_core::document_api`, the way `account_api` holds
  the account's seven. No message, no Dart and no screen changes; the
  messages' four keep their names, which the shells already speak.
- **A committed check guards the rule**, since the generator's row
  cannot see these four.

# Goal

No bare name at `keepclone-core`'s crate root names a different type
from one in the command vocabulary (`application::messages`), so the
binding generator cannot pick the wrong one of two, and a check fails
the moment one comes back.

# Acceptance Criteria

- `keepclone_core::Note`, `Line`, `Heading` and `Mark` at the crate root
  are gone; the document's four are reached as
  `keepclone_core::document_api::{Note, Line, Heading, Mark}`.
- A committed check fails while a type `application/messages.rs`
  declares shares its bare name with a different item the crate root
  exports, and passes on the changed tree.
- Regenerating the bindings changes no generated file, and the
  toolbox's collision row reports the same keys as before the change.
- `bindings.md`'s list of names kept off the root names these four and
  where they went; `lib.rs`'s and the application slice page's
  sentences about the re-exported note model say what is true.
- The core gate and `cairn arch check` are clean.

# Evidence

- `F122`'s preparation — where the doubled four were noticed
- `core/crates/keepclone-core/src/lib.rs`, `account_api` and the
  document re-export, at `e5cdb09b`
- `core/crates/keepclone-core/src/application/messages.rs:586,1639,1655,1699`
- `core/crates/keepclone-document/src/model.rs:22,94,258,721`
- `core/doc/architecture/bindings.md`, "A type's bare name has to be
  unique across everything scanned"
- `doc/toolbox.md`, the "randomly pick one" row
- `F110`'s `40-log.md` — path B and the rule it set
- `B187`'s and `B209`'s `50-result.md` — the collision row's output:
  the four known keys only
