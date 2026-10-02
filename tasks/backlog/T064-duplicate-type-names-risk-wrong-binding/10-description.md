# Stop four duplicate type names risking a wrong Dart binding

# Abstract

The core exposes two different types each named Note, Line, Heading and
Mark: one from the note's document model and one from the messages the
app exchanges with the core. The tool that generates the Dart bindings
tells types apart by name alone and picks one at random when two share
it, so a regeneration can silently tie a Dart class to the wrong type,
as already happened once with a field going missing. No check has looked
at these four.

# Context

No user-visible behaviour today; the cost is a binding regeneration
that silently binds a Dart class to the wrong Rust type, as `HeldRow`
once did with a field simply missing.

```yaml
core/crates/keepclone-core/src/lib.rs:64-71:
  pub use keepclone_document::{Anchor, AttachmentRef, Checklist,
    ChecklistItem, Edit, Heading, LabelEntry, Line, Mark, MetaKey,
    MetaValue, Note}
  declared in core/crates/keepclone-document/src/model.rs:18,70,229,630
core/crates/keepclone-core/src/application/messages.rs:
  423  pub enum Mark      the toolbar's three marks
  1180 pub enum Heading   a preview line's heading level
  1196 pub struct Note    the editor's view of an open note
  1232 pub struct Line    one body line with its attributes
core/doc/architecture/bindings.md:222-262:
  "A type's bare name has to be unique across everything scanned" -
  the rule F110 set, and the seven names it moved to account_api
doc/toolbox.md:531-554:
  the codegen | grep 'randomly pick one' | perl row: prints a key only
  when the two objects carry different namespaced names; Account,
  Enrolment, Storage and SecureStore are its known harmless four
mobile/packages/keepclone_core/flutter_rust_bridge.yaml:7:
  rust_input: crate::api, keepclone-core::application::messages
```

The re-export predates `F110` (98c78d7); `F110`'s path B made the
rule and fixed the names it tripped on, and these four did not trip
then. Whether that is because the generator never scans
`keepclone_document`'s types through the root, or because it picked
the right one by chance, is what the toolbox row answers.

Open questions:

- **Rename or stop re-exporting.** Stopping the root re-export (reach
  them as `keepclone_core::document::Note` or from `keepclone_document`
  directly, as `account_api` does for the account's) changes no message
  name and no Dart; renaming the messages' four (`NoteView`, …) changes
  the generated Dart and every screen that names them.
- Who imports the four from the root — the core's own tests and the
  binding's examples are the likely callers.

**It runs alone if it changes a message name**: a rename regenerates
the bindings and touches every Dart file naming the type, which
collides with any unit in flight in `mobile/`.

# Goal

No bare name in `keepclone-core`'s public surface names two different
types, and the toolbox's collision row proves it.

# Acceptance Criteria

- The toolbox's collision row, run after the change, prints nothing,
  and its output before the change is recorded in the log.
- `Note`, `Line`, `Heading` and `Mark` each name one type across what
  the generator scans.
- `bindings.md`'s list of names moved off the root says where these
  four went, if they moved.
- `cd core && cargo clippy --all-targets -- -D warnings` and
  `cargo test` clean; if Dart changed, `cd mobile && fvm flutter
  analyze` clean and `fvm flutter test` green.

# Evidence

- `F122`'s preparation — where the doubled four were noticed
- `core/crates/keepclone-core/src/lib.rs:64-71`
- `core/crates/keepclone-core/src/application/messages.rs:423,1180,1196,1232`
- `core/doc/architecture/bindings.md:222-262`
- `doc/toolbox.md:531-554`
- `F110`'s `40-log.md` — path B and the rule it set
