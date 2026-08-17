# Encapsulate the sync scheduler and give the flush preconditions

# Abstract

The periodic flush has no owner, no guard and no log

# Context

The periodic sync is an activity with preconditions that nothing declares
and nothing checks. It runs anyway, because the widget tree happens to
enforce one of them as a side effect.

`_SignedInAppState` holds the interval, the timer, the `ApiClient`, the
`SyncEngine` and the error handling (`app.dart:135-187`). The composition
root is implementing a concern rather than wiring one, and the concern has
no scope of its own in which to state what must be true before a flush may
start.

Four preconditions are live today, and each is either implicit or missing:

- **A session exists.** Enforced only by the gate: `_SignedInApp` is keyed
  `ValueKey(session.token)`, so a session going null disposes the widget and
  the timer with it (`app.dart:86-98`). The guard is real but expressed as a
  widget lifecycle, which is why the sync layer cannot state it, check it,
  or be tested without a widget tree.
- **The keyring is loaded.** Same gate, same reasoning — a device with a
  token and no keys can neither read what it pulls nor seal what it writes.
  This is the one precondition known to be temporary: `F031` (biometric
  lock, v4) drops the keyring from memory deliberately and keeps pulling,
  with `B003`'s quarantine holding what cannot be opened. It is a whole-
  flush guard today only because the codec is built from a non-null keyring
  at construction (`app.dart:91`); the honest decomposition is per activity
  — pull can run without it, push cannot, because sealing needs it. State
  it as a guard the later split can be made in, and do not spread the
  assumption that one keyring answer covers the whole flush.
- **No flush is already running.** Not enforced anywhere. The timer fires
  `unawaited(_flush())` every five seconds regardless, and `SyncEngine.flush`
  has no re-entrancy guard of its own (`sync_engine.dart:44-50`), so a flush
  slower than the interval overlaps itself.
- **The scheduler is still alive.** `dispose` cancels the timer, but a flush
  already in flight runs on against repositories that are being torn down.

The error handling has the same problem, which is where this task started:
`_flush` catches only `ApiException`, so a `SyncCodecException` from encode,
a `StateError` from `settingsRecordId` with no keyring, or anything thrown
in the trash purge loop becomes an unhandled async error with no handler and
no log, every five seconds. That is a policy question about a failed sync,
so it belongs to whatever owns the sync activity — not to a widget state.

Two more callers reach `flush` directly: `account_screen.dart:39` and
`notes_list_cubit.dart:141`. A guard the scheduler owns is only worth having
if it cannot be walked around.

**What changed:** this task was originally "Log unexpected errors from the
periodic flush" — catch `Object` in `_flush` and log at severe. That fix was
correct and is still in here, but it would have written the policy into the
one place the policy should not live. Extracting the scheduler first gives
the logging a home and gives the preconditions somewhere to be declared;
`T014` then has an encapsulated component to integrate with rather than a
widget to edit. The status went back to `backlog` because the prepared
prompt and plan described the narrow fix, and both were removed rather than
left to mislead.

# Goal

Give sync its own scope, as two collaborating components:

- **`SyncModule`** — the feature's module
  (`doc/adr/0022-features-are-modules.md`), and the first one in this
  repository. It builds the feature's parts, takes what it needs from
  elsewhere as constructor arguments, publishes itself through `providers`,
  and disposes what it built. Because its stack cannot exist before a
  session, it also materializes on the authentication state: it assembles
  `SyncApiClient` → `SyncCodec` → `HttpSyncTransport` → `SyncEngine` when a
  session and a keyring exist, releases it when they go, and publishes what
  each flush attempt did.
- **`SyncScheduler`** — scheduling only: the interval, the timer, the
  in-flight guard, the preconditions and the failure policy. It constructs
  nothing.

`app.dart` constructs `SyncModule`, adds its providers and disposes it, and
contains no sync logic: no timer, no codec, no `ApiClient`, no error policy.

# Acceptance Criteria

- `SyncScheduler` owns the interval, the timer, the flush guard and the
  failure policy, and nothing else. Every dependency arrives through its
  constructor; it builds none of them.
- `SyncModule` implements the `Module` interface from
  `doc/adr/0022-features-are-modules.md` — `providers` and `dispose()` —
  and `core/module.dart` is created here, since this is the first module.
  It is the only place the per-session sync stack is assembled and the only
  place sync names what it needs from elsewhere (the auth state, the
  `CryptoSuite`, an injected `ApiClient` factory, the repositories).
  `app.dart` constructs it, adds its providers and disposes it, and holds
  no sync logic; `Aead1SyncCodec` is no longer built there.
- The preconditions are **materialized, not polled**. `SyncModule` derives
  a stream of activations from `AuthService.session`; the scheduler starts
  its loop when one arrives and stops it entirely on suspension, restarting
  the moment the state says it may. The preconditions are explicit in the
  code: a session, a keyring, no flush in flight, not disposed. A tick that
  fails one is skipped, not queued.
