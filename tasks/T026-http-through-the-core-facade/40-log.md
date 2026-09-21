# Log

## The baseline, before the first edit

Every mechanical gate line was run on `feat/T026-account-lifecycle`
cut from `main` at `64e6030`, before any edit.

```yaml
cd core && cargo fmt --check:                    clean (exit 0)
cd core && cargo clippy --all-targets -D warn:   clean (exit 0)
cd core && cargo test:                           clean (exit 0)
wasm32 clippy -p keepclone-wasm:                 clean (exit 0)
cairn arch check:                                10 findings (notices), no error

grep secret-as-String in messages.rs:            nothing
grep usize/u64/Range/cfg( in messages.rs:        nothing
grep {command:?} in application.rs:              ONE hit, application.rs:451
grep "enum Phase" in messages.rs:                nothing
grep NativeHttp|SystemClock in src/application/: nothing
git diff main... core/bindings frontend:         nothing
git diff main... the manifests:                  nothing
git diff main... F103's and F107's test files:   nothing
grep Session in application-api.md:              0
grep application/session.rs in the slice map:    nothing
```

After the change every one of them answers what the Definition of done
says it should, and the `{command:?}` hit is gone.

## What was done, and in what order

All four phases were completed. Phase 1 and Phase 2 were implemented in
one pass over `messages.rs`, because the two phases append to the same
four enums and a second pass would have rewritten the same hunk — the
behaviour and the tests still went in the plan's order, and the tree was
green at each of the phase boundaries.

```yaml
phase 1:  Phase / PhaseChanged / the three phase failures / the two
          secret-store failures; session.rs with Session, Held, new,
          new_with, the phase read, Start settling it, the routing
          table, the two transitions, the server-side sign-out
phase 2:  ServerInfo, CreateAccount, Enrol, RestoreKeysAndEnrol and
          their replies; ServerDescription; the twelve enrolment
          failures; SecretString::Serialize; not_a_write cut to the
          variant name
phase 3:  Account::restore_key_material(); lifecycle.rs with owns() and
          the eight open-account commands; the one arm in dispatch
phase 4:  application-api.md, account.md, the slice registry,
          doc/toolbox.md's live row, ADR-0038's built_note,
          tests/live_session.rs and the live run
```

## The secrets claim

**The test**: `tests/session.rs`,
`no_secret_given_or_answered_reaches_any_string_this_api_produces`.

It drives both halves, because they leak through different places. The
*given* half builds every command that takes a secret with a marker
passphrase and prints its `Debug`; the *answered* half drives
`CreateAccount`, `RecoveryKit` and `MintApiKey` against the fake server,
takes the real key and the real recovery code out of the reply, and
prints the reply's `Debug`. Both haystacks then include the message
`Application` builds for a command that reached the wrong half of it.

**Proved it can fail.** `SecretString`'s hand-written `Debug` was
temporarily changed to `formatter.write_str(&self.0)`. The test failed:

```text
a secret reached a string this API produced:
Enrol { base_url: "https://notes.test", api_key: api-key-1,
        secret: Some(correct-horse-battery-staple-9f21) }
```

The failure names the given half first because that is the first
haystack entry; the answered secrets are in the same assertion loop and
rest on the identical mechanism. The `Debug` was restored immediately
and the test is green again.

**`not_a_write` names the variant only.** It is built from
`variant_name(&Command)`, the derived `Debug` cut at its first space,
brace or bracket. The gate line greps for `{command:?}`, so the helper's
parameter is named `of` — that is why the spelling is `{of:?}` and not a
renamed format argument.

### The three `Display`s, verified variant by variant

Checked by reading every `#[error(...)]` on each enum, not by assuming.
No variant of any of the three interpolates a passphrase, a recovery
code, an API key or a device token.

