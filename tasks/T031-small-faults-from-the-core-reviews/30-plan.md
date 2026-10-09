# Plan

## Open to veto

Closed by the preparer under a lead, each with the best-grounded
default. Entry ids (S, X, A) are those of `10-description.md`.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| V1 | A1: does a trashed pinned note's card say `pinned: false`? | **No.** The card carries the note's own flag; one sentence on the API page beside `pinned_count` says so, and the trash test pins the card's flag. | A pinned archived note's card in a label view already says `pinned: true` outside the Pinned section; sections come from the counts (`application-api.md:519-522`). The shell reads `card.pinned` only for the selection bar's Pin/Unpin (`selection.dart:96`), which the trash does not offer. A restore brings back the note's own flags. | Clear it in `card_of` for the trash: a second meaning for one field, a branch on the filter inside the card, no visible change. |
| V2 | The signed-out remedy reading `SyncNow`: fix here? | **No — it is `T035`'s.** The status says it only between the server's answer and the session's drop to `NoAccount`, which is the window `T035` closes. | Which remedy that window shows is a choice about the same moment `T035` decides; fixing it here would settle half of `T035`. | `Remedy::None` for `SignedOut` here: decided before `T035` decides what the shell does in that window. |
| V3 | A6: narrow `Account::delete_record` to notes? | **No; its doc says why.** One doc paragraph: no application path calls it (`delete_forever` deletes through `notes.rs:895`), it deletes any record, and a deleted account record (the settings one) keeps a tombstone that refuses every later write of it. | Nothing in `src/` calls it; only tests do, all on notes. Narrowing needs a check per call or a new error for a caller that does not exist. | Refuse a non-note id: a new refusal and a read on a test-only path. Remove it: about 15 test call sites rewritten through `delete_forever`, which first needs the note trashed. |
| V4 | A3: replace `SecretString`'s derived `PartialEq`? | **No; its doc says why.** One sentence on the type: equality is not constant-time and is there because `Command` derives `PartialEq`; nothing checks a secret by comparing it. | `Command` carries `SecretString` and derives `PartialEq` (`messages.rs:23`); tests compare commands. A constant-time compare needs a dependency (`subtle`) or hand-written code the optimiser may undo, for a comparison nothing makes. | Add `subtle`: a new dependency for an unused property. |
| V5 | A4: does `restate()` stop swallowing a failed ledger read? | **No.** Its comment (`sync.rs:406-408`) already says why. | The core has no log. The next command that reads the account meets the same fault and answers it as a refusal. | A new event for a failed restate: a message change for a fault the next reply already reports. |
| V6 | A5: merge the two `refused()`? | **No.** | They map different errors: the editor's adds `NoteNotOpen`, out-of-bounds and the picture refusals (`editor.rs:986-1035`), which the list's commands cannot meet. Sharing one name across two modules is the only overlap. | One function: list commands would answer editor refusals in principle, and proving none is reachable costs more than the duplication. |
| V7 | A2: unify `next_anchor` (u32) and `next_view` (u64)? | **No.** | The anchor id crosses the wire as a `u32` (`Failure::NoSuchAnchor`); the view counter only builds the string `view-N`. Neither can overflow within a session. | `u64` anchors: a message change. `u32` views: churn for nothing. |
| V8 | S25: how is the stale/stuck boundary fixed? | **`is_stale` and `is_stuck` become `>=`** (`status.rs:59-60`), so the instant `next_status_change_at` names is the instant the answer moves. `ahead()` stays strict. | The API page defines `next_status_change_at` as "when the core's own answer moves"; the existing test already pins the boundary at `drained_at + DAY` (`application_sync.rs:667-682`). The trash's instant follows the same rule ("the millisecond the view stops showing it"). One millisecond is not a meaningful reading of ADR-0032's "past 24 hours". | Name `since + window + 1`: the published boundary moves by a millisecond and the existing test changes. `ahead()` with `>=`: a status asked at the boundary schedules "now" and answers the same, so the shell asks again at once, forever. |
| V9 | Do S8 and S27, which change the generated Dart, stay in this task? | **Yes, and T031 runs after T030** (`depends_on: [T030]`). Both regenerate the binding and edit `messages.rs`, `application.rs` and `application-api.md`. | S27 was waiting for "whichever runs-alone message change comes first"; T031 is one. Running after T030 leaves one regeneration on top of the other rather than two conflicting ones. | Hand S8/S27 to T030: T030 is already prepared and ready; adding scope there is the lead's call (see the report). Drop S8: Card keeps a `Default` nothing uses. |
| V10 | X1-X5, found in preparation: fold in? | **Yes.** Each is one line in a file this task already edits, of a kind this task exists for. | The root `CLAUDE.md` rule: a finding in code the task touches, fixable inside its boundaries, is fixed in the task. | File them: a task for five one-line edits. |