- `SyncModule.syncNow()` is the only way to request a flush. `SyncEngine`
  is no longer on the provider context, and `account_screen` and
  `notes_list_cubit` read `SyncModule` instead. A request arriving while a
  flush runs joins it rather than starting a second; a request whose
  preconditions do not hold returns a result that says so, rather than
  throwing or failing silently.
- The keyring guard is written so `F031` can later relax it for pull while
  keeping it for push, without redesigning the component: the activation
  type is that seam. Nothing outside `SyncModule` and `SyncScheduler`
  assumes one keyring answer covers a whole flush.
- On suspension or disposal the scheduler stops scheduling, drops the
  outcome of a flush still in flight rather than reporting or acting on it,
  and its own `dispose()` does not complete until that flush has finished —
  so nothing runs against a released stack. `Module.dispose()` is `void`,
  so `SyncModule` starts that teardown without blocking the widget tree.
- The failure policy lives in one place. An unreachable server stays quiet
  — an expected state in this project, not an error; `ApiClient` turns
  every transport failure into an `ApiException` with no status code, which
  is the discriminator. A 401 is published as a rejection that `SyncModule`
  turns into `signOutAfterRevocation`, and `T014` later deletes that branch
  from here. Every other failure is logged at severe with its error and
  stack, and published.
- Tests exercise both components directly, without a widget tree — which is
  the point of extracting them. They cover: a throwing sync step is logged
  and published rather than swallowed; overlapping ticks produce one flush,
  not two; a session going null stops the scheduling and a session arriving
  starts it; `syncNow` with no session reports the precondition rather than
  throwing.
- `frontend/doc/architecture.md`'s Sync section names both components and
  the preconditions they enforce, replacing its "Today the timer lives in
  `app.dart`" paragraph (`architecture.md:222-226`), which this task makes
  untrue.

# Decisions

Settled with the user on 2026-08-03, during preparation. Nothing here
contradicts an ADR: ADR-0021 already describes the foreground loop as
something that *asks the scheduler to push*, and ADR-0009 leaves the gate a
`ValueListenableBuilder` rather than a route.

The module shape was generalized out of this task the same day and is now
`doc/adr/0022-features-are-modules.md`. `SyncModule` is the repository's
first one, so it also creates `core/module.dart` — read the ADR before
changing what the module owns.

- **Both manual callers route through the module.** Otherwise two of three
  callers walk around the in-flight guard, and `F039`'s exit push has no
  entry point to use.
- **`SyncScheduler`, in `sync/domain/`** — says *when* a flush runs, next to
  the engine that says *what* one does. Not `SyncService`, which invites the
  two to merge back.
- **The module owns the assembly, the scheduler owns none of it.** The
  scheduler was rejected as the assembly point: scheduling is its whole
  concern. The module's constructor is also where the auth → sync and
  crypto → sync dependencies become visible in one place.
- **The `ApiClient` arrives as an injected `ApiClient Function(Uri)`
  factory**, called per session and closed on teardown. This is already the
  codebase's pattern (`auth_service.dart:30-46`). `T014` may later replace
  the factory with one shared authenticated client — a one-constructor
  change here, so neither task claims what the other owns.
- **The link between the two is a stream, and so is what the module
  publishes.** The scheduler subscribes to activations rather than polling
  a getter; `SyncModule` publishes each attempt's result outward, which is
  what `F001`'s indicator will later read. The published type is named for
  what it carries — the outcome of one attempt — rather than a
  level-triggered `SyncState`, which cannot be designed properly until
  `F001` states what it needs to display.
- **The keyring split stays small.** One `flush()` today, with the
  activation as the seam `F031` widens; `SyncEngine` is not split into
  separately callable pull and push steps in this task.

`AuthService.keyring` is a plain getter, not observable. That is sound
today, because it only ever changes alongside the session — but `F031`
drops it independently, and will have to make it observable then. Its
`session` doc comment ("so the widget tree can react") also stops being the
whole story here, since sync becomes its second subscriber.

# Evidence

- `frontend/lib/app.dart:135-187` — interval, timer, client, engine and
  error handling in the composition root
- `frontend/lib/app.dart:86-98` — the keyed gate that is the only thing
  stopping the timer today
- `frontend/lib/sync/domain/sync_engine.dart:44-50` — `flush` has no
  re-entrancy guard
- `frontend/lib/auth/presentation/account_screen.dart:39`,
  `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:141` —
  the two callers that bypass any scheduler guard
- `frontend/lib/auth/domain/auth_service.dart:57-64` — the authentication
  state to react to; `:30-46` — the injected-factory pattern to follow
- `frontend/lib/core/network/api_client.dart:89-94` — every transport
  failure becomes an `ApiException` with no status code, which is what
  makes "offline" distinguishable from "broken"
- `frontend/test/support/test_harness.dart:71-121` — provides
  `SyncEngine` to widget tests, so it moves with the callers
- `F031` and `B003` — why the keyring precondition is the one that will be
  split, and what makes pulling without it safe
- architecture-and-drift-review.md E2 — the original finding
