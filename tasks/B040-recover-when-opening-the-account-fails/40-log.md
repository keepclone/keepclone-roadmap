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
