# Log

- 2026-10-10 lead: the preparer reported two signals. (1) "B040 makes [Sign out after a refused Open] work, and it then deletes unsent edits with no confirmation until B205 lands": resolved by depends_on B205, no RFC; B205's description corrected. (2) "a first sync that gets an answer this build cannot read refuses Open, so the person cannot see the notes on the phone ... Keep would show the notes": a product question and a core message change, outside this task (row 2 stands); filed as its own task by the lead, no milestone. Rows 1 to 6 are open to veto.
- 2026-10-10 lead, from B205's review: _open in opening_screen.dart has nothing stopping a second call; a TalkBack press on Try again in the same frame as Sign out starts a second Open while the question is up. B040 rewrites _open and should check _busy there.

## Execution (executor under the lead, slot agent3, base 02de26ec)

Assumptions checked against 02de26ec before the first edit; all held:

- `Held::Moving` assigned only in `open` (session.rs:398) and `closing` (:591).
- `open_account`'s one caller in `src/` is `Session::open`; the rest are tests (enrolment.rs, session.rs, account_keys.rs, application_account.rs, live_account.rs).
- `FakeSecureStore` refuses and stops refusing, and `put`s an entry; there is no removal helper, so tests remove through the `SecureStore` trait with `block_on`, as existing tests do. `answer_every_request_with` exists; status 418 makes the first sync an error (http.rs:166).
- B205 landed as planned: `_signOut` sets `_busy` before `confirmSignOut`.

What the diff cannot show:

- **The handing-back form returns the `Storage`, not the `Enrolment`.** The plan left the shape open. The `Http` port is moved into the `Account` and then into the engine, so handing an `Enrolment` back would need either `H: Clone` on the public `open_account` (a signature change the Boundaries forbid) or the engine handing its port back too. The session keeps its own clones of both ports, so it rebuilds the lifecycle over the returned database with `Enrolment::over_migrated` (row 4's non-migrating constructor), the same call `closing` uses. Errors are boxed (`Box<(Storage, E)>`, `Box<NotBuilt>`) to keep the `Result` small.
- **`Leaving` is gone.** With `closing` unable to fail after the account is let go of, the drop's `Err(_) => return Vec::new()` arm could only be reached over `Held::Moving`. Rather than keep a dead arm, `closing` is split: `closing` (the person asked; a refused seal keeps the account open), `dropped` (the server's drop; a refused seal is gone past), and `let_go` (the shared, infallible part). Behaviour is unchanged; the existing drop and sign-out tests pass.
- **`open` over a session that is not holding the lifecycle now puts back what it found** instead of replacing it with `Moving`. Behind the phase gate this cannot happen; before, it would have dropped an open account.
- **The peer-id risk (plan, Risks) does not arise.** `peer::read_or_mint` writes the id into the database file, not into memory, so a handed-back or even a dropped handle keeps it; the retry reads it. The database-refusal case is arranged on the mint itself (a trigger refusing the `peer_id` insert), so nothing is minted until the retry. No separate test.
- Test support gains `FakeSecureStore::refuse_after_reads`, needed for "the read again after a missing entry is itself refused" (plan, Risks).
- Three new tests pass on the base as well, by design: they guard a branch this change adds and the base lacks (the re-read refused leaves the phase; any non-keystore refusal stops at once; a screen gone during a pause leaves no timer). Every other new test fails on the base; see 50-result.md.
- `mobile/doc/architecture/editor.md` listed "a session holding no database" among the reasons an editor read is refused; that is no longer a state a session reaches, so the phrase went (a doc the change made false, outside the forecast list).
- The lead's note from B205's review is done: `_tryAgain` returns when `_busy`, with a widget test driving the TalkBack press in the frame of `Sign out`.

## Review round 1 — 2026-10-10 reviewer (slot agent3, detached at 590d75ce, base 02de26ec)

Exit: **back**, for one line. Everything else holds.

Finding 1 (low, a code comment the change made false). `session.rs:239-241`, the doc comment on `start`, still says "This is the one secret-store read per launch, and the only one". `resettled_after` now runs `settle` (two more secret-store reads) after an `Open` refused `KeyringNotHeld` or `NotEnrolled`. The doc page this task edited says it right (`application-api.md:3127`, "two more only after an open that found an entry missing"); the comment beside the code now contradicts it. Shown by: `grep -n "the one secret-store read per launch" core/crates/keepclone-core/src/application/session.rs` → line 239. Fix: say the same as the page.

Gates, run in the slot at the tip:

```yaml
cargo fmt --check:                                   clean
cargo clippy --all-targets -- -D warnings:           clean
cargo test --no-fail-fast:                           1821 passed, 0 failed, 60 ignored, 101 suites
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings: clean
fvm dart format .:                                   250 files, 0 changed
fvm flutter analyze:                                 No issues found
fvm flutter test:                                    2211 passed
cairn arch check:                                    no findings
git diff 02de26ec 590d75ce --stat:                   nothing under core/bindings/, mobile/packages/keepclone_core/, main.dart, start_screen.dart, bridge_core_client.dart, messages.rs
```

