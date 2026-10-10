# Result — B040

Under a lead. The lead's brief took over: the branch cut (from
02de26ec, in slot agent3), `roady task start` and `roady task review`
(not run; the lead sets the status), and the commit (made, with the
maintainer's permission passed on by the lead). No push.

## Commit

Branch `fix/B040-recover-when-opening-the-account-fails`, one commit
`590d75ce (accepted as 7a590648: the lead reworded one comment in session.rs and rebased onto 1b1a9d03, no conflict; the reviewer ran the suites again, 1835 core and 2243 shell tests passed)` on 02de26ec:

```
fix(auth): let the app recover when opening the account fails once

A refused Open dropped the database: every step of the way in consumed
it, and the session was left holding nothing. Every later command, Try
again and Sign out included, answered Internal "the session is holding
no database" until the app restarted, although nothing on disk was
wrong.

Each step now hands the database back with its refusal, and the
session puts a lifecycle back over it. An Open refused for a missing
keyring or token reads the phase again and announces where the device
stands. Leaving an open account no longer migrates, so it cannot fail
once the account is let go of.

The opening screen sends Open again on its own after a keystore that
did not answer, with the start route's pauses, before it shows the
sentence. Try again checks the busy flag, so a TalkBack press in the
frame of Sign out sends no Open while the question is up.

Closes B040
```

## Summary

Core: each consuming step of `Open` — the reads, `Account::open_with`'s
keyring decode, `SyncEngine::new`, the first sync — now has a form that
hands the `Storage` back with its error. The public signatures stay;
each is a wrapper over the handing-back form. `Session::open` puts a
lifecycle back over the returned database on every refusal, and after
`KeyringNotHeld` or `NoAccount` (a missing token or address) reads the
phase again and announces it if it moved. Leaving an open account
(`let_go`, shared by the sign-out and the server's drop) builds the
lifecycle without migrating, so it cannot fail; the drop's empty arm and
the `Leaving` enum are gone.

Shell: `OpeningScreen` sends `Open` again on its own after
`SecureStoreUnavailable`, after 1 s and 3 s, showing the start screen's
"still trying" line; the third refusal shows the sentence and both
buttons. `Try again` sends one `Open` and returns when `_busy` (the
lead's note from B205's review).

Where to look: `session.rs` (`open`, `resettled_after`, `dropped`,
`closing`, `let_go`), `enrolment.rs` (`open_account_or_back`,
`over_migrated`), `opening_screen.dart`.

## Acceptance Criteria

Each new test was also run against the base source (02de26ec's `src/`
and `opening_screen.dart` with the new tests in place); the base results
are quoted.

1. **After any refused `Open`, the next command (Open, SignOut, Start,
   Phase) is answered as on a session that never tried; none answers
   "the session is holding no database".** Pass.
   `tests/session.rs`: `a_refused_open_leaves_the_device_enrolled_and_the_next_open_opens`
   (Phase, then Open opens), `a_sign_out_after_a_refused_open_leaves_neither_entry_and_no_records`,
   `a_start_after_a_refused_open_settles_enrolled_and_the_open_after_it_opens`;
   every refusal is checked against `holding_nothing`. On the base all
   three fail: `Refused { failure: Internal { message: "the session is
   holding no database" } }`.
2. **That holds for each way `Open` can fail.** Pass. The three tests
   above loop over five arranged ways: a keychain that does not answer,
   one that refuses, a keyring entry that does not decode (`"{}"`), the
   database refusing while the account is built (a trigger refusing the
   engine's `peer_id` insert), and a first sync ending in an error
   (every request answered 418). The missing keyring and token are
   criterion 3.
3. **After a refused `Open` the phase is the one the device's holdings
   give; moved: one `PhaseChanged`; not moved: none.** Pass.
   `an_open_refused_for_a_missing_entry_moves_the_phase_once`: keyring
   gone → `KeyringNotHeld` and exactly `[PhaseChanged NoAccount{None}]`;
   token gone → `NoAccount` and exactly
   `[PhaseChanged NoAccount{SignedOut}]`; a `SignOut` after each answers
   `Done`. Base: fails, `left: []` (no re-read). Not moved: criterion
   1's test asserts no events and `Enrolled` for all five ways.
   `a_missing_entry_whose_read_again_is_refused_leaves_the_phase` (the
   re-read refused → no events, `Enrolled`) passes on the base too: it
   guards the new branch, and would fail if a refused re-read announced
   anything.
4. **A sign-out or a server's drop from an open account never leaves
   the session holding nothing.** Pass, by construction and by the
   existing tests. `let_go` returns `(Enrolment, events)`, not a
   `Result`: the only fallible call it had (`Enrolment::new`'s
   migration) is replaced by `over_migrated`. The drop has no empty arm
   any more. The existing sign-out and drop tests pass unchanged
   (`a_sign_out_from_an_open_account_…`,
   `the_servers_drop_lands_although_an_open_note_will_not_seal`,
   `a_refused_sign_out_leaves_the_transfer_in_flight`, and the rest of
   `tests/session.rs`, 59 tests). The base could reach "holding nothing"
   here only through a migration failing on an already migrated handle,
   which no test can arrange; this criterion's evidence is the type, not
   a red test.
5. **On the opening screen, a `SecureStoreUnavailable` refusal is sent
   again twice with the start screen's pauses and a still-trying line;
   only a third shows the sentence, Try again and Sign out; every other
   refusal shows them at once.** Pass. `test/auth/opening_screen_test.dart`:
   `answering the second open needs no press` (two opens, no sentence or
   button drawn at either frame, the line while paused),
   `three times ends on the sentence and both ways out` (three opens,
   sentence and both buttons), `then Try again sends one open and no
   pause` (four opens after 5 s), `a screen gone during a pause sends
   nothing more` (one open, no timer left), `any refusal but a silent
   keystore stops at once` (one open after 5 s, the sentence). Base: the
   first three fail; the last two pass on the base as well (the base
   never retries), and guard the retry from leaking a timer or retrying
   the wrong refusal. `Try again from TalkBack in the frame of Sign out
   sends no open` fails on the base and passes here.
6. **No core message changes and no bindings regenerated.** Pass.
   `git diff 02de26ec 590d75ce --stat` names no
   `application/messages.rs`, nothing under `core/bindings/` and nothing
   under `mobile/packages/keepclone_core/`.
7. **Docs say what a refused `Open` leaves; none says a failed
   transition leaves the session empty.** Pass. `account.md` ("A
   refused open leaves the session as it found it"),
   `application-api.md` (the SC diagram's Open edge, the Start/Open read
   list), `mobile/doc/architecture/auth.md` (the SC line, two refusal
   rows, the `_busy` paragraph), `slices/auth/auth.md`. A grep for
   "holding no database", "holding nothing", "Leaving::" and "is not
   fixed here" over `core/doc`, `mobile/doc`, `doc`, `core/…/src` and
   `mobile/lib` finds only the `lost()` message itself and the
   `let_go` comment saying it never happens; `editor.md`'s mention was
   removed.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:
  SyncEngine::new_or_back hands the storage back (Box<NotBuilt>); new
  wraps it; identities() is the migrate + settings id + peer id step
core/crates/keepclone-sync/src/lib.rs:     exports NotBuilt
core/crates/keepclone-core/src/account.rs:
  Account::open_or_back (pub(crate)); open_with wraps it
core/crates/keepclone-core/src/enrolment.rs:
  open_account_or_back (pub(crate)); opening_reads (the reads that give
  nothing up); over_migrated (the non-migrating constructor), all under
  the native cfg; open_account wraps the first
core/crates/keepclone-core/src/application/session.rs:
  open puts the lifecycle back on refusal; resettled_after; the Leaving
  enum replaced by closing / dropped / let_go; lifecycle_over; the
  Held::Moving and lost() comments
core/crates/keepclone-core/tests/session.rs:      five tests, the ways
core/crates/keepclone-core/tests/support/mod.rs:
  FakeSecureStore::refuse_after_reads
mobile/lib/auth/opening_screen.dart:
  the quiet retries, _tryAgain guarded by _busy, the _Opening widget
mobile/test/auth/opening_screen_test.dart:        six tests
core/doc/architecture/account.md, application-api.md,
mobile/doc/architecture/auth.md, editor.md, mobile/doc/slices/auth/auth.md
```

## Tests

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast:                 1821 passed, 0 failed,
                                                      60 ignored, 101 suites
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings:
                                                      clean
the five new core tests, 20 runs:                     20 × 5 passed
cd mobile && fvm dart format .:                       1 file reformatted, then clean
cd mobile && fvm flutter analyze:                     No issues found
cd mobile && fvm flutter test:                        2211 passed
```

## Device check

None required by the plan: a keystore that answers late cannot be
produced on demand, and every claim runs over the fakes. If the lead
wants one: on a phone, open the app right after a reboot, before the
first unlock settles; the opening screen may show "The phone's keystore
is slow to answer. Still trying…" and then the notes, with no press.

## Documentation

Updated as listed under Changes. Left alone: `mobile/doc/slices/app/app.md`
(the start route is unchanged; the opening screen's retries are
described on `auth.md`, and its pause values point at `main.dart`'s by
name in the code).

## Follow-up

- Row 2 (a first sync that cannot be read still refuses `Open`) stands
  and is B229's question.
- `dispatch`'s `lost()` for a parked command with no reply (session.rs,
  Boundaries) still uses the "holding no database" message, which is the
  wrong words for that defect. Not this task's.
