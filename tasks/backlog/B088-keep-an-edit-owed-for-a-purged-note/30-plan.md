# Plan — B088

## Analysis

Read at `d02135f`.

- `apply.rs:85-98` — a pulled tombstone: `merge_deleted_into_adopted`
  (account records), `blobs::queue_deletes_of_note`, then
  `store::forget_record`, in the page's transaction. **This is the
  seam**: between reading the record (`:86`) and the picture deletes
  (`:95`), the stored document still holds every edit this device made.
- `store.rs:271-286` `forget_record` deletes the record row, its outbox
  and quarantine rows, and a notice whose `copy_id` is the record. Two
  callers: `apply.rs:96` (a tombstone arriving) and `pass.rs:230` (this
  device's own delete-forever, once the server has it).
- `pass.rs:112-121` — pull (4) runs before seal (8), so an edit typed
  since the last seal is only `due_at` on the record when the tombstone
  arrives. The editor's writes merge into `sync_records.document`
  (`merge_edit`, `sync.md` "An open record's document is kept decoded"),
  so the stored document is the whole of what this device has.
- `fork.rs:52-57` — "owed" is `due_at.is_some()` or outbox rows.
  `keep_as_copy` (`:79-117`) builds the copy from `from_local` (history
  included), marks `forked_from` and `copy_cause`, ranks it first, saves
  it due now, writes a `sync_notices` row. `reseal_shared_pictures`
  (`:144-182`) reads which addresses to seal again from the reset note,
  which a purge does not have.
- `rows.rs:144-154` maps the notice's cause string to `NoticeCause`; an
  unknown string drops the notice from every list.
  `messages.rs:1313-1318` has one variant, `Horizon`; the Dart side is an
  enum (`NoticeCause.horizon`) no shell code switches on.
- `mobile/lib/sync/copy_words.dart`: `copyNoticeSentence`,
  `copyReviewLead` and `copySubheading` all say the device was away too
  long. The review already copes with a missing note: `NoSuchNote` shows
  the copy alone with `copyAloneExplanation`, which is true here.
- `account/notes.rs:455-463` closes an open session whose note is gone
  and marks it changed; the editor then reads `NoSuchNote`. Unchanged.
- The old client (`sync_engine.dart:416-477`) forgot the record on an
  ordinary pull, like the core, and made a `deleted_elsewhere` copy only
  on the rejoin re-read.
- The purging device already queued the deletes of every picture its
  note named (ADR-0014 §5), so a copy that kept those addresses would
  lose them on the account (`tests/attachments.rs:459`: an upload the
  account answers "deleted" is not retried).

## Implementation Strategy

Copy on arrival, in `apply_pulled`, before the picture deletes and the
forget, in the page's transaction: the same place and the same
transaction as the horizon fork.

```text
SD  a tombstone for a note this device owes an edit of

 pull page ── tombstone ─▶ apply_pulled
   record held here, a note, not tombstoned here
   owes an edit (due_at or outbox rows)?  and not in this device's trash?
     yes ─▶ fork::deleted_elsewhere
              copy = the note's state alone (export_checkpoint →
                     from_checkpoint), every picture sealed again,
                     forked_from = the note, copy_cause =
                     deleted_elsewhere, ranked first, a new id, due now
              a row in sync_notices, cause deleted_elsewhere
   queue_deletes_of_note(note)       the copy names none of its addresses
   forget_record(note)
 seal ─▶ the copy's first row is a checkpoint ─▶ push
 Application ─▶ NoticeRaised { cause: DeletedElsewhere }
```

`keep_as_copy` takes the cause and the document to copy instead of
choosing them; `reseal_shared_pictures` takes the addresses to seal
again instead of the reset note (horizon: what the reset names; purge:
every address the copy names). Horizon behaviour is unchanged.

Rejected on the way:

- **Defer the tombstone past the seal** (the old client's rejoin shape):
  a tombstone would live outside the page's transaction across steps
  5-8, the seal would export a row for a record about to be forgotten,
  and nothing would be gained — the stored document already holds the
  unsealed edit.
- **Drop, with a notice only**: contradicts ADR-0013 r4.
- **Reuse `NoticeCause::Horizon`**: every sentence it drives says the
  device was away too long, which is false here.
- **Seal again only the pictures the purged note shared**: this device
  cannot tell which addresses the account held under the note; sealing
  every one again is correct for all of them.

## Open to veto (defaults taken; the maintainer confirms at `ready`)

| # | Question | Default | Alternative |
| --- | --- | --- | --- |
| 1 | **A note this device holds in its trash** (needs the maintainer: it widens ADR-0013's user-owned rule) | **A**: no copy. The trash is read-only, so what it owes is the trashing and edits from before it; the person here put the note in the trash or saw it there, and the account agrees. One `trashed_at` read. Cost: an edit typed here, then a trashing pulled from elsewhere, then a failed push, then a delete forever before the next push, is dropped (all four in a row) | **B**: no copy only when the owed change is the trashing alone, otherwise a live copy. Needs a new document query ("what changed since `delivered_version`, apart from `trashed_at`"), and brings back as a copy a note the person trashed here after editing it |
| 2 | The copy's history | The note's state alone, no history: ADR-0013 says the server-side history "is what the user asked to delete". Existing API (`export_checkpoint` then `from_checkpoint`) | History included, as the horizon copy (`keep_as_copy` as it is); the purged history returns to the account under the copy |
| 3 | The cause | `NoticeCause::DeletedElsewhere`, unit variant; the stored string and `copy_cause` are `deleted_elsewhere`, the old client's wire name | — |
| 4 | Shell half | In this task, a phase after the core: three sentences in `copy_words.dart` chosen by cause | A follow-up shell task; the notice would show horizon wording until it lands |
| 5 | Shell wording | Banner: "A note you had changed here was deleted on another device, so your changes were kept as a new note." Lead: "This note was deleted for good on another device while this device still had changes that had not been sent. They were kept as a new note rather than thrown away." Subheading: "What this device had" | The old client's `note_copy_text.dart` sentences, which say "signed out" |
| 6 | Pictures | Every picture the copy names sealed again; one with no bytes or no key here left off (D020) | — |
| 7 | ADR-0013 | A dated revision: the core copies on a tombstone; rule 1 as chosen; the copy starts with no history. `built` stays as it is (the rejoin half is still unbuilt in the core, `sync-loop.md`) | — |

## Files to Modify

```yaml
core/crates/keepclone-sync/src/apply.rs:     the tombstone arm calls the
                                             copy before :95
core/crates/keepclone-sync/src/fork.rs:      deleted_elsewhere(); the
                                             cause constant;
                                             keep_as_copy and
                                             reseal_shared_pictures
                                             parameterised
core/crates/keepclone-sync/src/lib.rs:       export the cause constant
core/crates/keepclone-sync/tests/notes.rs:   the copy tests
core/crates/keepclone-sync/tests/attachments.rs: the picture test
core/crates/keepclone-core/src/application/messages.rs: the variant
core/crates/keepclone-core/src/application/rows.rs:     the mapping
core/crates/keepclone-core/tests/application_rows.rs:   the notice test
core/bindings/flutter/src/frb_generated.rs,
core/bindings/flutter/src/third_party/**,
mobile/packages/keepclone_core/lib/src/rust/**: regenerated, not edited
mobile/lib/sync/copy_words.dart:             sentences by cause
mobile/lib/sync/widgets/copy_notice_banner.dart: the banner's sentence
mobile/lib/sync/copy_review_screen.dart:     the lead and subheading
mobile/test/sync/copy_notice_test.dart:      both causes
core/doc/architecture/sync.md:     pass step 4; a section with a trap:
                                   block at forget_record
core/doc/architecture/application-api.md:  :1004-1010, both causes
doc/architecture/sync-loop.md:     the copy list names the second case
doc/architecture/deletion.md:      "Resurrection": the core copies on a
                                   tombstone; the rejoin half still not
doc/adr/0013-deletion-via-tombstone-and-purge.md:  revision, revised:
```

## Task Checklist

1. Baseline: the done gate before the first edit (the bindings line
   must print 0).
2. Core tests, seen red — claims:
   - a sealed owed edit survives a pulled tombstone as a copy with its
     text, `forked_from`, `copy_cause` `deleted_elsewhere`, ranked
     first, and a notice naming both ids;
   - the same for an unsealed (`due_at`) edit, and for text typed in a
     note an editor holds open (through `keepclone-core`'s account);
   - the purged note leaves no record, outbox or quarantine row, and no
     row is pushed under its id;
   - nothing owed: no copy, no notice (may already pass; keep it);
   - held in this device's trash: no copy, no notice (rule 1);
   - the copy's document holds no change from before the tombstone
     arrived (text deleted earlier is not in its history);
   - the copy's first pushed row is a checkpoint of its own record, and
     a second device reads the copy's text;
   - a picture the note named opens on the copy after the note's
     pictures are deleted; one with no bytes here is left off;
   - `Notices` lists it with `NoticeCause::DeletedElsewhere`.
3. `fork.rs`: parameterise `keep_as_copy` (cause, source document) and
   `reseal_shared_pictures` (addresses to seal again); add
   `deleted_elsewhere`. Horizon tests unchanged and green.
4. `apply.rs`: call it in the tombstone arm, before `:95`.
5. The variant, the mapping, regeneration; commit the generated files.
6. Shell: sentences by cause, tests for both causes.
7. Docs and the ADR revision (the list above); the trap names
   `store.rs`, `apply.rs` and `fork.rs`.
8. The done gate.

## Boundaries

- **`behind_horizon` and the horizon copy stay as they are**: its
  history, its reset, its pictures, its tests. ADR-0027's 2026-09-23
  revision rests on that copy holding its history.
- **`forget_record` keeps its meaning**; the copy is made by the caller
  in `apply.rs`. Its other caller, `pass.rs:230` (this device's own
  delete-forever), makes no copy: the person here asked for it.
- **Account records' tombstones are untouched**: labels, devices and
  settings go through `merge_deleted_into_adopted` and forget as today
  (`tests/convergence.rs` `a_tombstone_clears_the_records_outbox_...`).
- **One variant in `messages.rs`** and nothing else in the vocabulary:
  this task runs in the core slot alone for the regeneration
  (`core/doc/architecture/bindings.md`, "a change here lands alone").
- **No wire or backend change.** A delta pushed after the tombstone
  (the purge landing between this device's pull and push, or an exit
  flush without a pull) is not this task's; see Risks.
- **No rejoin reconciliation**: finding a purge by absence after a
  sign-out stays unbuilt (`sync-loop.md`, "A device that rejoins").
- **The copy review's outcomes stay two**; F127/F147 own a third.
- **`frontend/` is read-only.**
- **D020 (in progress) rewrites the picture table in `fork.rs`'s doc
  comment and the copy trap in `sync.md`**: start from a main that has
  it, and keep its wording.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
git diff --stat core/bindings/flutter mobile/packages     # note it, then
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
git diff --stat core/bindings/flutter mobile/packages     # the same again
cd mobile && fvm dart format .                            # 0 changed
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -n "DeletedElsewhere" core/crates/keepclone-core/src/application/messages.rs  # 1 line
grep -n "deleted_elsewhere" core/crates/keepclone-sync/src/fork.rs              # the constant
grep -n "deletedElsewhere" mobile/lib/sync/copy_words.dart                      # >= 1
cairn adr check                                           # no findings
cairn arch check                                          # no new finding
```

Every acceptance criterion maps to a test in step 2 or the shell tests.

## Risks

- **A delta pushed after the tombstone** is still lost, and leaves on
  the account a row for a deleted record that every other device
  imports into a blank note it cannot read. The server accepts a push
  for a tombstoned record. A refusal there would send this device back
  through this task's copy, which ADR-0027's 2026-08-21 revision
  declined only because the edit would then be dropped. A finding to
  file, not this task's.
- **Rule 1's cost** is named in the table; rule B needs a document
  query that does not exist today.
- **The copy is made inside the page's transaction**, with pictures
  opened and sealed again: a note with many pictures makes that
  transaction longer (`attachments.md` measures the horizon case).
- **An editor open on the purged note** is closed by the refresh
  (`NoSuchNote`); the person's text is in the copy, and the banner is
  what points to it. No jump to the copy is built.
