# Clear the small faults the core's reviews listed

# Abstract

Reviews of the core left lists of small faults: doc lines that tell
history or describe behaviour the code does not have, code shaped in a
misleading way, a few lines over 80 columns. One changes behaviour: a
status read in the exact millisecond a 24-hour or 7-day window ends is
not told when it turns stale or stuck, so the sync status stays calm
until something else makes the app ask again. Re-checked at
`b2d52235`, eight entries are already fixed and one belongs to another
task. This pass clears the rest.

# Context

Every entry was re-read against the tree at `b2d52235` (2026-10-09).
The list was filed from the reviews of `F106`, `F107`, `F108`, `T026`
and `F109`, and the preparations or reviews of `B078`, `B100`, `B116`
and `B117`. Line numbers are those of `b2d52235`.

## Still there: fix

```yaml
docs and comments that are wrong:
  S1  core/doc/architecture.md:55-58 — in the CD diagram the mobile/
      package path pushes "undo; an account record as a map" two columns
      right of the column above it
  S5  core/crates/keepclone-core/src/application/name_order.rs:50-52 —
      says the table maps ß to a single s; the Rust table maps it to "ss"
      (:88)
  S6  core/doc/architecture/application-api.md:657 — "for each open
      view, in id order"; the key is the String "view-N", so view-10
      comes before view-2
  S13 core/doc/architecture.md:71 — the attachments row still names
      "the `Image` port", which no longer exists
  S19 application-api.md:2827-2832 — says Start re-reads the three
      entries; with an account open, settle() (session.rs:272-275)
      reads nothing
  S20 core/crates/keepclone-core/tests/live_session.rs:4-9 — says
      nothing here names a crate but keepclone-core; #[tokio::test]
      (:103, :210) names tokio
  S21 core/crates/keepclone-core/src/application.rs:4-32 — the module
      doc lists the modules and leaves out session, lifecycle, view_log
  S22 core/doc/architecture/account.md:335-344 — the paragraph on
      Session's default ports sits under a trap bound to enrolment.rs
      and api.rs, so `cairn context` on session.rs does not hand it out
  S23 application-api.md:1337 — "The four ports"; ADR-0038 has three
  S24 application-api.md:1294 — "five seconds after the last pass" does
      not say a pass is stamped when it is sent, so a pass the person
      asked for moves the next automatic one five seconds out; only the
      doc comment at application/sync.rs:35-37 says so
  S27 application/messages.rs:1403 — Status::is_offline "Derived from
      the pass" leaves out the transfer pass, which feeds it since B100.
      The comment is copied into the generated Dart
history narration (nothing has shipped):
  S11 core/crates/keepclone-sync/src/pass.rs:64-65 — "used to go out
      only when the note closed. A pass now brings…"
  S12 core/crates/keepclone-sync/src/engine.rs:860-864 — the doc on
      seal_open_records: "was the one thing no pass could reach",
      "ever brought it back"
  S18 core/crates/keepclone-core/tests/session.rs:1463 — "the one place
      a whole command used to be formatted"
code shapes:
  S7  core/bindings/flutter/src/android.rs:45 — the JNI second parameter
      is typed JClass; MainActivity.kt:17 declares an instance method,
      so a JObject arrives
  S8  application/messages.rs:1166 — Card derives Default and nothing
      constructs one; the generated Dart carries a Card.default_() for it
  S9  application/preview.rs:104-107 — checklist_preview keeps walking
      the items after the preview is full
  S10 core/crates/keepclone-core/src/account/notes.rs:1328-1331 —
      apply_to_note's open-session branch writes even when the edit
      changed nothing; the stored branch (:1335) does not
  S14 application/editor.rs:814 — the `_ => NoteOperation::CaretMoved`
      catch-all, so a new operation compiles into a caret move
  S15 application/editor.rs:977-983 — bytes_reply maps through
      editor_failure(error, ""), so a NoSuchNote there would carry an
      empty note_id
  S16 the LineHeading -> Heading conversion is written twice:
      application/preview.rs:169 and application/editor.rs:913
  S17 core/crates/keepclone-core/src/image.rs:31 — ImageUnreadable is
      exported (lib.rs:119) and nothing constructs or names it
  S26 core/crates/keepclone-core/tests/application_rows.rs:95 —
      type_body_through sets pinned and types no body
  S28 core/crates/keepclone-sync/src/records.rs:119 — rebuild_on_cut
      compares two versions by their encoded bytes; equal versions can
      encode differently, which is why keepclone_document::same_version
      exists
behavioural:
  S25 application/status.rs:168-169 with :408 — is_stale is
      `now - since > 24h` (:59), but ahead() drops a boundary equal to
      now, so a status read at exactly since + 24h (or + 7 days) gets no
      next_status_change_at for it, and the status does not turn stale
      until something else makes the shell ask
style:
  S2  mobile/android/app/build.gradle.kts — lines 6, 41, 43, 45, 46, 47
      run over 80 columns
  S3  mobile/doc/architecture.md:21 — links ../doc/slices/README.md
      where slices/README.md is the same file
  S4  mobile/.metadata:30 — lists ios/Runner.xcodeproj/project.pbxproj;
      the tree has no ios/
```

