# Plan

> **How this task is worked.** It is executed in an isolated harness
> worktree that does **not** sit beside the store, so `.cairn/roady.yml`'s
> `store: ../roadmap` resolves to nothing. Every read runs as
> `roady task path T026 --roadmap {keepclone}/roadmap`.
> The executor runs **no** status-writing roady command (`task start`,
> `task ready`, `task review`, `task accept`) and commits **nothing** in
> the store — the lead does both from the checkout beside it. The task
> branch is the executor's:
> `git switch -c feat/T026-http-through-the-core-facade main`.
> **If the permission system refuses a git command, stop and report it**
> rather than finding another route.
>
> **Disk is what limits this machine, not CPU.** Build one `core/target`,
> never a second, and report `du -sh core/target` in `50-result.md`.
> Bring the compose stack up **only** with `-p` and moved ports (below);
> never `docker compose up --build` without `-p`, which replaces the
> machine-wide stack every other worktree runs against.
>
> **`F108` and `F109` are executing right now on their own branches** and
> append to the same two files. Keep every shared hunk an append at the
> end of an enum or a single line at a named place; see *The footprint
> for parallel work*.
>
> **Read before the first edit**: `cairn context` on
> `core/crates/keepclone-core/src/enrolment.rs` and on
> `src/application.rs`, which name the three traps this task works
> inside — the keyring in the keychain before the server hears of it,
> the lifecycle compiling for the browser (`account.md`), and the card
> diff (`application-api.md`). Then `core/doc/architecture/account.md`
> and `application-api.md` whole.

---

# Open to veto

The choices preparation made that a maintainer might overturn. Each is
argued where it belongs below; this list is the index, and the first
entry is the one the rest hangs on.

```yaml
one session type in front of Application, with three explicit states:
  Session<S, H, C> owns what the device holds and hands every command
  to one dispatch. Phase is NoAccount -> Enrolled -> Open; a command
  that does not fit the phase is refused, not attempted. The
  alternative — a second vocabulary for the time before an account is
  open — gives a shell two APIs and the bridge two entry points, which
  is what the message-shaped rule exists to prevent
the phases are NoAccount, Enrolled, Open, and the refusal is
AccountNotOpen where the brief said Locked:
  there is no lock in this product. Nothing gates an enrolled device
  from opening its account — the passphrase is asked of a NEW device
  adopting the account's keys, never of this one (`account.md`, "the
  passphrase changes no key"), and `doc/encryption.md` says a biometric
  gate is not built. `Locked` would be a promise the code does not
  keep. `Enrolled` is where a gate would later go, and the name would
  not have to change
Application::dispatch does not move:
  Session::dispatch is a NEW entry point that delegates. F108's and
  F109's tests drive `Application` directly and keep compiling
  unedited; F110 drives `Session`. This is the whole of the
  rebase-friendliness answer
Start settles the phase and raises PhaseChanged:
  F107's `Start` already means "the shell is (re)starting". Widening it
  to re-read what the device holds costs no reply shape — `Started` is
  unchanged — and it is where the one secret-store read per launch
  belongs. The alternative is an async constructor, which makes F110's
  actor thread answer a failure before it has a session to dispatch to
PhaseChanged carries its phase, where StatusChanged carries nothing:
  F107's precedent is a payload-free event, because a shell asks for
  the status it was going to redraw anyway. A phase is different: it is
  a three-value enum a shell ROUTES on, and a payload-free event costs
  a round trip on every route change. Cost: one place where the two
  events are not alike
a server-side sign-out drops the token and lands on NoAccount, keeping
the keyring and the records:
  it is what the Dart client does (`AuthService.signOutAfterRevocation`
  clears the session store alone, deliberately keeping both, because
  unsynced work exists nowhere else and the keyring is the only thing
  that reads it). The session does it itself on seeing
  `Failure::SignedOut` or `PassOutcome::SignedOut`, rather than waiting
  for a command, so `F109`'s `AccountState::SignedOut` and a refused
  call reach the same place. Cost: a sync pass can change the phase
a secret in the vocabulary is a SecretString and never a String:
  which is what makes every `{:?}` of a Command or a Reply safe,
  including the one in `not_a_write` and every one written later. The
  alternative — auditing each print site — closes today's leak and not
  tomorrow's. `SecretString` gains a hand-written `Serialize` beside
  its hand-written `Deserialize`; it must cross the wire to be useful
not_a_write names the variant only, cut from the derived Debug:
  two lines and no per-variant table, so F108 and F109 owe it nothing
  when they add variants. It is belt-and-braces over the rule above,
  which is the real guarantee
the ports are given once, where the Session is constructed:
  `Session::new(storage, secrets)` takes `NativeHttp` and `SystemClock`
  by default and `new_with` takes them by name. That is T026's original
  gap closed: a native binding names `keepclone-core` and nothing
  behind it. The defaults are safe only because `Session` is behind the
  same native `cfg` as `Application` — see Risks
H, C and S are all Clone:
  the session rebuilds an `Enrolment` when it leaves the open phase, so
  it keeps its own copy of each port. `NativeHttp` derives `Clone`,
  `FakeSecureStore` derives `Clone`, and every real store is a handle.
  Cost: `SecureStore` implementers must be `Clone` where a Session
  holds them. Nothing in the trait changes
Open bootstraps, so there is no Bootstrap command:
  `Enrolment::open_account` already runs `Account::bootstrap()` as it
  opens, and F101 left "bootstrap is the call a freshly enrolled device
  makes". `Reply::Opened { bootstrap }` carries how it went, and offline
  is one of those outcomes rather than a failure
one `secret` field for a passphrase and a recovery code:
  `KeyringVault.unlock` tries both wraps and the Dart screen has one
  field, labelled "Recovery code or passphrase". A shell that had to
  choose would be guessing which the account has
the API keys are this unit's, the devices are F109's:
  F109's vocabulary already carries `Devices`, `RenameDevice` and
  `RevokeDevice` and nothing of `/auth/keys`. The keys go with the
  recovery kit, which mints one every time it is shown
one facade method is added: Account::restore_key_material():
  F103 built the repair only for a device that is NOT yet enrolled
  (`Enrolment::restore_keys`). The Dart account screen offers it to a
  device that IS signed in — `AccountKeysService.restoreFromThisDevice`
  over `POST /account/key-material:restore` with the device token — and
  `F111` ports that screen. Without it that button has no command. It
  is ~20 lines over `Account::send`, beside `key_material()`
a store that cannot be reached at construction is an error, not a
phase:
  `Session::new` returns `Result`, as `Enrolment::new` does, and a
  keychain that is unavailable comes back as one. The shell's answer is
  Dart's `StorageUnavailableApp` shape, which is F111's. A fourth phase
  for it would put a platform outage in the routing enum
```