```yaml
EnrolmentError (enrolment.rs, 20 variants):
  literal, no field:  Unreachable, NotAKeepcloneServer, RegistrationClosed,
                      InvalidApiKey ("that key is not one this server
                      knows" — it does NOT echo the key), SignedOut,
                      SecretRequired, WrongSecret, KeysSetByAnotherDevice,
                      AccountHasRecords, KeyringNotHeld, NotEnrolled,
                      KeysUnusable
  numbers only:       ServerUnavailable{status: u16},
                      UpgradeRequired{min_api_version: u32}
  Refused{status,error}:  `error` is the code out of the API's own error
                      body (api.rs `error_code`) — what the SERVER said,
                      never a client secret
  NotUnderstood{path}:    `path` is an endpoint path constant
  SecureStore/Storage/Device (#[from], transparent):  the three enums
                      below and StorageError/DeviceError, all structural
  Sync(String):       a SyncError's own Display

AccountError (account.rs, 23 variants):
  literal:            Keyring, RecordDeleted, Random, NoSuchNote,
                      NoteNotOpen, Unreachable, SignedOut, SecretRequired,
                      WrongSecret ("that does not open this account" — it
                      does NOT echo the secret), NoKeyMaterial,
                      KeysUnusable, AccountFull
  numbers only:       ServerUnavailable{status}, UpgradeRequired{min},
                      AttachmentTooLarge{size,limit},
                      PictureTooManyPixels{pixels,limit}
  Server(String):     "{status} {refusal.error}" — the server's code — or
                      "the answer to {path} was not understood"
  Record(String):     a SyncError's or DocumentError's Display; structural
  PictureUnreadable{reason}:  the Image port's reason
  BlobNotYetStored / BlobDeleted / BlobAddressMismatch:  content
                      addresses (hashes), which are not secrets
  Storage (#[from]):  StorageError

SecureStoreError (ports.rs, 2 variants):
  Unavailable(String) / Refused(String) — the PLATFORM's message,
  verbatim. It never becomes Internal any more; it becomes
  Failure::SecureStoreUnavailable / SecureStoreRefused. The obligation
  this puts on a shell — never put a value it was asked to store into
  that message — is now written on account.md, in the section on what a
  binding owes a secret.
```

`refusal()` in `application.rs` and `enrolment_refusal()` in
`session.rs` are the only two places an `AccountError` or an
`EnrolmentError` becomes a string, and both only do it in the
`Internal` arm, over the `Display`s above.

## What pins each claim

```yaml
phases and routing:
  a_device_with_nothing_on_it_is_in_the_no_account_phase
  a_device_holding_the_keyring_the_token_and_a_bound_database_is_enrolled
  a_device_whose_keychain_lost_the_keyring_is_not_enrolled
  a_device_whose_keychain_lost_the_token_is_not_enrolled
  a_database_bound_to_no_account_is_not_enrolled_whatever_the_store_holds
  an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing
  every_account_command_on_a_device_with_no_account_says_so
  opening_an_account_that_is_already_open_is_refused
  joining_another_account_while_one_is_open_is_refused
  every_transition_announces_its_phase_once_and_a_still_command_none
  a_view_opened_before_a_start_is_gone_after_it
sign-out:
  a_sign_out_on_a_device_with_no_account_succeeds_and_changes_nothing
  a_sign_out_from_an_enrolled_device_leaves_neither_entry
  a_sign_out_from_an_open_account_leaves_neither_entry_and_no_records
  a_server_side_sign_out_drops_the_token_and_keeps_the_keyring
  a_refused_account_call_reaches_the_same_place_as_a_refused_pass
the way onto an account:
  a_server_is_described_with_the_version_floor_settled_here
  a_server_whose_floor_is_above_this_build_says_the_app_is_too_old
  an_address_that_is_not_a_keepclone_server_says_so
  a_server_below_this_builds_floor_is_an_upgrade_and_never_a_bad_key
  a_wrong_secret_says_nothing_more_than_that
  a_second_device_joins_with_the_recovery_code_it_was_given
  each_way_onto_an_account_can_fail_has_a_refusal_of_its_own
the open account's lifecycle:
  the_passphrase_is_read_from_the_server_and_not_from_this_device
  an_account_whose_keys_the_server_lost_refuses_the_passphrase_question
  a_passphrase_already_in_force_has_to_be_proved_to_be_replaced
  removing_the_passphrase_leaves_every_other_device_able_to_join
  the_recovery_kit_mints_a_key_each_time_it_is_shown
  revoking_a_key_that_is_already_gone_says_so
  a_repair_another_device_already_made_answers_already_restored
secrets:
  no_secret_given_or_answered_reaches_any_string_this_api_produces
the facade alone (live, #[ignore]d):
  the_facade_alone_gets_a_device_from_an_address_to_an_open_account
  the_kit_a_device_shows_is_what_the_next_device_joins_with
```

## Decisions beyond the plan