Mutations, each restored after:

```yaml
open's refusal drops the database (the base's hole):    red: the three looping tests and the missing-entry test, "the session is holding no database"
only EnrolmentError::Sync refusals drop it:             red: the three looping tests at "a keyring entry that does not decode" (the loops reach past the keychain ways)
resettled_after never reads again:                      red: an_open_refused_for_a_missing_entry_moves_the_phase_once (left: [])
a refused read again announces NoAccount:               red: a_missing_entry_whose_read_again_is_refused_leaves_the_phase
opening screen never retries (triesAgainAlone false):   red: the three retry tests
_tryAgain without the _busy check:                      red: the TalkBack test (Expected 1, Actual 2)
dispose leaves the pause timer:                         red: "a screen gone during a pause" ("A Timer is still pending")
```

Own probes (temporary tests in tests/session.rs, discarded), all pass: three refusals in a row for each of the five ways, then the open opens and a sign-out answers Done; a first sync refused with an error keeps the peer id the engine minted, and the retry reads the same one; a sign-out while the keychain still refuses answers `SecureStoreUnavailable` (not `Internal`), and the next goes through; an `Open` refused, then an `Open` whose first sync meets 401, drops once to `NoAccount{SignedOut}` and a sign-out follows.

Derivation at the tip. `open_account_or_back` cannot return an error without a `Storage` (the type carries it on every path): the two keychain reads and the address read borrow it (`opening_reads`); the keyring decode and `SyncEngine::new_or_back` (migrate, settings id, peer id, the stale-upgrade forget) hand it back; a first sync that errors returns `account.close()`. `Session::open` puts `Held::Closed(lifecycle_over(storage))` back before anything else runs, so one handle, never two, and no half-open account: `Held::Open` is set only on success. The next `Open` finds `Closed` and tries afresh; the next `SignOut` meets `Closed` in `closing` and clears. The actor serves one command at a time to the end, so a second `Open` waits and then meets `Closed` (or the phase gate, if the re-read moved the phase). The server's drop can only come from an open account (`delegate`, `arrived` and the bootstrap need `Held::Open`), so after a refused open there is none; an `Open` whose first sync then meets 401 takes the existing drop path. A retry after a first sync that failed part-way rebuilds the engine from what is on disk, as a restart did, so nothing is written twice. The migration removed from the way back did only `storage.migrate()`, which `Session::new_with` and the engine already ran on the same handle; nothing else depended on it.

Design change (the failure hands back the `Storage`, not the `Enrolment`): sound. `Enrolment` holds exactly the database and the two ports, and the session keeps clones of both ports, so rebuilding it loses nothing and keeps the public signatures. The plan's rows 1 to 6 hold; Boundaries held (no message change, `Open`'s contract, `Start`'s reads, the public signatures, `lost()` and `dispatch`'s use of it, B205's sign-out untouched). The opening screen handles a success during a retry once: the loop returns on the first `null`, and a screen the route has already replaced returns on `!mounted`.

Criteria: 1 to 6 shown, by the tests above and the mutations that turn them red; criterion 4's evidence is the type (`let_go` returns no `Result`), as the result says, and holds. Criterion 7 shown for the pages named; finding 1 is outside its letter but a doc the change made false.

Noticed (no action): the `editor.md` reflow left one short line (`read, \`NoAccount\` once the account`).
- 2026-10-10 lead: review round 1 at 590d75ce, exit back, 1 low (the comment on start in session.rs still said the one secret-store read per launch; the lead reworded it to name the second read after a refused Open) and a nit. The lead rebased onto 1b1a9d03, no conflict; new tip 7a590648; the reviewer glances at the comment and runs the suites again. No RFC. The reviewer ran every gate, seven mutations and four probes in slot agent3.
- 2026-10-10 reviewer, review round 2 at 7a590648 (on 1b1a9d03): exit **accept**. Finding 1 is closed: in `git diff 590d75ce 7a590648 -- …/session.rs` the only change is the `start` comment, which now names the second read after an `Open` refused for a missing entry (`resettled_after`). That is true; the read also runs when the server address is missing (`NotEnrolled`), which the comment and `account.md` both leave out and the docs page covers ("refused KeyringNotHeld or NoAccount"). After the rebase: core fmt clean; clippy clean; `cargo test --no-fail-fast` 1835 passed, 0 failed, 60 ignored, 102 suites; `flutter analyze` no issues; `flutter test` 2243 passed. Slot clean.
- 2026-10-10 lead: review round 2 at 7a590648, exit accept, 0 findings. Accepted. Rows 1 to 6 open to veto; row 2's question is B229.
