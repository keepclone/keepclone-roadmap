# Result

## Commit

Committed on `fix/T031-small-faults-from-the-core-reviews` from
`ce56ee9c`, no push, under the lead's permission:

```yaml
e32d610e: doc(core): make the core's docs say what the code does
796af02d: fix(sync): turn the status stale at the instant the schedule names
708a804f: fix(core): drop Card's unused default and say what feeds is_offline   # Closes T031
```

Steps the lead's brief took over from `task-execute`:

- status changes: the lead ran `roady task start`; no `roady task`
  status command was run here and nothing was committed in the store
  (the lead commits this file and `40-log.md`)
- the commit: made here, in three groups, instead of proposed
- escalation: to the lead, in the report

## Summary

One behaviour change: `is_stale` and `is_stuck` are now inclusive
(`>=`), so a status read at exactly `since + 24 h` / `+ 7 days`, the
instant the schedule named, is stale / stuck. `ahead()` stays strict.
Everything else is docs, comments and code shapes with no change a
shell can see, plus one message change in the Dart binding (Card's
unused `default_()` is gone, `isOffline`'s comment names both passes).

Where to look: `application/status.rs`, `application/editor.rs`
(exhaustive arm, `bytes_reply`), `keepclone-sync/src/records.rs`,
`account/notes.rs` (`apply_to_note`), and the regenerated binding.

## Acceptance Criteria

**Each S and X entry is fixed; each A entry is named here with its
reason; A1, A3, A6 carry it where a reader of the code meets it.**

| Item | Done | Where |
| --- | --- | --- |
| S1 | done | `core/doc/architecture.md` CD: "undo; …" back under its column |
| S2 | done | `app/build.gradle.kts` lines 6, 41, 43, 45-47 rewrapped; awk finds no `.kt`/`.kts` line over 80 |
| S3 | done | `mobile/doc/architecture.md:21` links `slices/README.md` |
| S4 | done | `mobile/.metadata`: the `ios/` line removed |
| S5 | done | `name_order.rs`: the table maps `ß` to `ss` |
| S6 | done | API page: views in the order of their id as a string |
| S7 | done | `android.rs`: second parameter `JObject` (the activity); doc says why |
| S8 | done | `Card` derives no `Default`; regenerated |
| S9 | done | `checklist_preview` breaks when full; new test |
| S10 | done | `apply_to_note` writes an open note only when `changed` |
| S11 | done | `pass.rs` step 7 |
| S12 | done | `engine.rs` `seal_open_records` (T032's paragraph on `now` kept) |
| S13 | done | `core/doc/architecture.md` attachments row |
| S14 | done | `checklist_or_title` names the twelve variants `editing_of` answers |
| S15 | done | `bytes_reply` maps through `picture_failure` |
| S16 | done | one `pub(super) heading_of` in `preview.rs` |
| S17 | done | `ImageUnreadable` and its export removed |
| S18 | done | `tests/session.rs` helper doc |
| S19 | done | API page: `Start` reads nothing with an account open |
| S20 | done | `live_session.rs` header names `tokio` |
| S21 | done | `application.rs` module list: session, view_log, lifecycle |
| S22 | done | `account.md`: own heading and a trap binding `application/session.rs` |
| S23 | done | API page: three ports |
| S24 | done | API page `next_pass_at`, and `sync.rs`'s field doc (X3) |
| S25 | done | `status.rs` `>=`; boundary test |
| S26 | done | `type_body_through` -> `pin_through` |
| S27 | done | `is_offline` doc names both passes; regenerated |
| S28 | done | `rebuild_on_cut` compares with `same_version` |
| X1 | done | API page: no "the shape F108 removed" |
| X2 | done | `storage.md:160` |
| X3 | done | `sync.rs` `last_pass_at` doc |
| X4 | done | `core/doc/architecture.md` intro |
| X5 | done | `settings.gradle.kts:7` |

The A entries, each staying, with its reason:

- **A1** the trashed pinned card says `pinned: true`: the card carries
  the note's own flags; sections come from the counts; a restore brings
  the flag back. Written on the API page beside `pinned_count`, at
  `card_of` (`application/cards.rs`) and in
  `the_pinned_notes_lead_every_view_but_the_trash`.
- **A2** `next_anchor` u32, `next_view` u64: an anchor id crosses the
  wire as a u32; a view number only builds a string.
- **A3** `SecretString`'s derived `PartialEq`: there because `Command`
  derives it for tests; nothing compares a secret. Written on the type
  in `secret.rs`.
- **A4** `restate()` drops a failed ledger read: the core has no log,
  and the next command that reads the account answers the fault.
- **A5** two `refused()`: they map different errors.
- **A6** `Account::delete_record` takes any record id: no application
  path calls it; an account record deleted there keeps a tombstone
  that refuses later writes (`SyncError::RecordDeleted`). Written on
  the method in `account.rs`.

Dropped as already fixed (as `10-description.md` lists): `CLAUDE.md:25`
(F117); `mobile/CLAUDE.md` logging and themeMode (T078, F121);
`not_a_write` (T026); the trash window in a view (B183);
`take_changed_open_notes` (U016); `is_image` (F125); the `account.md`
narration (F131/B060); `NoteChanged` after a transfer or flush (F125,
B086). Not this task: the signed-out remedy (T035).

**A status read at exactly 24 h / 7 days names the next instant and
turns stale and stuck there.**
`the_status_has_moved_at_the_instant_the_schedule_named`
(`tests/application_sync.rs`) reads the schedule, moves the clock to
the named instant, and reads the status there. Green on the branch. With
`status.rs` put back to `>` it fails:
`panicked at crates/keepclone-core/tests/application_sync.rs:702:5:
assertion failed: stale.is_stale`.
`the_schedule_names_the_next_boundary_the_status_crosses` and the
loudness tests stay green.

**A trashed pinned note's card says `pinned: true` while the trash's
`pinned_count` is 0, and the API page says why.** The extended test
asserts both. It pins the behaviour the base already has; it fails if
`card_of` ever clears the flag for the trash.

**A refusal of `AttachmentBytes` never carries an empty `note_id`.** At
the type: `bytes_reply` -> `picture_failure` -> `refusal()`, and no arm
of either builds a failure with a `note_id`. `git grep -n
'editor_failure(error, "")'` finds `editor.rs:991` on `ce56ee9c` and
nothing on the branch.

**An editor operation added later cannot compile into a caret move.**
`git grep '_ => NoteOperation::CaretMoved'` finds `editor.rs:824` on
`ce56ee9c` and nothing on the branch. The arm now names its variants:
a new one goes through `editing_of`'s `other =>` into
`checklist_or_title`, whose match is then not exhaustive (E0004).

**No version is compared by its encoded bytes in
`core/crates/*/src`.** `git grep -nF '!= at_cut' -- core/crates` finds
`records.rs:119` on `ce56ee9c`, nothing on the branch; the other
version comparison (`engine.rs:1169`) already used `same_version`.
The sync crate's rebuild and cut tests stay green.

**No added line narrates a removed mechanism.** `git diff
ce56ee9c..HEAD -U0 | grep '^+' | grep -ciE 'used to|now does|no
longer'` answers 0.

**The binding is regenerated, and a second run changes nothing.** The
md5 of `frb_generated.rs` and `lib/src/rust/**` after the first run and
after a second run are identical. The `randomly pick one` row prints
nothing. `mobile/.fvmrc` is unchanged.

**The product checks for core and mobile are clean.** See Tests.

## Changes

```yaml
core/crates/keepclone-core/src/application/status.rs: stale/stuck inclusive
core/crates/keepclone-core/src/application/editor.rs:
  exhaustive checklist_or_title; bytes_reply via picture_failure;
  imports heading_of
core/crates/keepclone-core/src/application/preview.rs:
  break when full; heading_of pub(super), documented
core/crates/keepclone-core/src/application/messages.rs:
  Card without Default; is_offline doc
core/crates/keepclone-core/src/account/notes.rs: open-session write only when changed
core/crates/keepclone-core/src/image.rs, lib.rs: ImageUnreadable removed
core/crates/keepclone-sync/src/records.rs: same_version
core/bindings/flutter/src/android.rs: JObject activity; doc
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**:
  regenerated; Card.default_() gone, isOffline doc, content hash and
  function ids moved
comments only: application.rs, application/{name_order,sync,cards}.rs,
  account.rs, secret.rs, keepclone-sync/src/{pass,engine}.rs,
  tests/{session,live_session}.rs
tests: application.rs (trash card flag; checklist truncation),
  application_sync.rs (boundary), application_rows.rs (rename)
docs: core/doc/architecture.md, architecture/{application-api,account,
  attachments,storage}.md, mobile/doc/architecture.md
build: mobile/android/app/build.gradle.kts, settings.gradle.kts
  (rewrap only), mobile/.metadata
```

## Tests

All run on the branch tip's tree:

```yaml
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test: 98 result lines, 0 failed
  cargo build --target wasm32-unknown-unknown -p keepclone-wasm: ok
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings: clean
  cargo build -p keepclone-flutter: ok
  cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter: ok
binding:
  flutter_rust_bridge_codegen generate: second run identical (md5)
  randomly-pick-one row: prints nothing
mobile:
  packages/keepclone_core fvm flutter test: 19 passed
  fvm dart format .: 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 2021 passed
  fvm flutter build apk --debug: built (the Gradle rewrap configures)
root:
  cairn arch check: no findings
  cairn adr check: no findings
```

The package test first failed for want of the debug core library
("no core library at ../../../core/target/debug/libkeepclone_flutter.so");
green after `cargo build -p keepclone-flutter`, its documented
precondition. No device run (the plan does not require one; S7 changes
a type the JVM passes either way).

## Documentation

Updated as listed above. Folded in: `attachments.md:101` said ADR-0038
names four ports (three), and `android.rs`'s module doc said Kotlin
passes `this` (it passes `applicationContext`). `Card.pinned`'s doc in
`messages.rs` was left alone: the Boundaries allow only the derive and
`is_offline` to move there. ADRs read, not edited.

## Follow-up

None filed. Noticed: `storage.md:94` says "nothing here had chosen
them" of SQLite's defaults, a mild past-tense line outside this
task's list.

# Noticed
- S9's new preview test passes with continue or break: once the preview is full it stays full, and ticked_count is counted after the loop (reviewer, nit).
- tests/live_session.rs header: "Nothing here uses a crate but keepclone-core" sits beside sentences saying tokio runs the tests (reviewer, nit).
- The is_offline doc (messages.rs, copied into the Dart) names the record and transfer passes but not a flush, which last_ending also records (reviewer, nit; a fix regenerates the binding).
- storage.md line 161 has a short line from the X2 rewrap (reviewer, nit).

Tip after the lead's rebase onto 6ee846ce: `100a68b7` (three commits, the same change as 708a804f).