---

# Analysis

## What the facade has, and what has no command

`F103` built the whole lifecycle and proved it against a live server.
None of it is reachable as a message.

```yaml
core/crates/keepclone-core/src/enrolment.rs (739):
  Enrolment<H, S>::new(storage, http, secrets)  -> migrates the database
  server_info(base_url)          -> ServerInfo { service, api_version,
                                     min_api_version, registration_open }
  create_account(base_url)       -> CreatedAccount { account_id,
                                     api_key: SecretString }
  enrol(base_url, api_key, secret: Option<&str>) -> Enrolled
  restore_keys(base_url, api_key)                -> Enrolled
  sign_out()                     -> both entries removed, every table
                                    emptied; the server is not told
  into_storage()                 -> Storage
  open_account(app_version, clock) -> OpenedAccount { account,
                                      bootstrap: PassOutcome }
  EnrolmentError: 18 variants, every one a different thing to say
core/crates/keepclone-core/src/account/keys.rs (233):
  has_passphrase(), set_passphrase(current, new), remove_passphrase(current)
  recovery_kit() -> RecoveryKit { server_url, api_key, recovery_code }
  recovery_kit_saved(), mark_recovery_kit_saved()      <- F109's
  key_material(), opened_material(), replace_key_material()
core/crates/keepclone-core/src/account/devices.rs (140):
  api_keys() -> Vec<ApiKeyListing>, mint_api_key() -> MintedApiKey,
  revoke_api_key(id) -> bool
  devices(), revoke_device(row_id)                     <- F109's
core/crates/keepclone-core/src/account.rs:
  Account::close(self) -> Storage                      <- already there
  Account<H = NativeHttp, C = SystemClock>
core/crates/keepclone-core/src/device.rs (96):
  device_id(), account_settings_id(), server_base_url() — the readers a
  phase is derived from
core/crates/keepclone-core/src/ports.rs (60):
  SecureStore, DEVICE_TOKEN_ENTRY, KEYRING_ENTRY, SecureStoreError
core/crates/keepclone-core/src/secret.rs (54):
  SecretString — Debug is a placeholder, bytes wiped on drop,
  Deserialize by hand and NO Serialize
```

**The one thing the facade is missing** is the authenticated repair: a
device already on the account putting key material back. `Enrolment::
restore_keys` does it as part of an enrolment; `Account` has no
counterpart, and `frontend/lib/auth/presentation/account_screen.dart`'s
"Put this account's keys back" is exactly that call.

## What `Application` is, and where the lifecycle cannot live

```yaml
Application<H: Http, C: Clock + Clone> { account, views, next_view }
  new(account)                  <- an OPEN account is the precondition
  dispatch(command_id, Command) -> (Reply, Vec<CoreEvent>)
  into_account() -> Account<H, C>
```

Every lifecycle act happens before that precondition holds. So the
vocabulary needs a state in front of `Application`, not beside it.

## Where the phase is actually written down

Nothing in the core says "this device is enrolled". The Dart gate reads
two things and derives it (`frontend/lib/app.dart`):

```dart
final keyring = session == null ? null : widget.authService.keyring;
if (session == null || keyring == null) return LoginScreen(...);
```

The core's three equivalents are the `KEYRING_ENTRY` and
`DEVICE_TOKEN_ENTRY` in the secret store, and `account_settings_id` in
`meta`. A device holding all three is enrolled; a device missing any one
of them is not, which is also what a keychain that lost the keyring
looks like — and Dart treats that as not-enrolled too.

## What the shell will ask for, read off the screens

`frontend/lib/auth/presentation/` is the specification. Every action on
it, and what the core already answers:

```yaml
login_screen.dart:
  Test connection    -> server_info; the screen compares this build's
                        api_version against info.min_api_version and
                        renders a version floor INSTEAD of the form
  Connect device     -> enrol(url, api_key, secret) — one field for
                        both secrets
  Create account     -> create_account then enrol with no secret, then
                        the recovery kit, shown before anything else
                        because it is the only moment the key exists
  refusals rendered  invalid_api_key, registration_closed,
                        account_has_records, upgrade-required FIRST so a
                        426 never reads as a bad key, and one unlock
                        message covering wrong secret / no secret /
                        another device won the race
passphrase_screen.dart:
  hasPassphrase on open, set / change / remove; no_key_material has its
  own sentence, and a null status code (offline) another
account_screen.dart:
  Put this account's keys back — only while keysMissing; Sign out
recovery_kit_banner.dart + _dialog.dart:
  Show my kit -> mint a key + this device's recovery code
devices_screen.dart:
  devices, rename, revoke  <- F109's;  api keys, mint, revoke  <- ours
```

