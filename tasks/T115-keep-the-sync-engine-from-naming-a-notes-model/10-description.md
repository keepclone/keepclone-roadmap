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

The sites, at main c26b89cd (f9a6ec26 plus D030's ADR-0013 edit; no
code between them), `core/crates/keepclone-sync/src`, test modules
left out. The full list with line numbers is in `30-plan.md`:

```yaml
class_questions (a type compared with RecordType::Note):
  apply.rs:        three: a note never cuts (behind-checkpoint hold);
                   a note forks where an account record rebuilds;
                   compact_due only for notes
  store.rs:        await_reread, an absence is no delete for a singleton
  fork.rs:         three: only notes fork when deleted elsewhere; the
                   held answer and the copy's row name the note type
  checked.rs:      is this a live note
  blobs.rs:        only notes name pictures
  note_index.rs:   two SQL statements filter on the string 'note'
  header.rs:       the enum and its wire names (stays)
note_reads (a note's registers and attachments read or written in sync):
  note_index.rs:   the picture addresses of a document and of a Note
  fork.rs:         the copy's addresses, its trash check, its marks
                   (forked_from, copy_cause, rank), the rank above
                   every note, and its pictures written again in order
by_name:
  account_records.rs: Labels and Devices matched to settings pointers
                   (and republished by name); the merge picks the
                   labels or devices view by name
```

Decided in preparation (defaults the maintainer may veto, `30-plan.md`
"Open to veto"): the reads sync hands the facade —
`CheckedWrite::note`, `note_meta`, `notes` and `HeldNote` — keep the
document crate's `Note`, `MetaKey` and `MetaValue` in their signatures,
because the sync crate's own tests call them and no test may change;
sync passes those values through and reads nothing in them. A record's
`updated_at` is a property every document has, not a note field.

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

- Outside `header.rs` and its test modules, `keepclone-sync`'s source
  names no kind as a string ("note", "labels", "devices", "settings",
  in Rust or in SQL), reads or writes no note register or attachment,
  and compares no record's type with a named kind; only the
  type-to-document mapping in `records.rs` and `engine.rs` names a
  `RecordType` variant (an `Edited` variant, which types an edit by
  its document, is named where that edit is handed in). The facade's pass-through reads keep their
  signatures (Context). A toolbox row names the grep, and the grep can
  fail.
- The class questions are methods on `RecordType`, each with a one-line
  reason; every class-question site in the inventory calls them.
- The note reads and writes call functions of `keepclone-document`;
  both labels-and-devices matches in `account_records.rs` go through
  `RecordType` and the type-to-document mapping too.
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