Found in preparation, same kind, in files this task already edits:

```yaml
  X1  application-api.md:1339-1340 — "the shape F108 removed for
      `Image`"
  X2  core/doc/architecture/storage.md:160 — "than the 14 ms every
      keystroke used to pay"
  X3  application/sync.rs:35-36 — "as the Dart tick stamped its own
      start"
  X4  core/doc/architecture.md:31-32 — "Notes through the engine, the
      browser's HTTP adapter and the shells arrive with the tasks that
      follow"; notes sync through the engine and the Android shell exists
  X5  mobile/android/settings.gradle.kts:7 — 89 columns
```

## Still there: stays, with a reason

```yaml
  A1  a pinned note in the trash carries pinned: true on its card while
      pinned_count is 0 — the card carries the note's own flags, as a
      pinned archived note's card does in a label view; sections come
      from the counts, and the shell reads card.pinned only to pick Pin
      or Unpin in a selection bar the trash does not offer
      (mobile/lib/notes/list/selection.dart:96)
  A2  application/editor.rs:55 next_anchor is u32, application.rs:132
      next_view is u64 — an anchor id crosses the wire as a u32
      (Failure::NoSuchAnchor); a view number only names a String
  A3  core/crates/keepclone-core/src/secret.rs:20 SecretString derives a
      PartialEq that is not constant-time — Command derives PartialEq
      and carries SecretStrings, and nothing checks a secret by
      comparing it
  A4  application/sync.rs:405-416 restate() returns nothing when the
      ledger will not read — documented there; the core has no log, and
      the next command that reads the account fails where it can be
      answered
  A5  refused() is written in application/editor.rs:969 and
      application/notes.rs:168 — they map different errors: the
      editor's adds NoteNotOpen, out-of-bounds and the picture refusals
  A6  core/crates/keepclone-core/src/account.rs:248-254
      Account::delete_record takes any record id, the settings record's
      included — nothing in src/ calls it any more (delete_forever goes
      through notes.rs:895); only tests do, all on notes
```

## Already fixed: dropped

```yaml
  CLAUDE.md:25 over 80 columns          F117 (e4a32cf2)
  mobile/CLAUDE.md logging, themeMode   T078 (5a3a02b5), F121 (9890705f)
  not_a_write formats a whole Command   T026 (ac445e24); variant name
                                        only, tests/session.rs:1488
  a note past the trash window in a     B183 (f350cebc);
    view, untested                      tests/application.rs:1767
  take_changed_open_notes says          U016 (63da9fb5)
    NoSuchNote
  is_image written twice                F125 (e9f2ba17)
  account.md "used to say … now does"   F131/B060 (9cb4bf56)
  transfer and lifecycle raise no       F125 (e9f2ba17), B086 (8b7b5c68);
    NoteChanged                         tests/application_sync.rs:1733-
                                        1790, 2404-2439
```

## Not this task

- A signed-out account's remedy reads `SyncNow`
  (`application/status.rs:362-385`: `remedy_of` never sees the account
  state). The status says so only in the window before the session
  drops to `NoAccount`, and that window is `T035`'s. Which remedy it
  shows there is decided with `T035`.

Decided: the open question of whether the behavioural entries belong
here. Two are already fixed (the retention window, `NoteChanged`), the
trash card's `pinned` stays as the note's own flag (A1), and the
stale-boundary fault found on re-reading (S25) is small enough to fix
here with its test.

Decided: the two entries that change the generated Dart (S8, S27) are
done here, so this task regenerates the Flutter binding and runs after
`T030`, which regenerates it too.

# Goal

Every entry in "Still there: fix" is fixed, and every entry in "Still
there: stays" has its one-line reason in the result. The tree carries
no doc that contradicts the code it describes on those lines.

# Acceptance Criteria

- Each S and X entry is fixed; each A entry is named in the result with
  its reason, and A1, A3 and A6 have that reason written where a reader
  of the code meets it.
- A status read at exactly 24 hours (and exactly 7 days) after the last
  pull names the next instant its answer changes, and the status turns
  stale and stuck after those instants without any other event.
- A trashed pinned note's card says `pinned: true` while the trash's
  `pinned_count` is 0, and the API page says why.
- A refusal of `AttachmentBytes` never carries an empty `note_id`.
- An editor operation added later cannot compile into a caret move.
- No version is compared by its encoded bytes in `core/crates/*/src`.
- No line the change adds narrates a mechanism that was removed or
  changed: no "used to", "now does" or "no longer" in it.
- The Flutter binding is regenerated, and a second run of the generator
  changes nothing.
- The product checks for core and mobile are clean.

# Evidence

- `F106`, `F107`, `F108`, `T026`, `F109` — `50-result.md` (and
  `40-log.md` where kept): where each original entry came from
- `B116`'s `30-plan.md`, Risks — `Account::delete_record`
- `B117`'s `50-result.md`, Findings — comparing versions by bytes
- `B119`'s review (2026-09-25) — the `take_changed_open_notes` comment
- `ADR-0032` §2 — "blocked, past 24 hours", "past 7 days": what
  `is_stale` and `is_stuck` encode
- `ADR-0038` — three ports
- `doc/toolbox.md`, the `flutter_rust_bridge_codegen generate` row