`_checkAccountKeys()` — what raises the keys-missing banner — is the
same round trip as `hasPassphrase`. One command answers both.

---

# Implementation Strategy

## The session, drawn

```text
SC  the session's phases, what each takes, and what moves between them

  Session::new(storage, secrets)          ports given once, here
        │                                 (NativeHttp + SystemClock by
        ▼                                  default; new_with names them)
  ┌─────────────────────────────────────────────────────────────────┐
  │ NoAccount                                                        │
  │   no keyring, or no token, or a database bound to no account     │
  │   takes  Start · Phase · ServerInfo · CreateAccount · Enrol ·    │
  │          RestoreKeysAndEnrol · SignOut (a no-op that succeeds)   │
  │   every other command -> Failure::NoAccount                      │
  └───────────────┬──────────────────────────────────▲───────────────┘
                  │ Enrol | RestoreKeysAndEnrol      │ SignOut
                  │   -> Reply::Enrolled             │   (entries gone,
                  ▼                                  │    tables emptied)
  ┌─────────────────────────────────────────────────────────────────┐ │
  │ Enrolled                                                         │ │
  │   keyring + token held, database bound; the Account is not open  │ │
  │   takes  Start · Phase · ServerInfo · Open · SignOut             │ │
  │   an account command   -> Failure::AccountNotOpen                │ │
  │   Enrol again          -> allowed: it is how a device moves      │ │
  └───────────────┬──────────────────────────────────────────────────┘ │
                  │ Open { app_version }   (opens AND bootstraps)      │
                  ▼    -> Reply::Opened { bootstrap }                  │
  ┌─────────────────────────────────────────────────────────────────┐ │
  │ Open                                                             │ │
  │   Application<H, C> owns the Account                             │ │
  │   takes  every F107 / F108 / F109 command, delegated unchanged   │ │
  │     plus Passphrase · SetPassphrase · RemovePassphrase ·         │ │
  │          RestoreKeys · RecoveryKit · ApiKeys · MintApiKey ·      │ │
  │          RevokeApiKey · SignOut                                  │ │
  │   Open again           -> Failure::AccountAlreadyOpen            │ │
  │   Enrol                -> Failure::AccountAlreadyOpen            │ │
  └───────────────┬──────────────────────────────────────────────────┘ │
                  │                                                    │
                  ├─ SignOut ──────────────────────────────────────────┘
                  │
                  └─ the server said SignedOut  (a refusal, or a pass
                     that ended SignedOut)
                       the token entry alone is removed; the keyring and
                       every record stay, because unsynced work is
                       nowhere else and only the keyring reads it
                       -> NoAccount, announced by PhaseChanged
```

Every transition raises exactly one `CoreEvent::PhaseChanged { phase }`,
and a command that changed nothing raises none.

## The vocabulary this adds

Every one of these is a **new variant or a new type**. No existing
variant changes shape, no field is added to one, and `messages.rs` stays
free of `cfg`, of `usize`, of `u64`, of `Range` and of any document
import. It gains one import: `crate::secret::SecretString`, which is
itself free of all of those.

```yaml
Command:                                  # additive
  Phase
  ServerInfo          { base_url: String }
  CreateAccount       { base_url: String }
  Enrol               { base_url: String, api_key: SecretString,
                        secret: Option<SecretString> }
  RestoreKeysAndEnrol { base_url: String, api_key: SecretString }
  Open                { app_version: String }
  SignOut
  Passphrase
  SetPassphrase       { current: Option<SecretString>,
                        passphrase: SecretString }
  RemovePassphrase    { current: Option<SecretString> }
  RestoreKeys
  RecoveryKit
  ApiKeys
  MintApiKey
  RevokeApiKey        { key_id: String }

Reply:                                    # additive
  Phase          { phase: Phase }
  ServerDescribed{ server: ServerDescription }
  AccountCreated { account_id: String, api_key: SecretString }
  Enrolled       { account_id: String, device_id: String }
  Opened         { bootstrap: PassOutcome }        # F107's enum, reused
  Passphrase     { set: bool }
  KeysRestored   { already_restored: bool }
  RecoveryKit    { server_url: String, api_key: SecretString,
                   recovery_code: SecretString }
  ApiKeys        { keys: Vec<ApiKey> }
  ApiKeyMinted   { key_id: String, api_key: SecretString }
  # SignOut, SetPassphrase, RemovePassphrase, RevokeApiKey -> Done

Failure:                                  # additive
  NoAccount                  # a command that needs an account, on a
                             # device that has none
  AccountNotOpen             # enrolled, but Open has not been sent
  AccountAlreadyOpen         # Enrol or Open on an open account
  NotAKeepcloneServer
  RegistrationClosed
  InvalidApiKey
  SecretRequired             # the account has keys and nothing was typed
  WrongSecret                # says nothing more, on purpose
  KeysSetByAnotherDevice
  AccountHasRecords
  KeyringNotHeld
  NoKeyMaterial              # the server lost the row; a repair is the
                             # answer, not a re-enrol
  KeysUnusable
  NoSuchApiKey   { key_id: String }
  SecureStoreUnavailable { message: String }
  SecureStoreRefused     { message: String }
  ServerRefused  { status: u16, error: String }   # kept for a bug report
  # reused unchanged: Offline, ServerUnavailable, UpgradeRequired,
  #                   SignedOut, AccountFull, Internal

CoreEvent:                                # additive
  PhaseChanged { phase: Phase }

the types:
  Phase: NoAccount | Enrolled | Open      # tag = "type", no payload

  ServerDescription:
    registration_open: bool
    api_version: u32                      # what the server speaks
    min_api_version: u32                  # its floor
    this_app_api_version: u32             # keepclone_sync::wire::API_VERSION
    too_old: bool                         # derived here, not in a shell

  ApiKey:
    id: String
    created_at: String                    # as the server timestamps it;
    last_used_at: Option<String>          # nothing in the core parses one
```