## Analysis

The tree at `b2d52235`, against the list in `10-description.md`.

```yaml
regenerating (core message change):
  messages.rs:1166  Card derives Default — removing it drops
                    Card.default_() from
                    mobile/packages/keepclone_core/lib/src/rust/
                    third_party/keepclone_core/application/messages.dart
                    (:122). Nothing in mobile/lib, mobile/test,
                    mobile/tool or the package's own code calls it
  messages.rs:1403  is_offline's doc comment, copied into the same Dart
                    file (:2246)
  the shape of every message stays; only a generated constructor and a
  doc comment move

behaviour:
  status.rs:59-60   is_stale = now - since > STALE_AFTER_MILLIS (and
                    stuck). At now == since + DAY: not stale, and
                    ahead(since + DAY, now) is None (:408), so
                    next_status_change_at skips the stale boundary
  account/notes.rs:1328-1331
                    the open-session branch writes the session's
                    document whatever on_session answered. write_records
                    merges and schedules nothing when the merge changes
                    nothing (keepclone-sync engine.rs:763-766), so
                    skipping the write is behaviour-neutral; every
                    session edit is written when it is made (:469)
  editor.rs:977-983 bytes_reply -> editor_failure(error, ""). The bytes
                    path answers by content address; picture_failure
                    (:1006) maps every picture refusal and falls through
                    to the list's refusal(), which needs no note id
  editor.rs:814     `_ => CaretMoved` in checklist_or_title; the
                    variants it swallows are those editing_of (:729)
                    answers before handing off
  preview.rs:96-107 checklist_preview sets truncated and continues; once
                    drawn is full it stays full, so a break answers the
                    same
  records.rs:117-119
                    at_cut and the replayed record compared as
                    Vec<u8>; keepclone_document::same_version (lib.rs:38)
                    answers Result<bool, DocumentError>.
                    keepclone-sync already depends on keepclone-document

code with no caller:
  image.rs:23-41, lib.rs:119   ImageUnreadable: no use in core/, in
                               either binding, or in mobile/
  preview.rs:169, editor.rs:913  heading_of twice; editor.rs:921 is the
                               reverse (stored_heading) and is single

docs (all lines as listed in 10-description.md); the trap format is
doc/architecture/traps/schema.yml: a heading stating the claim, a
fenced yaml block with trap.binds, then the prose
```

Already fixed, dropped with one line each in `10-description.md`:
`CLAUDE.md:25` (F117), `mobile/CLAUDE.md` logging and themeMode (T078,
F121), `not_a_write` (T026), the retention window in a view (B183), the
`take_changed_open_notes` comment (U016), `is_image` (F125), the
`account.md` narration (F131/B060), `NoteChanged` after a transfer or a
flush (F125, B086). Not this task: the signed-out remedy (T035, V2).

## Implementation Strategy

One pass in four groups, each its own commit-sized step; the order
keeps the regeneration last so it runs once.

1. **Docs and comments**, core and mobile: S1, S3, S4, S5, S6, S11,
   S12, S13, S18, S19, S20, S21, S22, S23, S24, X1-X4, and the reasons
   for A1 (API page), A3 (`secret.rs`) and A6 (`account.rs`). Words
   only; each says what the code does now and nothing about what it
   did.
2. **Code shapes, no behaviour change**: S7, S9, S10, S14, S15, S16,
   S17, S26, S28. Existing tests are the check, plus one new test where
   a claim below asks for one.
3. **The stale boundary** (S25, V8): `>=` in the two comparisons, a
   test that the status read at the named instant has moved.
4. **The message change**: S8 and S27 in `messages.rs`, then the
   regeneration row, then the Dart checks. S2 and X5 (Gradle) ride
   here because the Android build that checks them also packs the
   regenerated core.

Shapes rejected on the way are in the veto table. One more: for S16,
a `From<LineHeading> for Heading` impl is ruled out — `messages.rs`
imports no document type so a browser build compiles it
(`application.rs:5-7`), and an impl in another module would be a
second home for the vocabulary. One `pub(super) fn` in `preview.rs` or
`cards.rs`, called from `editor.rs`, is the shape.

