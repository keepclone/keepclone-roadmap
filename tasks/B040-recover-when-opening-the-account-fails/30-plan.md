# Plan — B040

## Open to veto

| # | Default taken | Rejected alternative |
|---|---|---|
| 1 | Every consuming step of the way in hands the `Storage` back with its error; the session never loses it | The session keeps the database path and re-opens the file after a failure: changes `Session::new`, the Flutter binding and every test that builds a session, and hides the hole instead of closing it |
| 2 | A first sync that ends in an error (an unexpected status, an unreadable body) still refuses `Open`; the account is closed again and its `Storage` handed back | Open the account anyway and report the failed first sync: closer to Keep, but needs a new `PassOutcome` case (a core message change) and a decision about a fresh device whose settings record never arrived. Reported to the lead as a signal, not done here |
| 3 | After an `Open` refused `KeyringNotHeld` or `NotEnrolled`, the session reads the phase again (`settle`) and announces it if it moved; every other refusal leaves `Enrolled` and reads nothing | Never re-read: the phase stays `Enrolled` until the next launch, and `Try again` repeats the same refusal with a sentence meant for another screen. Or re-read after every refusal: a second keychain read, of up to five seconds, right after a keychain that did not answer |
| 4 | The way back from an open account (`closing`) builds the lifecycle without migrating, so it cannot fail once the account is let go of | Keep `Enrolment::new` there and hand the `Storage` back from its error too: more code for a migration the engine already ran on the same handle |
| 5 | The opening screen sends `Open` again on its own after `SecureStoreUnavailable`, after 1 s and after 3 s, as the start route does for `Start`, then shows today's sentence, `Try again` and `Sign out` | Core only: the person meets the keychain sentence and presses `Try again` themselves, next to a `Sign out` that deletes unsent edits |
| 6 | `depends_on: B205`: the confirmation before `Sign out` on the opening screen lands first | No dependency: between the two merges, `Sign out` after a failed open works with no confirmation. Reported to the lead as a signal |

Signals for the lead (not decided here):

- **Row 2.** A first sync that meets an answer this build cannot read —
  a Wi-Fi login page answering for the server is the likely real case —
  refuses `Open`, so the person cannot see notes the phone holds. Keep
  would show them. Whether that should change is a product question and
  a core message change; B040 keeps today's contract either way.
- **Row 6.** Today the opening screen's `Sign out` always fails after a
  refused `Open` (it meets `Held::Moving`). B040 makes it work, and it
  deletes unsent edits with no confirmation until `B205` lands. `B205`'s
  description says B040 "does not touch the sign-out"; that is not
  true.

## Analysis

At `d212fdda`:

```yaml
core/crates/keepclone-core/src/application/session.rs:
  62-75    Held::Moving: the placeholder between taking one value out
           and putting the next back
  292-303  settle: the three reads that give the phase (needs
           Held::Closed)
  396-420  open: takes the Enrolment out; Err arm puts nothing back
  428-442  sign_out -> closing(Asked)
  545-558  the_server_signed_this_device_out -> closing(Dropped);
           its Err(_) arm returns with the session empty
  587-615  closing: account.close() -> Enrolment::new (migrates, can
           fail, the Storage is then dropped); Held::Moving => lost()
  740-747  lost()
core/crates/keepclone-core/src/enrolment.rs:
  60-71    Enrolment::new: migrates
  502-538  open_account(self): keyring read, token read, base URL read,
           Account::open_with, bootstrap; every `?` drops the Storage
core/crates/keepclone-core/src/account.rs:
  143-181  open_with: Keyring::decode, then SyncEngine::new(
           storage.into_inner(), ..)
  269-275  bootstrap: Err for a SyncError, not for offline
  442-444  close() -> Storage
core/crates/keepclone-sync/src/engine.rs:
  487-     SyncEngine::new: migrate, settings id, peer::read_or_mint,
           each with `?` on the owned storage
mobile/lib/auth/opening_screen.dart:
  45-63    _open: one Open; any refusal -> sentence, Try again, Sign out
  77-86    _signOut
mobile/lib/main.dart:
  119      _pauses = [1 s, 3 s]; 148-163 _startTryingAgainAlone: the
           pattern row 5 copies (not edited here)
```