Why each shape is the shape it is, for the page:

```yaml
Phase is an enum with no payload:
  a shell routes on it. Anything else it wants — which server, how many
  devices — is a command, and putting it on the phase would make a
  route change a reason to redraw
ServerDescription carries the derived verdict AND both numbers:
  too_old is the branch; the numbers are the sentence ("needs version
  N; this build speaks M"). Two surfaces deriving the floor
  independently is the defect ADR-0032 r7 exists to prevent one layer up
Enrol carries its secret as Option:
  None is a new account or a device that expects to adopt one, which is
  exactly what Enrolment::enrol takes. A missing one where the account
  has keys is SecretRequired, and a wrong one is WrongSecret with
  nothing more said
RestoreKeysAndEnrol and RestoreKeys are two commands:
  they run in different phases and take different things. The first
  joins an account whose server lost its keys, from a device still
  holding the keyring, and needs an api key; the second is the account
  screen's repair on a device already signed in, and needs nothing
Passphrase answers `set: bool` and refuses NoKeyMaterial:
  one round trip serves the passphrase screen and the keys-missing
  banner, which is what the Dart client's _checkAccountKeys does
RecoveryKit is a Reply's own fields and not a struct:
  three fields, and a struct here would collide by name with the
  facade's RecoveryKit for no gain. The precedent is F107's PassOutcome,
  which exists once in the facade and once in the vocabulary
a minted key is not a struct either, for the same reason
the secret-store error is two Failure variants and not Internal:
  Internal is a defect a shell does not branch on. A keychain that is
  unavailable is a state a person can act on — unlock the device, try
  again — and F111 has a sentence for it
NoSuchApiKey rather than a silent success:
  revoke_api_key answers false on a 404, which is what a key revoked
  from another device looks like. A shell refreshing a list wants to be
  told
```

## Where the code lives

Two new production files and two new test files, so the only edits to
files `F108` and `F109` also touch are appends.

```text
src/application/session.rs     Session<S, H, C>, the internal Held enum,
                               the phase read, every transition, the
                               routing and the pre-open commands; the
                               EnrolmentError -> Failure mapping
src/application/lifecycle.rs   the open-account lifecycle commands on
                               Application; the AccountError -> Failure
                               additions this unit needs
tests/session.rs               the phases, the routing, the refusals,
                               the enrolment commands, the secrets claim
tests/live_session.rs          #[ignore]d: the defaulted constructor
                               against a real server. Its `use` lines
                               name keepclone_core and nothing else,
                               which is what proves T026's first gap
                               closed
```

`session.rs` holds the state; `lifecycle.rs` is an arm group on
`Application` exactly like `F109`'s `devices.rs`, because those commands
need the open `Account` the `Application` owns.

## How the session holds what it holds

```rust
pub struct Session<
    S: SecureStore + Clone,
    H: Http + Clone = NativeHttp,
    C: Clock + Clone + 'static = SystemClock,
> { held: Held<S, H, C>, phase: Phase, http: H, secrets: S, clock: C }

enum Held<S, H, C> {
    Closed(Enrolment<H, S>),
    Open(Application<H, C>),
    Moving,                 // only ever between two statements
}
```

The defaults come last because Rust requires it, so `S` is the first
parameter and `impl<S: SecureStore + Clone> Session<S>` is the defaulted
half — the same shape `impl Account { pub fn open(..) }` already has.

Both transitions are ordinary, because the facade already has both
doors:

```yaml
Closed -> Open:  Enrolment::open_account(app_version, clock.clone())
                 then Application::new(opened.account)
Open -> Closed:  Application::into_account().close() -> Storage
                 then Enrolment::new(storage, http.clone(),
                                     secrets.clone())
```

`Account::close(self) -> Storage` is already there (`account.rs:235`),
which is why this costs no facade change. The ports are cloned rather
than moved because a session outlives both doors: `NativeHttp` derives
`Clone` over a `reqwest::Client`, and `FakeSecureStore` derives it over
`Rc<RefCell<..>>` — clones share the entries, which is what the tests
already rely on.

`Held::Moving` is the hole a `std::mem::replace` leaves for the one
statement between taking the old half and putting the new one back. No
command can observe it; a command that somehow did is `Failure::
Internal`, for the same reason `not_a_write` is.

## The phase is settled by `Start`, and moved by five things

Reading the secret store is asynchronous, so the phase cannot be
computed in a synchronous constructor, and an asynchronous constructor
would make `F110`'s actor thread answer a failure before it has anything
to dispatch to. So:

```yaml
Session::new / new_with:   synchronous, Result (Enrolment::new migrates
                           the database). phase starts NoAccount and is
                           NOT announced
Command::Start:            re-reads KEYRING_ENTRY, DEVICE_TOKEN_ENTRY and
                           account_settings_id, settles the phase, drops
                           every open view when the account is open, and
                           answers Started. Raises PhaseChanged when the
                           settled phase differs from the held one
Enrol / RestoreKeysAndEnrol / Open / SignOut / the revocation drop:
                           set the phase from what they did
Command::Phase:            a read of the settled value. It does not
                           re-read the store: a store that changed
                           underneath the process is a shell that
                           restarted, and that sends Start
```

`Start` is F107's command for "the shell is (re)starting", and this is
what a restart has to re-learn. Its reply shape does not change.

## What a lifecycle command costs when the phase is wrong

One table, and it is the whole routing rule:

```yaml
NoAccount:  Start, Phase, ServerInfo, CreateAccount, Enrol,
            RestoreKeysAndEnrol, SignOut        -> run
            everything else                     -> Failure::NoAccount
Enrolled:   Start, Phase, ServerInfo, Open, SignOut, Enrol,
            RestoreKeysAndEnrol                 -> run
            everything else                     -> Failure::AccountNotOpen
Open:       everything but Open, Enrol and RestoreKeysAndEnrol
                                                -> run or delegate
            Open, Enrol, RestoreKeysAndEnrol    -> Failure::AccountAlreadyOpen
```

`SignOut` on a device with no account succeeds and changes nothing:
removing an entry that is not there is not an error, which `ports.rs`
already says, "so a sign-out run twice is a sign-out".

`Enrol` while merely `Enrolled` is allowed on purpose: it is how a
device moves to another account, and `Enrolment::bind` already decides
what that does to the database — a rejoin keeps the records, a move
clears them.

## Secrets: the structural close, and the claim that pins it

Three things travel through this vocabulary that must never reach a log
line, a panic or a `Debug`: a passphrase, a recovery code and an API
key. The device token never enters the vocabulary at all — it goes from
`Enrolment` to the secret store and is never handed out.

```yaml
1. every secret-bearing field in messages.rs is SecretString:
     its Debug prints SecretString(redacted) and its bytes are wiped on
     drop, so a Command or a Reply carrying one is safe to print
     wherever it is printed — today's `{:?}`, and every one written
     later. SecretString gains a hand-written Serialize beside its
     hand-written Deserialize, because it has to cross to be useful
2. not_a_write stops formatting the payload:
     it names the variant only. The name is the derived Debug cut at
     its first space or brace — two lines, no per-variant table, so
     F108 and F109 owe it nothing when they add variants
3. the other producer of Failure::Internal is checked, not assumed:
     `refusal(error)` formats an AccountError or an EnrolmentError with
     Display. No variant of either interpolates a secret — the closest,
     Refused { status, error }, carries what the SERVER said. That is a
     claim to verify in the pass, not a fact to state
4. SecureStoreError's message is the platform's:
     it becomes SecureStoreUnavailable / SecureStoreRefused rather than
     Internal, and account.md says a shell must not put a value it was
     asked to store into that message
```

**The claim the test pins**: no secret handed to a command, and no
secret a reply carries, appears in any string this API produces —
neither the `Debug` of the `Command`, the `Reply` or the `Failure`, nor
the `Display` of any `Failure`, nor the message `not_a_write` builds.
The mechanism is the executor's; what it must isolate is a secret that
was *given* and a secret that was *answered*, because those leak through
different halves.

This is a baseline criterion. A leaked secret fails the task.

## What this unit does not own

```yaml
the devices list, its rename and its revoke:  F109
the settings, MarkRecoveryKitSaved included:  F109
the status, and AccountState on it:           F109. This unit reads
                                              SignedOut off a refusal
                                              and a pass outcome, which
                                              are F107's shapes
revoking this device on the server at sign-out: F105, backlog
every screen, every sentence, the http:// warning: F111
the thread, the mailbox, the sink, the runtime:  F110 and F099
```

---

# The footprint for parallel work

`F108` and `F109` are executing now and append to the same enums.

```yaml
core/crates/keepclone-core/src/application/messages.rs   SHARED
  +15 Command variants, appended after `TrashWindow`
  +10 Reply variants, appended after `Refused` — the enum is internally
      tagged, so position carries no meaning and moving `Refused` would
      break the boundary for no gain
  +17 Failure variants, appended after `Internal`
  +1 CoreEvent variant, appended after `StatusChanged`
  +2 types (Phase, ServerDescription, ApiKey), appended after `Heading`
  +1 `use crate::secret::SecretString;` beside the serde import
  Nothing existing changes shape, is renamed or is reordered

core/crates/keepclone-core/src/application.rs            SHARED
  +2 `mod` lines, cfg'd like the others
  +the new names on the `pub use messages::{..}` list
  +ONE arm in dispatch, immediately after the `Command::SyncPass` arm:
       other if lifecycle::owns(&other) =>
           return self.lifecycle(command_id, other).await,
   so the whole arm group lives in lifecycle.rs and the hunk is one line
  +the not_a_write body (two lines)

core/crates/keepclone-core/src/lib.rs                    SHARED (small)
  +`pub use application::{Phase, Session};`
  F109 appends three facade enums to the same list

core/crates/keepclone-core/src/account.rs                SHARED (small)
  only if restore_key_material needs an AccountError variant that is not
  already there — check first; every kind it can fail with looks present
  (Server, Unreachable, SignedOut, NoKeyMaterial, KeysUnusable). F109
  reshapes AccountStatus in this file, far from the error enum

core/crates/keepclone-core/src/secret.rs                 this unit's
  +a hand-written Serialize

core/crates/keepclone-core/src/account/keys.rs           this unit's
  +restore_key_material(), beside key_material()

core/doc/architecture/application-api.md                 SHARED
  appended sections only
core/doc/architecture/account.md                         this unit's
core/doc/slices/application/application.md               SHARED
  the two new files and the two test files in the map
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md   SHARED
  built_note only. F108 and F109 edit built_note and the diagram's port
  line to drop Image and Lifecycle; this task adds one sentence saying
  the lifecycle is commands over a session. Touch no rationale, no
  alternative, no other field, and not the diagram
doc/toolbox.md                                           SHARED-ish
  the live row names the fourth --test and what it drives
```