Claims that need proof (the mechanism is the executor's):

- A status read at exactly `since + 24h` is stale, at exactly
  `since + 7d` stuck, and the schedule read just before each names it.
- `checklist_preview` with more unticked items than `max_lines` still
  answers `truncated: true` and the same lines (an existing test may
  already hold this; name it if so).
- A pinned note in the trash: its card says `pinned: true` and the
  trash's `pinned_count` is 0 (extend
  `the_pinned_notes_lead_every_view_but_the_trash`).
- No refusal of `AttachmentBytes` carries an empty `note_id`, shown at
  the type or by a test over a refused read.
- `rebuild_on_cut` answers `wrote` the same as before for the cases the
  sync tests already drive.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  S8 drop Default from Card's derive; S27 is_offline doc names the
  record pass and the transfer pass
core/crates/keepclone-core/src/application.rs:
  S21 module doc: session, lifecycle, view_log
core/crates/keepclone-core/src/application/status.rs:
  S25 `>=` at :59-60
core/crates/keepclone-core/src/application/editor.rs:
  S14 exhaustive operation match; S15 bytes_reply through
  picture_failure; S16 call the one heading_of
core/crates/keepclone-core/src/application/preview.rs:
  S9 break; S16 heading_of becomes pub(super) (or moves to cards.rs)
core/crates/keepclone-core/src/application/name_order.rs:
  S5 the comment at :50-52
core/crates/keepclone-core/src/application/sync.rs:
  X3 the doc comment at :35-37
core/crates/keepclone-core/src/account/notes.rs:
  S10 write only when changed, as the stored branch does
core/crates/keepclone-core/src/account.rs:
  A6 doc on delete_record
core/crates/keepclone-core/src/secret.rs:
  A3 one sentence on SecretString
core/crates/keepclone-core/src/image.rs, src/lib.rs:
  S17 remove ImageUnreadable and its export
core/crates/keepclone-core/tests/session.rs:      S18 :1463
core/crates/keepclone-core/tests/live_session.rs: S20 header
core/crates/keepclone-core/tests/application_rows.rs:
  S26 type_body_through renamed for what it does (or types a body)
core/crates/keepclone-core/tests/application.rs:
  A1 the trash card's pinned flag
core/crates/keepclone-core/tests/application_sync.rs:
  S25 the boundary test beside :667
core/crates/keepclone-sync/src/pass.rs:    S11 :64-65
core/crates/keepclone-sync/src/engine.rs:  S12 :860-864
core/crates/keepclone-sync/src/records.rs: S28 same_version
core/bindings/flutter/src/android.rs:      S7 JObject, and the import
core/doc/architecture.md:                  S1, S13, X4
core/doc/architecture/application-api.md:
  S6 :657, S19 :2827-2832, S23 :1337, X1 :1339-1340, S24 near :1294,
  A1 beside :519-522
core/doc/architecture/account.md:
  S22 the Session paragraph (:335-344) under its own heading with a
  trap block binding application/session.rs