```yaml
Enrolment::server_info and create_account delegate to two pub(crate)
free functions over the port:
  the routing table lets both run in the Open phase, where the session
  holds an Application and no Enrolment — and building a throwaway
  Enrolment would need the Storage that is inside the open account. The
  two calls need nothing but an `Http`, so `server_info_over(&H, &str)`
  and `create_account_over(&H, &str)` were lifted out and the two
  methods now call them. Same signatures, same behaviour, same errors;
  tests/enrolment.rs is untouched and green

Enrolment gains a pub(crate) storage() accessor:
  settling the phase has to read `account_settings_id` from `meta`
  without giving the database up, and `into_storage` consumes. It is
  behind the native `cfg`, because its one caller is — an accessor
  nothing calls on wasm32 is what `-D warnings` refuses there

Held::Open boxes its Application:
  clippy's large_enum_variant. An open account is ~660 bytes against the
  lifecycle's ~110, and there is one Held per process

Held::Moving doubles as the state a failed transition leaves:
  the plan describes Moving as the hole a mem::replace leaves for one
  statement. `Enrolment::open_account` and `Account::close` both consume,
  so a transition that fails part-way has no database to hand back. The
  session then stays in Moving and every later command answers
  Failure::Internal ("the session is holding no database"). The phase
  gate makes the reachable cases small — Open only runs from Enrolled,
  where the keyring, the token and the binding are all known to be there
  — but it is a real hole. See follow-ups

Reply::Opened { bootstrap: SignedOut } does NOT drop the phase:
  the revocation drop is applied to DELEGATED replies, as the plan says.
  A bootstrap that ends SignedOut leaves the account open and readable;
  the next account command or pass lands the drop. Doing it inside Open
  would have the command answer `Opened` and close in the same breath

the AccountError additions live in lifecycle.rs, not in the shared
refusal():
  widening `application.rs`'s `refusal()` would change what an existing
  arm of dispatch answers, which the boundaries forbid. lifecycle.rs has
  its own four-arm map over the shared one

the dispatch hunk is one arm and takes no command_id:
  `other if lifecycle::owns(&other) => self.lifecycle(other).await,`
  inside the existing `let reply = match`. None of these commands moves a
  record, so none reprojects a view and none needs the id. It is one
  line rather than the plan's two, in the place the plan named

the exhaustive EnrolmentError claim is driven end to end, not unit-tested:
  the crate has no `#[cfg(test)]` module anywhere and the convention is
  integration tests through the real boundary. `each_way_onto_an_account_
  can_fail_has_a_refusal_of_its_own` reaches eleven of them through the
  fake server and a canned one, asserts each is its own variant and that
  none is Internal. KeysUnusable and SignedOut are not in that list:
  SignedOut is pinned by its own test on the refusal path, and
  KeysUnusable needs key material corrupted on the wire, which the shared
  fake server has no knob for. See follow-ups

a CannedServer in tests/session.rs:
  the shared FakeServer hard-codes api_version 1 / min_api_version 1, so
  `too_old` and `NotAKeepcloneServer` cannot be reached through it. A
  four-line `impl Http` answering one canned body covers both, rather
  than editing a file F108/F109 also compile
```

## What the plan got wrong

```yaml
"the fake server's route if it is not already there" (phase 3):
  it is already there. `POST /account/key-material:restore` is routed
  through `authenticated(bearer, |a| a.restore_keys(&body))`, so
  keepclone-sync/tests/support/fake_server.rs was NOT edited

"Session::new_with takes them by name" — the order:
  the plan writes `Session::new(storage, secrets)`; new_with is
  `(storage, secrets, http, clock)`. That is what was built; the plan
  never spelled the argument order out

FakeServer::revoke_token does not reach the sync routes:
  it only guards the account and auth endpoints. A pass therefore cannot
  be made to end SignedOut with it — `answer_every_request_with(Some(401))`
  is what does, which is what the engine's own tests use. Both paths are
  now covered, by two tests

"the twelve enrolment failures" is eleven-plus-one:
  see the decision above
```

## Follow-ups

```yaml
a failed Open or a failed close loses the database:
  `Enrolment::open_account` and `Account::close` consume, so a session
  whose transition fails part-way holds nothing and answers Internal to
  everything after. A `Session` that kept the database location, or a
  facade door that hands the Storage back on failure, would close it.

KeysUnusable has no test through the command layer:
  the shared fake server cannot be made to hand back key material that
  does not decode. A knob on it, or a canned server for the enrolment
  path, would pin the last of the twelve.

F111's account screen wants the server address, which no command answers:
  `device::server_base_url` is a public reader on the facade, so a shell
  can have it; whether it should be a command is F111's question. The
  plan already names this under Risks.
