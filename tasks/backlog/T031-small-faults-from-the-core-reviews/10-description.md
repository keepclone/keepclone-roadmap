# Clear the small faults the core's reviews listed

# Abstract

Reviews of the core's application layer each left a list of small
faults: lines over 80 columns, a diagram out of line, comments and docs
that tell history or describe behaviour the code does not have, and code
shaped in a misleading way. One goes beyond tidiness: a failure message
is built from a whole command, and a command can carry note text, even
though today's commands do not reach it. Three change behaviour and each
needs a test, such as a pinned note in the trash still marked pinned.

# Context

None of these was worth holding a review for, and none is worth a task
of its own. Together they are one pass. Nothing here is behavioural
unless the entry says so.

```yaml
style and docs:
  CLAUDE.md:25 runs to 93 columns, against this repository's 80
  core/doc/architecture.md:44 — the diagram's columns no longer line up
    after the package path under mobile/ changed length
  mobile/android/app/build.gradle.kts — lines 6, 41, 43, 45, 46 and 47
    run over 80 columns
  mobile/doc/architecture.md:14 links ../doc/slices/README.md where
    slices/README.md, beside it, is what the row describes
  mobile/.metadata lists ios/Runner.xcodeproj/project.pbxproj in a tree
    that has no ios/ directory
  mobile/CLAUDE.md prescribes package:logging (line 123) and a themeMode
    following the device (line 153); the tree has neither yet
  core/crates/keepclone-core/src/application/name_order.rs:36 — the
    comment explaining why ß is expanded before the table describes the
    Dart table, not the Rust one beneath it
  core/doc/architecture/application-api.md:234 says views reproject "in
    id order"; the key is a String, so view-10 precedes view-2
mislabelled, harmless:
  core/bindings/flutter/src/android.rs:45 types the JNI second parameter
    as JClass on a method that is not static — JObject is what arrives
code shapes:
  Card derives Default and nothing constructs one
  checklist_preview continues rather than breaks after a truncation
  apply_to_note's open-session branch writes unconditionally
  Failure::Internal's not_a_write formats a Command into a String; a
    Command can carry note text, so it must stay ids-only
behavioural, small:
  a pinned note in the trash still carries pinned: true on its card
    while pinned_count is 0
  nothing fails if a trashed note past the retention window turns up in
    a view — it holds by construction, and construction is not a test
```

`Failure::Internal` is the one entry with a reason beyond tidiness:
`ADR-0001` is the property everything here rests on, and a failure
string that can carry note text is the wrong shape to leave standing
even when today's commands do not reach it.

The three reviews after those two left the same kind of list, so they
join this pass rather than start their own. They are checklist lines
because they are read one at a time.

## From F108's review

History narration, which nothing has shipped to justify:

- [ ] `core/crates/keepclone-sync/src/pass.rs:34` — "used to go out only
      when the note closed"
- [ ] `core/crates/keepclone-sync/src/engine.rs:405-409`, the doc
      comment on `seal_open_records` — "was the one thing no pass could
      reach" and "ever brought it back"

Docs and code shapes:

- [ ] `core/doc/architecture.md:71` still describes `attachments.md` as
      covering "the `Image` port", which `F108` removed
- [ ] `application-api.md` and the doc comment on
      `Account::take_changed_open_notes` say a read of a note the pass
      deleted answers `NoSuchNote`; the code answers `NoteNotOpen`.
      `B119`'s review (2026-09-25) re-read it at 26eabe0. The page is
      now right (`application-api.md:1700-1702`: a read or an edit
      answers `NoteNotOpen`, and the `OpenNote` a shell sends to
      recover answers `NoSuchNote`). The doc comment is still wrong
      (`core/crates/keepclone-core/src/account/notes.rs:525-530`,
      "answers [`AccountError::NoSuchNote`] to a read").
- [ ] `application/editor.rs:362` — the `_ => NoteOperation::CaretMoved`
      catch-all defeats exhaustiveness, so a new operation compiles into
      a caret move
- [ ] `application/editor.rs:188-192` — `attachment_bytes` maps through
      `editor_failure(error, "")`, so a `NoSuchNote` from there would
      carry an empty `note_id`
- [ ] `application/editor.rs:43` `next_anchor` is `u32` while
      `application.rs:108` `next_view` is `u64`
- [ ] `is_image` and the `LineHeading -> Heading` conversion are each
      written twice — `cards.rs`/`preview.rs` and
      `application/editor.rs:426`, `:432`
- [ ] `ImageUnreadable` is exported (`lib.rs:79`) and nothing
      constructs it

## From T026's review

History narration:

- [ ] `core/crates/keepclone-core/tests/session.rs` — "the one place a
      whole command used to be formatted"
- [ ] `core/doc/architecture/account.md` — "Nothing in the core used to
      say … and `Session` now does"

Docs and code shapes:

- [ ] `application-api.md` says `Start` re-reads the three entries; in
      the `Open` phase `settle()` reads nothing
- [ ] `tests/live_session.rs`'s header claims it names no crate but
      `keepclone-core`, while `#[tokio::test]` names tokio
- [ ] `application.rs`'s module doc lists the modules and leaves out
      `session` and `lifecycle`