core/doc/architecture/storage.md:          X2 :160
mobile/android/app/build.gradle.kts:       S2 the six lines
mobile/android/settings.gradle.kts:        X5 :7
mobile/doc/architecture.md:                S3 :21
mobile/.metadata:                          S4 :30
generated, by the regeneration row, never by hand:
  core/bindings/flutter/src/frb_generated.rs
  mobile/packages/keepclone_core/lib/src/rust/**
```

## Task Checklist

1. Rebase onto a tree with `T030` in; re-check the assumptions below.
2. Docs and comments (group 1); run `cairn context
   core/crates/keepclone-core/src/application/session.rs` and see the
   S22 trap listed.
3. Code shapes (group 2), with the claims above proven; `cargo test`.
4. The stale boundary (group 3) with its test.
5. `messages.rs` (S8, S27); `cargo build -p keepclone-flutter`; the
   regeneration row and its second-run hash comparison; the
   `randomly pick one` row.
6. Gradle lines (S2, X5); `cargo ndk` clippy and build; the debug APK.
7. The product checks below; grep the diff's added lines for "used
   to", "now does", "no longer".
8. In `50-result.md`, one line per A entry and per dropped entry, as
   `10-description.md` lists them.

## Boundaries

- **No message changes shape.** In `messages.rs` only `Card`'s derive
  list and `is_offline`'s doc comment move. No new variant, field,
  `Failure` or `Remedy` — the signed-out remedy is `T035`'s (V2).
- **`messages.rs` imports no document type** (`application.rs:5-7`):
  S16's shared conversion lives outside it.
- **`ahead()` stays strict** (V8): a boundary equal to now must not be
  scheduled, or a shell re-asks in a loop.
- **No dependency is added**, `subtle` included (V4).
- **`Account::delete_record` keeps its behaviour** (V3); only its doc
  changes. `delete_forever` is not touched.
- **`restate()` and the two `refused()` keep their code** (V5, V6).
- **The generated files are never edited by hand**; the regeneration
  row writes them.
- **Gradle: rewrap only.** Same plugins, same order, same strings once
  joined; `minSdk` is left as it is (a trap on that file: the Flutter
  tool rewrites a `minSdk` below 24).
- **Not touched**: `mobile/lib/**`, `mobile/test/**`, `backend/`,
  `frontend/`. The ADRs are read, not edited.
- **A history-narration grep counts only the diff.** Other "no longer"
  lines in the tree describe present state (a row "no longer held")
  and are not this task's.

## Definition of done

Product checks (from `doc/toolbox.md` and the component `CLAUDE.md`s):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   and the row's second-run hash comparison, and the 'randomly pick
#   one' row
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd core && cargo ndk -t arm64-v8a -t x86_64 -o <jniLibs> build --release -p keepclone-flutter
cd mobile && fvm flutter build apk --debug
cairn arch check
```

A device run is not required: S7 changes a type the JVM passes either
way (both wrap a `jobject`). If a device is connected anyway, the
`keepclone` logcat line from `MainActivity` names the verifier's code.

Message change: **yes, the generated Dart changes** — `Card.default_()`
disappears and `is_offline`'s doc comment changes. No message shape
changes. The regenerated files are committed with the change.

Assumptions about the tree, to check before the first edit (on a tree
with `T030` in):

- Nothing calls `Card::default()` or `Card.default_()` anywhere in
  `core/`, `mobile/lib`, `mobile/test`, `mobile/tool` or
  `mobile/packages/keepclone_core` outside its generated `lib/src/rust`.
- `ImageUnreadable` is named only in `image.rs` and `lib.rs`.
- `Account::delete_record` has no caller in any `src/`.
- `the_schedule_names_the_next_boundary_the_status_crosses`
  (`application_sync.rs:667`) is the only test pinning the stale or
  stuck boundary instant, and it expects `drained_at + DAY`.
- `MainActivity.kt` declares `initRustlsVerifier` as an instance
  method, not in a `companion object`.
- `keepclone_document::same_version` is reachable from
  `keepclone-sync` and its error converts into `SyncError` (or needs a
  one-line mapping).
- No `.kt` or `.kts` file under `mobile/android` other than the two
  named runs over 80 columns.
- `T030` has not already rewritten `application-api.md:657` or
  `application.rs`'s module doc; if it has, take its text and fix
  only what is still wrong.

## Shared with tasks in flight

```yaml
T030 (ready, core): messages.rs, application.rs, application-api.md,
  frb_generated.rs and mobile/packages/keepclone_core/lib/src/rust/**.
  Both regenerate the binding. T031 depends on T030 and runs after it
  (V9); the edits are in different places of those files.
B061 (executing): mobile/doc/architecture.md — B061 adds a section and
  a trap; T031 changes one link on line 21. A small textual merge at
  most.
T117 (review), B058 (executing), B062, B064 (ready): mobile/test and
  mobile/lib auth and sync screens; no shared file. B062 reads
  messages.rs and changes it not.
```

## Risks

- **A conflict in the generated Dart** if T031 regenerates on a tree
  without T030's regeneration. Shown by the second-run hash comparison
  on the rebased tree; the fix is to regenerate once more on top.
- **The `>=` boundary changes a status a shell already drew** at the
  exact instant — only for a read in that millisecond, and in the
  direction ADR-0032 means. Shown by the boundary test and by
  `application_sync.rs`'s loudness tests staying green.
- **`same_version` and the byte comparison disagree** on a case the
  sync tests drive: a `wrote` that flips would owe or skip a cut.
  Shown by the sync crate's rebuild and cut tests staying green; a
  failure there is a finding to report, not to paper over.
- **Skipping the open-session write hides a write a later step relied
  on** (S10) — for instance a view numbering a note as written. Shown
  by the application and view-follow tests; a failure means the
  unconditional write carried a side effect, which goes in the log and
  the plan, not around it.
- **The Gradle rewrap changes a string** the build compares (the crate
  name at :43). Shown by the debug APK build, which runs that check
  at configuration.