```

## The rebase onto F108

`F108` landed on `main` as `a27ef6e` while this task was executing, so
the branch was rebased onto it and re-gated. One commit, `ac445e2`.

```yaml
application/messages.rs:
  four conflicts, all the same shape — F108's appended variants against
  this task's, aligned by git on the closing brace of the enum after
  them. Both sets kept, F108's first: Command (its editor commands, then
  the lifecycle's), Reply, Failure, and the types after `Heading`
  (F108's Note/Line/Span, then Phase/ServerDescription/ApiKey). Main's
  rustfmt wrapping of the existing Reply and Failure variants is what
  stands
application.rs:
  three. `mod editor;` and `mod lifecycle;` both kept; the `pub use
  messages::{..}` list merged into one carrying both sets; and the
  `dispatch` arm — F108's `Command::AttachmentBytes` arm kept, with this
  task's one `lifecycle::owns` arm after it, both still immediately
  after `Command::SyncPass`
doc/architecture/application-api.md:
  two. F108 rewrote the tail of "The tests" (the editor's claims and the
  two ignored live ones); that version stands whole, and this task's
  section follows it. The "What is built" block at the top merged
  cleanly but read as two notes, so it is one paragraph again: the list,
  the editor, and the lifecycle in front of both
doc/slices/application/application.md:
  two. The file map carries `editor.rs`, then `session.rs` and
  `lifecycle.rs`; the tests line names application.rs,
  application_editor.rs and session.rs, and the four live files
doc/adr/0038 built_note:
  one. F108's sentence about the application API now also names the
  session with three phases in front of it (F107, F108, T026)
lib.rs:
  merged with no conflict
doc/architecture.md:
  no conflict; its index rows for the application API and the account's
  lifecycle, and the two prose paragraphs above them, were brought up to
  date by hand
```

### The two interactions with F108

**A refused inner `Start` is passed through, and the phase stays.**
F108's `Application::start` seals every editor session, so it is now the
half that can refuse. `Session::start` took its answer and threw it
away. It now returns the inner refusal as its own and leaves the phase
where it was — a session that could not be sealed is not one that has
been dropped. The refusal itself cannot be forced through the fakes
(`close_open_notes` fails only on a storage error), so what is pinned is
the reachable half:
`a_restart_drops_the_editor_sessions_and_keeps_the_account_open` —
`Start` answers `Started`, raises no event, keeps the phase `Open`, and
a `Note` on what was held answers `NoteNotOpen`.

**Leaving the open phase closes the editors through the same call.**
`Session::closed()` handed the database over by way of
`Application::into_account().close()`, which drops the editor handles
without closing the notes. Closing a note is what brings the edit it
owes *due*; a dropped session leaves that edit sitting a cadence ahead
of a clock that may never reach it. On the sign-out path the tables go
anyway, but on the **revocation** path the records deliberately stay —
so the work would have been held on the device and never sent.
`closed()` now calls `Application::close_every_editor()` first, and
hands the account back untouched if that fails rather than giving the
database up.

Pinned by
`a_revocation_seals_what_an_editor_holds_open_before_the_account_closes`:
a keystroke made after the last pass, a 401 pass that drops the device
to `NoAccount`, the same device re-enrolling on the keyring it still
holds, and one pass that puts that keystroke on the account — plus the
note still reading it back. The test was made to fail once, with the
`close_every_editor()` call stubbed out, before it was restored.

**The routing table already classified F108's commands correctly.** It
is written over what a command *needs* rather than over a list, so
`OpenNote`, `CloseNote`, `Note`, `Edit`, `Undo`, `Redo`, `HoldCaret`,
`ResolveCaret` and `AttachmentBytes` fall to the same arm every other
account command does.
`every_account_command_on_a_device_with_no_account_says_so` and
`an_account_command_on_an_enrolled_device_is_refused_and_moves_nothing`
now both run over one `account_commands()` list carrying all nine, and
assert `NoAccount` and `AccountNotOpen`.

### The gate after the rebase

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test:                                all green, 0 failures
wasm32 clippy -p keepclone-wasm:           clean
--test session:                            33 passed
--test application:                        27 passed (unedited)
--test application_editor:                 38 passed (unedited)
cairn arch check:                          10 findings, no error
```

Every mechanical line answers as before, now measured against
`a27ef6e`. The live run was not repeated.

## The live run

Taken, on a stack of this branch's own:

```sh
WEB_PORT=9093 BACKEND_PORT=8093 \
    docker compose -p keepclone-t026 up --build -d backend
cd core && KEEPCLONE_SERVER_URL=http://localhost:8093 \
    cargo test -p keepclone-core --test live_session \
    --test live_account -- --ignored
docker compose -p keepclone-t026 down -v
```

Only `backend` was named, so the web image was neither built nor
started; `db` came with it through its dependency. `live_account` 6
passed, `live_session` 2 passed, 0 failed. The stack was taken down with
`-v`. The machine-wide stack and `keepclone-f109` were never touched.