- [ ] `SecretString` derives a `PartialEq` that is not constant-time;
      nothing compares with it today
- [ ] `account.md`'s wasm-default paragraph has no `trap:` block, so
      `cairn context` hands it to nobody

## From F109's review

- [ ] `application-api.md:569` says "The four ports" where `ADR-0038`
      now says three
- [ ] the difference from Dart's `Timer.periodic` — a user-requested
      pass moves the next automatic one out by five seconds — is in a
      doc comment and not on the API page
- [ ] `application/status.rs:350` — `ahead()` uses `>`, so a status read
      at exactly `since + 24h` schedules no re-ask for that boundary
- [ ] `tests/application_rows.rs:95` — `type_body_through` sets `pinned`
      and types no body
- [ ] `restate()` swallows a failed ledger read; it is documented, and
      it is the one silent failure on the path
- [ ] behavioural, small: `transfer()` and `shell_lifecycle()` do not
      call `changed_notes()`, so a downloaded picture or an exit seal
      raises no `NoteChanged` for an open editor
- [ ] a signed-out account's remedy reads `SyncNow`

## From B078's preparation (2026-09-23)

- [ ] `refused()` is written twice, in
      `core/crates/keepclone-core/src/application/editor.rs` and
      `application/notes.rs`; one is enough.

## From B100's review (2026-09-24)

- [ ] `core/crates/keepclone-core/src/application/messages.rs:1153`,
      the doc comment on `Status::is_offline` — "Derived from the
      pass…" — leaves out the transfer pass, which feeds it since
      `B100`. The comment is copied into the generated Dart, so the fix
      regenerates the bindings: it rides whichever runs-alone message
      change comes first (`B088`, `B107`), and is ticked here if that
      task carries it.

## From B116's preparation (2026-09-24)

- [ ] `core/crates/keepclone-core/src/account.rs:263-269`
      `Account::delete_record` takes any record id, the settings
      record's included - and that id is derived
      (`account.rs:181` `settings_id`), so a deleted settings record
      could never be written again while its tombstone lives (after
      `B116`, every push of it is refused). Only a test deletes the
      settings record (`tests/live_sync.rs:157-158`); the other
      callers delete notes (`tests/application.rs:1209` and the rest),
      and the
      application's one caller, `delete_forever`
      (`application/notes.rs:159-170`), reads the id as a note first.
      Narrow it to notes, or say in its doc why it stays open. Low;
      `B116`'s plan names it as a risk it bounds, not fixes.

## From B117's review (2026-09-25)

- [ ] `core/crates/keepclone-sync/src/records.rs:107-109`
      `rebuild_on_cut` compares two versions by their encoded bytes
      (`SyncSurface::version(&record) != at_cut`). A version's encoding
      follows the order its peers arrived in, so equal versions can
      encode differently; `B117` added
      `keepclone_document::same_version`
      (`keepclone-document/src/loro/version.rs:35`) for that reason.
      Here the document is the same before and after the replay, so
      the review judged it harmless: a false "wrote" would only owe a
      cut that was not needed. Use `same_version` there anyway, for
      consistency, so no byte comparison of versions is left in `src/`.

## Open question

Whether the three behavioural entries belong in this pass or want tasks
of their own once someone has looked at them. The trash card's `pinned`
flag in particular may be a projection decision rather than a slip, and
the missing `NoteChanged` after a transfer is a rule about what an open
editor is told rather than a nit.

# Goal

The list is empty: each entry is either fixed, or has a written reason
why it stands.

# Acceptance Criteria

- Every entry above is either fixed or answered in one line saying why
  it stays; none is left silently.
- The three behavioural entries each gain a test that fails without the
  fix — the trash card's `pinned` flag, a trashed note past the
  retention window appearing in a view, and a `NoteChanged` an open
  editor is not sent after a transfer or an exit seal.
- `not_a_write` formats ids only, with a test that a command carrying
  note text cannot put that text into a failure string.
- No comment or doc line left in the tree narrates a mechanism that was
  removed or changed; a grep of the diff finds no "used to", "now does"
  or "no longer".
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` is clean.

# Evidence

- `F106`'s `50-result.md` and `40-log.md` — the build-chain review
- `F107`'s `50-result.md` — the application API review
- `F108`'s `50-result.md` and `40-log.md` — the editor session and the
  open-note seal
- `T026`'s `50-result.md` and `40-log.md` — the account's lifecycle
- `F109`'s `50-result.md` — sync, status, settings, labels, devices
- `core/doc/architecture/application-api.md` — the page the "in id
  order" claim and the projection shapes are on
- `mobile/doc/architecture/android-build.md` — the page the Gradle file
  is documented on
- `ADR-0001` — why the failure string must stay ids-only
- `B116`'s `30-plan.md`, Risks ("A tombstone this device already
  pulled") — the settings record through `Account::delete_record`
- `B117`'s `50-result.md`, Findings ("Comparing versions by their
  encoded bytes is a general trap") — `rebuild_on_cut`
- `B119`'s review (2026-09-25) — the `take_changed_open_notes` doc
  comment, re-read at 26eabe0
