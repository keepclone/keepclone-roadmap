# Log

- 2026-10-09 lead: prepared with no RFC signal; readied. Lead's decisions: the two binding changes (S8, S27) stay in T031 after T030 (V9), not moved into T030; the signed-out remedy line is added to T035's description. Runs in the agent2 slot after T030 (shared messages.rs, application-api.md and the generated Dart).

## Execution (2026-10-09, executor under the lead)

Branch `fix/T031-small-faults-from-the-core-reviews`, cut from `ce56ee9c`
(`main`; T030, T032, T033 in).

Assumptions, checked on `ce56ee9c`:

- `Card::default()` / `Card.default_()`: no caller outside the generated
  Dart; removing the derive broke only `frb_generated.rs`, which the
  regeneration rewrote. Held.
- `ImageUnreadable`: named only in `image.rs` and `lib.rs`. Held.
- `Account::delete_record`: no caller in any `src/` (the two
  `checked.delete_record` calls in `notes.rs` are `CheckedWrite`'s).
  Held.
- `the_schedule_names_the_next_boundary_the_status_crosses` the only
  test on the boundary instant, expecting `drained_at + DAY`. Held; it
  stays green under `>=`.
- `initRustlsVerifier` is an instance method of `MainActivity` (the
  companion object holds only constants). Held.
- `same_version` reachable from `keepclone-sync` (`engine.rs` already
  imports it) and `DocumentError` converts into `SyncError` by `#[from]`.
  Held; no mapping needed.
- Only the two named Gradle files run over 80 columns under
  `mobile/android`. Held (awk over every `.kt`/`.kts`).
- T030 had not touched `application-api.md`'s reproject list or
  `application.rs`'s module list in a way that fixed them. Held.

Line references that moved since `b2d52235` (all items still present
unless said): `messages.rs` Card derive 1166 -> 1177, `is_offline`
1403 -> 1414; `application-api.md` S6 657 -> 659, S24 1294 -> 1331,
S23/X1 1337 -> 1374, S19 2827 -> 2865; `editor.rs` S14 814 -> 824,
S15 977 -> 992, heading_of 913 -> 923; `engine.rs` S12 860 -> 860
(T032's paragraph on `now` kept below it); `notes.rs` S10 1328 -> 1339.
None was already fixed.

Folded in, same kind, in files the task touches:

- `attachments.md:101` said "no fifth port where ADR-0038 names four";
  ADR-0038 names three. Fixed beside S13/S23.
- `android.rs`'s module doc said Kotlin calls
  `initRustlsVerifier(this)`; `MainActivity.kt` passes
  `applicationContext`. Fixed with S7.

Choices inside the plan:

- S14: a function split across two matches cannot be exhaustive without
  a catch-all or a panic, and `src/` has no `unreachable!`. The arm in
  `checklist_or_title` now names the twelve variants `editing_of`
  answers itself, so a new variant reaches `checklist_or_title` through
  `editing_of`'s `other =>` and fails to compile there (E0004).
- S15: `bytes_reply` maps through `picture_failure`, whose fallback
  `refusal()` builds no failure with a `note_id`; a `NoSuchNote` there
  would answer `Internal`, which is what a content-addressed read
  meeting a note error is.
- S16: `heading_of` is `pub(super)` in `preview.rs`, `editor.rs` imports
  it; `stored_heading` (the reverse) stays in `editor.rs`.
- S26: `type_body_through` renamed `pin_through` (what it does), not
  changed to type a body: the test needs a write the gate holds, and the
  pin is one.
- S22: the paragraph became its own `###` heading under the browser
  section, with a trap block binding `application/session.rs`;
  `cairn context` on `session.rs` now lists it.
- A1's reason is written on the API page beside `pinned_count`, at
  `card_of` in `cards.rs`, and in the extended trash test. `Card.pinned`'s
  own doc in `messages.rs` was left alone: the Boundaries let only the
  derive and `is_offline` move there.
- S4: `mobile/.metadata` says it "should not be manually edited"; the
  one `ios/` line was removed by hand anyway, since the tree has no
  `ios/` and the item asks for it.
- S9: no existing test covered a checklist past its lines; added
  `a_checklist_past_the_cards_lines_says_so_and_still_counts_the_ticked`
  (green on both `continue` and `break`, as a no-change proof should be).

Regeneration: one run after the Rust change, then the second-run md5
comparison (identical) and the `randomly pick one` row (prints nothing).
`mobile/.fvmrc` was not touched by the generator.

`fvm flutter test` in `mobile/packages/keepclone_core` first failed with
"no core library at ../../../core/target/debug/libkeepclone_flutter.so";
that is the package's precondition, not a fault. Green after
`cargo build -p keepclone-flutter`.

- 2026-10-09 lead: executor tip 708a804f (three commits) over ce56ee9c; rebased onto 6ee846ce (main after T034, B059, B064) with no conflict, tip 100a68b7; reviewed at 100a68b7 in agent2, detached at the tip (agent3 holds T035; the branch ref stays). No signal reported.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 4 nits (in the result under Noticed), no RFC; the reviewer ran every probe but the release ndk build, the wasm build, the package test and the APK build, taking the executor's results for those. Tip 100a68b7, three commits over 6ee846ce (main); accepted.
