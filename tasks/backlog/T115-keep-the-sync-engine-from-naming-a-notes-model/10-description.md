# Keep the sync engine from naming a note's model

# Abstract

The core's sync crate asks "is this a note?" in six files and opens a
note's document in three (its picture addresses, its index entry, its
copy), and matches the labels and devices records by name in a
seventh. That is the knowledge of other domains the old client's rule
(ADR-0023) kept out of sync, and it grows unchecked. Decided in
`RFC002` (option A with the engineering fold): the class questions
move onto `RecordType` in one place, the note reads go behind
functions of the document crate, and ADR-0023 is revised in the same
commit to say the core has one engine over two record classes. No
behaviour changes; a developer reading sync then finds no model in it.

# Context

`RFC002`, accepted 2026-10-09. The maintainer's words: the old rule
was "to prevent scope creep. the sync scope started to know details
about other domains (slices)"; in the core "the sync scope should not
know too much about the actual models in the domains". They left the
shape to the reviewers and trusted the engineering perspective, which
the other three accepted with conditions (under `# Reviews` and the
lead's notes in the RFC).

The sites, at main f9a6ec26, `core/crates/keepclone-sync/src`:

```yaml
class_questions (record_type == RecordType::Note.wire_name()):
  apply.rs:        compact_due only for notes
  store.rs:        await_reread, an absence is no delete for a singleton
  fork.rs:         only notes fork when deleted elsewhere
  checked.rs:      is this a live note
  blobs.rs:        only notes name pictures
  header.rs:       the enum and its wire names (stays)
note_reads (the document crate's Note opened in sync):
  note_index.rs:   the whole Note into the side table
  blobs.rs:        the note's picture addresses
  fork.rs:         the copy note is built here
by_name:
  account_records.rs:230: Labels and Devices matched to settings pointers
```

The fold, as the engineering review put it: a single place in sync
answers the class questions, as methods on `RecordType` (`is_many`,
`absence_is_delete`, `forks`, `names_pictures`); the note reads go
behind functions of the document crate (picture addresses, index
entry, copy), so sync never opens a `Note` itself. Engine policy
(whether an absence is a delete, how a fork copies) stays in sync;
the document crate answers only what a document contains. Option D of
the RFC (one trait the kinds implement) waits until a third class of
record exists; option B (a crate per domain) was rejected because the
models already live in the document crate.

The v2.1 placement is the maintainer's explicit word of 2026-10-09
("shall be placed in v2.1 together with the doc pass (one commit, same
reason why)"), against the RFC's own reason that v2.1 is closed to
work that is not hardening.

# Goal

A reader of the sync crate finds the class questions in one place and
no note model anywhere; ADR-0023 says what the core does; nothing a
test observes changes.

# Acceptance Criteria

- No `Note` field, no `Note` type and no kind string ("note",
  "labels", "devices", "settings") appears in `keepclone-sync` outside
  `header.rs`'s `RecordType`; a toolbox row names the grep, and the
  grep can fail.
- The class questions are methods on `RecordType`, each with a one-line
  reason; the six sites call them.
- The three note reads call functions of `keepclone-document`; the
  labels and devices match in `account_records.rs` goes through
  `RecordType` too.
- Every existing core test passes with no assertion changed; a test
  edit in the diff is a review finding. `cargo clippy --all-targets --
  -D warnings` clean; `cairn arch check` clean.
- ADR-0023 gains a revision, authorised by `RFC002`, in the same commit:
  the core has one engine over two record classes (notes, and the
  singleton account records), no gateway and no per-domain handler;
  it replaces the 2026-09-16 revision's claim that the seam holds
  unchanged in the core, and names this task's gate as what keeps a
  model out of sync. `records.md` and `core/doc/slices/sync/sync.md`
  follow.
- `D030` is not this task: it drops ADR-0013's clause on its own.

# Evidence

- `RFC002` (`roady rfc show RFC002`): the question, four agent reviews,
  the engineering view on the fold, the maintainer's verdict.
- `core/doc/slices/README.md`: slices are crates; `cairn arch check`
  reads manifests only, which is why the gate is a grep.