Every refusal of `Open` passes through `open_account` and so drops the
database. `out_of_phase` lets `SignOut` through in `Enrolled`, and
`closing` then answers `lost()`.

## Implementation Strategy

Core:

1. The session's way in stops dropping what it was handed: a
   handing-back form of `open_account` whose failure carries the
   `Enrolment` back beside the `EnrolmentError` (shape and names are
   the executor's). `open_account` itself keeps its signature as a
   wrapper over it, because about fifteen test call sites use it. The
   reads that need no ownership — both secret entries and the base URL
   — run before anything is consumed.
2. `Account::open_with`'s path and `SyncEngine::new`'s path hand the
   storage back with their error. The public signatures may stay as
   they are, wrapping an inner constructor that hands back; the session
   must reach the handing-back one.
3. A first sync that errors closes the new account (`Account::close`)
   and the lifecycle is rebuilt over that `Storage` (row 4's
   constructor).
4. `Session::open` puts the returned `Enrolment` back on every failure.
   On `KeyringNotHeld` or `NotEnrolled` it runs `settle` and
   `moved_to`; a `settle` that errors leaves the phase. The reply stays
   the refusal it was.
5. `closing` rebuilds the lifecycle without migrating (row 4), so after
   `application.into_account().close()` nothing can fail.
   `the_server_signed_this_device_out`'s empty-session arm and the
   comments that describe a session left holding nothing go.
6. `Held::Moving` stays as the placeholder inside one statement;
   `lost()` stays for that defect and for `dispatch`'s line 166.

Shell (after `B205`):

7. `OpeningScreen` sends `Open` again on its own after
   `CoreRefused(SecureStoreUnavailable)`, after 1 s and 3 s, showing
   "Opening your account…" and a line that the keystore is slow and it
   is still trying; the third refusal shows today's sentence and both
   buttons. `Try again` then sends one `Open` per press. A screen
   disposed during a pause sends nothing more. The pause values are
   restated in `lib/auth/` with a pointer to the start route's;
   `main.dart` is not edited for this.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/session.rs:
  open, closing, the drop's empty arm; comments on Held::Moving,
  the_server_signed_this_device_out and lost
core/crates/keepclone-core/src/enrolment.rs:
  a handing-back open_account under the wrapper; a non-migrating
  constructor for the way back (cfg as its one caller's, see Risks)
core/crates/keepclone-core/src/account.rs:
  open_with's path hands the Storage back
core/crates/keepclone-sync/src/engine.rs:
  SyncEngine::new's path hands the storage back
core/crates/keepclone-core/tests/session.rs:
  the core claims below
core/doc/architecture/account.md:
  "The phases a session puts in front of the ladder": what a refused
  open leaves
core/doc/architecture/application-api.md:
  the phase diagram's Open edge, the Start/Open read list ("two
  secret-store reads per launch" gains the refused-open re-read)
mobile/lib/auth/opening_screen.dart:
  the quiet retries
mobile/test/auth/opening_screen_test.dart:
  the shell claims below
mobile/doc/architecture/auth.md:
  line 403's row (names B040 as unfixed) and the SC diagram's
  OpeningScreen line
mobile/doc/slices/auth/auth.md:
  opening_screen.dart's line, if it no longer says what the file does
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Core steps 1-6, with a test per claim:
   - a keychain that does not answer (and one that refuses) during
     `Open`: the refusal is that `Failure`, the phase stays `Enrolled`
     with no `PhaseChanged`, and once the keychain answers, `Open` on
     the same session opens the account;
   - a first sync ending in an error: `Open` is refused, and once the
     server answers normally `Open` on the same session opens;
   - a keyring entry that does not decode: refused, and the same
     session opens once the entry is good again;
   - after a refused `Open`, `SignOut` on the same session succeeds and
     leaves neither entry and no records;
   - an `Open` refused because the keyring entry is gone ends in
     `NoAccount { cause: None }`, and because the token is gone in
     `NoAccount { cause: SignedOut }`, each with one `PhaseChanged`;
   - none of these sessions ever answers "the session is holding no
     database".
3. Core docs and comments.
4. Shell step 7, with a widget test per claim:
   - one `SecureStoreUnavailable`, then success: no sentence and no
     button is ever drawn, and exactly two `Open`s were sent;
   - three in a row: exactly three `Open`s, then the sentence and both
     buttons; `Try again` sends exactly one more;
   - any other refusal: the sentence at once and one `Open`;
   - the screen leaving during a pause: no further `Open`.
5. Shell docs.
6. The product checks below.

## Boundaries

- **No core message changes** (`application/messages.rs`), no edit to
  `core/bindings/` and no regeneration of
  `mobile/packages/keepclone_core/`. If one turns out to be needed,
  stop and say so: it would have to run after `F154` and `T061`, which
  both regenerate.
- **`mobile/lib/main.dart`, `mobile/lib/start_screen.dart`,
  `mobile/lib/core/bridge_core_client.dart` are not touched.** The
  start route and a core that never started are `B049`, `B176` and
  `B177`'s; this task begins after `Start` has landed.
- **The opening screen's `Sign out` is not changed here** beyond what
  rebasing onto `B205` needs; its confirmation is `B205`'s.
- **`Open`'s contract stays**: open and first sync are one command, an
  offline or signed-out first sync is an outcome, not a refusal
  (`application-api.md`). Row 2 is not decided here.
- **`Start` keeps its two reads per launch**; the only new read is
  `settle` after an `Open` refused for a missing entry.
- **The public signatures of `Enrolment::open_account`,
  `Account::open`, `Account::open_with` and `SyncEngine::new` stay**;
  their callers in tests are not rewritten for this task.
- **`dispatch`'s `lost()` at session.rs:166** (a parked command with no
  reply) is not this task's.
- `frontend/` is not read for this.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No phone or emulator step is required: a keychain that answers late
cannot be produced on demand, and every claim above runs over the
fakes.

Assumptions about the tree at `d212fdda`:

- `Held::Moving` is assigned only in `open` (session.rs:398) and
  `closing` (:591).
- `open_account`'s one caller in `src/` is `Session::open`; the rest
  are tests (`tests/enrolment.rs`, `session.rs`, `account_keys.rs`,
  `application_account.rs`, `live_account.rs`).
- `FakeSecureStore` (`tests/support/mod.rs`) can refuse reads and stop
  refusing, and can have an entry put or removed; the sync crate's fake
  server answers a chosen status (`answer_every_request_with`), and a
  status outside the sync wire's known ones makes the first sync an
  error, not an outcome (`keepclone-sync/src/http.rs:166`).
- `B205` is done before this starts, and `opening_screen.dart` then has
  a confirmation in front of `_signOut`.

## Risks

- **The wasm build.** `enrolment.rs` compiles for the browser, and a
  new constructor only the native session calls is dead code there
  (`account.md`, "The lifecycle compiles for the browser"). The wasm
  clippy line above is what shows it; `Enrolment::storage` shows the
  `cfg` the existing case uses.
- **A peer id minted and then dropped.** If `SyncEngine::new` fails
  after `peer::read_or_mint` wrote, the retry must read the same id,
  not mint a second (`document.md`, "A peer id is minted once per
  device"). A retry after a failure there shows it.
- **The re-read after a missing entry can itself fail.** Then the phase
  stays `Enrolled` and the reply is the original refusal; a test that
  forces both shows nothing is announced.
- **Retries stacking.** A `Try again` pressed while a quiet retry is
  pending would send two `Open`s at once; the buttons are not drawn
  during the pauses, which the three-refusal test shows.