**What `F108` and `F109` must do at rebase: nothing.**
`Application::dispatch` keeps its name, its signature and its behaviour;
`Application::new` and `into_account` are untouched;
`tests/application.rs`, `tests/support/two_devices.rs` and their own new
test files are not edited by this task. Whichever of the three is
accepted later re-applies its appends at the end of the same enums and
its own `mod` line — textual conflicts in a known place, not a rewrite.
The one line in `dispatch` is placed after `Command::SyncPass`, which is
where `F109` also adds its async group; if both land, the two lines sit
next to each other and neither changes the other's meaning.

---

# Files to Modify

```yaml
new, the API:
  core/crates/keepclone-core/src/application/session.rs
      Session, Held, the phase read, the transitions, the routing
      table, the pre-open commands, EnrolmentError -> Failure
  core/crates/keepclone-core/src/application/lifecycle.rs
      owns(&Command), the open-account commands, AccountError -> Failure
      for the kinds this unit adds
new, tests:
  core/crates/keepclone-core/tests/session.rs
  core/crates/keepclone-core/tests/live_session.rs

changed — SHARED with F108 and F109; appends only:
  core/crates/keepclone-core/src/application/messages.rs
  core/crates/keepclone-core/src/application.rs
  core/crates/keepclone-core/src/lib.rs
  core/doc/architecture/application-api.md
  core/doc/slices/application/application.md
  doc/adr/0038-one-rust-core-and-a-shell-per-platform.md
  doc/toolbox.md

changed — this task's alone:
  core/crates/keepclone-core/src/secret.rs
      Serialize, by hand, beside the hand-written Deserialize
  core/crates/keepclone-core/src/account/keys.rs
      restore_key_material(): POST to RESTORE_KEY_MATERIAL_PATH with the
      device token, the material built from the keyring this device
      holds; a 409 key_material_exists is already_restored and not a
      failure, as Enrolment::restore_keys already treats it
  core/crates/keepclone-core/src/account.rs   (SHARED with F109)
      AccountError gains only what restore_key_material can fail with
      that is not already there — check before adding anything; every
      kind it needs looks present already, so the likeliest answer is
      that this file is not touched at all
  core/doc/architecture/account.md
      the session's phases, what each refuses, and the sentence about
      what a binding owes a secret extended to the vocabulary
  core/crates/keepclone-sync/tests/support/fake_server.rs
      ONLY if the restore route is not already routed for an
      authenticated caller — F103 added the account and auth routes, so
      verify before editing. If it is edited, the hunk is additive and
      F108/F109 do not touch this file
```

---

# Task Checklist

Four phases. Each ends compiling, green and formatted, with a handoff
entry in `40-log.md` naming what is done and what the next phase starts
from — so a second executor can pick the task up without reading the
diff. **Do not start a phase before the one before it is green.** Run
the whole gate at the end of each phase; run the live test once, in
phase 4.

## Phase 1 — the session, its phases, and the way out

- [x] Establish the baseline: every gate line below, run before the
      first edit, recorded in `40-log.md`.
- [x] `Phase` and `PhaseChanged` in `messages.rs`; `Command::Phase`,
      `Command::Open`, `Command::SignOut`; `Reply::Phase`,
      `Reply::Opened`; `Failure::NoAccount`, `AccountNotOpen`,
      `AccountAlreadyOpen`, `SecureStoreUnavailable`,
      `SecureStoreRefused`.
- [x] `session.rs`: `Session`, `Held`, `new` / `new_with` with the two
      defaults, the phase read, `Start` settling it, the routing table,
      the two transitions.
- [x] The server-side sign-out: a delegated reply that is
      `Failure::SignedOut` or `PassOutcome::SignedOut` drops the token
      entry alone and lands on `NoAccount`.
- [x] Claims to pin in `tests/session.rs`:
      a fresh device is `NoAccount`; a device holding all three things
      is `Enrolled` after `Start`; a device missing any one of them is
      not; an account command on `Enrolled` is `AccountNotOpen` and
      moved nothing; `Open` twice is `AccountAlreadyOpen`; `SignOut` on
      `NoAccount` succeeds; `SignOut` from `Open` leaves neither entry
      and no table; a server-side sign-out keeps the keyring and the
      records and reaches `NoAccount`; every transition raises exactly
      one `PhaseChanged` and a command that moved nothing raises none;
      a view opened before `Start` is gone after it.

## Phase 2 — the way onto an account, and the secrets

- [x] `Command::ServerInfo`, `CreateAccount`, `Enrol`,
      `RestoreKeysAndEnrol`; their replies; the twelve enrolment
      failures; `ServerDescription`.
- [x] `SecretString` gains `Serialize`; every secret-bearing field in
      `messages.rs` is one.
- [x] `not_a_write` names the variant only.
- [x] Verify — do not assume — that no `Display` on `AccountError`,
      `EnrolmentError` or `SecureStoreError` interpolates a secret, and
      record the finding in `40-log.md`.
- [x] Claims to pin:
      the whole `EnrolmentError` set maps to a distinct `Failure` and
      none falls through to `Internal`; a wrong secret is `WrongSecret`
      and says nothing more; `too_old` is true exactly when the server's
      floor is above this build; a `426` is `UpgradeRequired` and never
      `InvalidApiKey`; **no secret given to a command and no secret a
      reply carries appears in any string this API produces** (the
      baseline claim).

## Phase 3 — the open account's lifecycle

- [x] `Account::restore_key_material()` on the facade, and the fake
      server's route if it is not already there.
- [x] `lifecycle.rs`: `owns()`, and `Passphrase`, `SetPassphrase`,
      `RemovePassphrase`, `RestoreKeys`, `RecoveryKit`, `ApiKeys`,
      `MintApiKey`, `RevokeApiKey`; the one line in `dispatch`.
- [x] Claims to pin:
      `Passphrase` answers `set` from the server and not from this
      device; a server with no key material refuses it `NoKeyMaterial`
      rather than answering false; `SetPassphrase` with no `current` on
      an account that has one is `SecretRequired`; the recovery code
      works as `current`; `RemovePassphrase` leaves every other device
      able to open the account; `RecoveryKit` mints a key each time it
      is shown; `RevokeApiKey` on a key that is gone is `NoSuchApiKey`;
      a repair that another device already made answers
      `already_restored`.
- [x] Claims about what this unit does NOT change: F103's ladder, its
      write order and its refusals are exercised by
      `tests/enrolment.rs` and `tests/account_keys.rs` — 45 tests — and
      **those files are not edited and must stay green**. Test only what
      the command layer adds: the mapping, the phase gate, and the
      secrets.

## Phase 4 — the pages, the registry, and the live run

- [x] `application-api.md`: the session, the phases as the chart above,
      the routing table, and why a secret is a type here too.
- [x] `account.md`: the phases beside the ladder, and the binding's debt
      extended from the three facade structs to the vocabulary.
- [x] `application.md` (the slice registry) and `doc/toolbox.md`'s live
      row.
- [x] ADR-0038's `built_note`: one sentence.
- [x] `tests/live_session.rs` against a stack of this branch, and the
      whole gate.

---

# Boundaries

- **`core/bindings/flutter/**` and `core/bindings/wasm/**` are not
  touched and nothing generated is regenerated.** `api.rs` and the
  committed halves are `F110`'s, serial on purpose. The wasm clippy line
  compiles a binding; it does not edit one.
- **`core/Cargo.toml`, `core/Cargo.lock` and `rust-toolchain.toml` do
  not move. No new dependency.** `serde`, `zeroize` and `thiserror` are
  already there for both targets. Nothing here needs a date library —
  which is why an API key's timestamps stay as the server sent them, the
  same call `F109` made for a device's.
- **`frontend/**` is read-only reference.** Not one file under it
  changes. `F117` deletes the tree.
- **`Application::dispatch`, `Application::new` and
  `Application::into_account` keep their names, their signatures and
  their behaviour**, and no existing arm in `dispatch` or `write`
  changes. `F108` and `F109` drive them from their own branches.
- **`tests/application.rs`, `tests/support/mod.rs` and
  `tests/support/two_devices.rs` are not edited.** This task's tests go
  in two files of its own. `tests/enrolment.rs`, `tests/account_keys.rs`
  and `tests/device.rs` are not edited either: they are F103's proof
  that the ladder works, and this task is a layer over it.
- **The devices, the settings and the status are `F109`'s.** Do not add
  `Devices`, `RenameDevice`, `RevokeDevice`, `Settings`,
  `MarkRecoveryKitSaved` or anything on `AccountStatus`; do not touch
  `account/devices.rs`'s `devices()` or `revoke_device()`, and do not
  touch `account/labels.rs`.
- **The editor session is `F108`'s.** Do not touch `NoteOperation`,
  `open_note`, `close_note`, `edit_note` or `refresh_open_notes`, and do
  not raise `NoteChanged`.
- **Sign-out does not tell the server.** `F105` is the task that makes
  it revoke this device, and it is in the backlog. `Enrolment::sign_out`
  keeps exactly the behaviour F103 gave it, including keeping
  `device_id` with the tables it clears.
- **`Enrolment`'s ladder is not re-opened.** `enrol`, `restore_keys`,
  `bind`, `hold`, `put_back`, `adopt`, `open_what_the_winner_stored` and
  the write order keep their behaviour exactly. This task calls them; it
  does not re-decide them. `Enrolment::new`, `into_storage` and
  `open_account` keep their signatures.
- **No existing `Command`, `Reply`, `Failure` or `CoreEvent` variant
  changes shape, name or position**, and `messages.rs` gains no `usize`,
  no `u64`, no `Range`, no `cfg`, no handle, no callback and no document
  import. `F108` and `F109` are appending to the same enums, and a
  reshape is what turns their rebase from a hunk into a rewrite.
- **ADR-0001 is untouched.** Nothing here sends, stores or logs note
  content, and no command carries a note's text.
- **`doc/adr/0038`: edit `built_note` only.** `F108` and `F109` edit the
  same field and the diagram's port line; this task does not touch the
  diagram. Whichever lands second rebases.
- **Nothing is committed in the store and no status is set here.** The
  lead runs `roady task ready T026` and every status command from the
  checkout beside the store.
- One commit on the task branch, `Closes T026` in the footer, proposed
  and never pushed. If the work is cut across two executors, the split
  is by phase with a handoff in `40-log.md`, and the commit is still
  one.

---

# Definition of done

Run from the worktree root unless the line says otherwise.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings
cd core && cargo test -p keepclone-core --test session
cd core && cargo test -p keepclone-core --test application    # F107's, unedited
cd core && cargo test -p keepclone-core --test enrolment \
    --test account_keys                                       # F103's, unedited
cairn arch check      # ten notices today and no more; no error
```

Mechanical lines, each narrow enough that only this task's change moves
it. The executor records each one's answer **before** the first edit.

```sh
# every secret in the vocabulary is a type and not a String. Write no
# doc comment containing one of these literals, or the line reads it
grep -nE "(passphrase|api_key|recovery_code|secret|token): (Option<)?String" \
    core/crates/keepclone-core/src/application/messages.rs      # nothing

# the vocabulary is still plain and target-free
grep -n "usize\|u64\|std::ops::Range\|cfg(" \
    core/crates/keepclone-core/src/application/messages.rs \
    | grep -v "^[0-9]*: *//"                                    # nothing

# no Failure carries a formatted Command any more
grep -n "{command:?}" core/crates/keepclone-core/src/application.rs  # nothing

# the phase is one enum and lives in the vocabulary
grep -n "enum Phase" core/crates/keepclone-core/src/application/messages.rs
                                                                # one line

# a caller with only the facade in scope drives the session
grep -n "^use " core/crates/keepclone-core/tests/live_session.rs \
    | grep -v keepclone_core                                    # nothing

# the ports are named in one place: the session's own defaults
grep -rn "NativeHttp\|SystemClock" \
    core/crates/keepclone-core/src/application/ \
    | grep -v "application/session.rs"                          # nothing

# the bridge did not move
git diff --name-only main... -- core/bindings frontend          # nothing

# the manifests did not move
git diff --name-only main... -- core/Cargo.toml core/Cargo.lock \
    core/rust-toolchain.toml                                    # nothing

# F107's, F108's and F103's test files did not move
git diff --name-only main... -- \
    core/crates/keepclone-core/tests/application.rs \
    core/crates/keepclone-core/tests/support/ \
    core/crates/keepclone-core/tests/enrolment.rs \
    core/crates/keepclone-core/tests/account_keys.rs            # nothing

# the pages know about the session
grep -n "Session" core/doc/architecture/application-api.md
grep -n "application/session.rs" \
    core/doc/slices/application/application.md
```

**The live test is part of this gate**, because this task is the only
one that drives the enrolment ladder through the defaulted ports. Run it
against **a stack of your own**, never the machine-wide one:

```sh
WEB_PORT=9093 BACKEND_PORT=8093 \
    docker compose -p keepclone-t026 up --build -d
cd core && KEEPCLONE_SERVER_URL=http://localhost:8093 \
    cargo test -p keepclone-core --test live_session \
    --test live_account -- --ignored
docker compose -p keepclone-t026 down -v
```

`live_account` runs beside it unchanged, which is what says F103's path
still behaves the same underneath. Take the stack down with `-v`; the
images are shared, the volume is not. If Docker cannot come up here, say
so in `40-log.md` and in `50-result.md` rather than dropping the line.

Then, in `50-result.md`: the output of `du -sh core/target`.

---

# Risks

```yaml
the defaults are safe only behind the native cfg:
  Session<S, H = NativeHttp, C = SystemClock> is behind the same cfg as
  Application, so a browser build never sees it. U010 found the hazard
  this avoids: SystemTime::now() COMPILES for wasm32-unknown-unknown and
  panics when called, so a browser build that took the default would be
  green and dead. When F099 takes the cfg off, the defaults must go with
  it. Write that on account.md beside the port's wasm trap — it is the
  kind of thing that is only found by a person, on a phone
three tasks appending to two files:
  messages.rs and application.rs take appends from F108, F109 and this
  one. Every hunk here is at the end of an enum or at one named line, so
  a rebase is a textual conflict in a known place. What would make it a
  rewrite is reshaping an existing variant, which the boundaries forbid
S: Clone narrows the port:
  a SecureStore held by a Session must be Clone. Every real one is a
  handle and the test fake already derives it, but it is a bound on a
  published trait's users that was not there before. If a shell's store
  cannot be Clone, the answer is an Rc around it in the shell, not a
  change here
the revocation drop closes the account under an open editor:
  a pass that ends SignedOut takes the phase to NoAccount, so an open
  note's session goes with the Application. The records and the outbox
  survive, which is the Dart behaviour, but F108's open-note state does
  not. The claim to check is that nothing is lost that a re-open would
  not bring back
the keychain read at Start:
  two reads of the platform's secret store per launch. On Android that
  is a few milliseconds and it happens once. It is named because a
  phase read per command would not be, which is why Phase does not
  re-read
Account::restore_key_material has no test server route yet:
  F103 added the account and auth routes to the engine's fake server,
  restore among them, but for the enrolment caller. Verify the
  authenticated caller is routed before writing tests against it; if it
  is not, the addition is small and is this task's only edit to a file
  outside keepclone-core
the version floor is derived in two places:
  ServerDescription.too_old is derived from keepclone_sync::wire::
  API_VERSION here; api.rs already derives UpgradeRequired from the same
  constant on every authenticated call. They must not disagree, which is
  what the "a 426 is UpgradeRequired and never InvalidApiKey" claim is
  about
F111's account screen shows more than this unit answers:
  it renders the server address, which this vocabulary does not hand
  out. `device::server_base_url` is already a public reader on the
  facade, so a shell can have it; whether it should be a command instead
  is F111's question and a follow-up, not this task's
```
