# Plan — T035

## Open to veto

Defaults taken under a lead (2026-10-09). Each closes a question that
could have moved the result; the maintainer's veto reopens it.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| V1 | An `Open` whose first sync ends signed out: drop now, or say the delay on the API page (the task's two branches)? | **Drop in the same answer.** The phase goes `Enrolled` → `NoAccount { cause: SignedOut }`, one `PhaseChanged`, none for `Open`. | This is the usual path for a revoked phone and the only one for the 90-day sign-out (ADR-0003): the app was closed when it happened. Today the list says "Everything is synced" or "check the connection", no pass is scheduled, and every restart opens the same way because the token never goes. | Say the delay: a shell can do nothing right with it except send a command to provoke the drop. |
| V2 | What does that `Open` answer? | **`Opened { bootstrap: SignedOut }`, unchanged**, after the `PhaseChanged`. | Offline is already an outcome of `Opened`, not a failure; the opening screen is unmounted by the route before the reply lands (`opening_screen.dart` `_stopWith` checks `mounted`), so no shell change. | `Refused { SignedOut }`: makes one outcome of the first sync a failure of `Open`, and gives the opening screen a branch it never draws. |
| V3 | The drop when the keychain refuses to remove the token entry? | **Still close and move to `NoAccount { cause: SignedOut }`.** The removal is tried again by the next `Open` (V1: the engine's signed_out record ends its first sync) or the next 401. | The server's answer is final; keeping the account open shows a stopped sync as a working one. Nothing is lost: only the token entry was to go. | Stay `Open` and raise nothing (today). Refuse: the drop is not a command anyone sent. |
| V4 | The drop when an open note's seal is refused by the store? | **Go on and drop.** After `T033` every editor session is closed even when a seal is refused; the refused seal leaves the edit stored and due on its cadence, and a signed-out device sends nothing until it joins again, when that time has passed. | The seal only moves a due time; it has no effect on a device that cannot send. | Keep the account open (today): the person stays on a list that cannot sync. |
| V5 | And the `SignOut` the person asked for, refused by a seal? | **Unchanged: it refuses and the account stays open** (`T033`). | A person who asked is told; the server's drop is not asked by anyone. | One rule for both: would make the in-app sign-out empty the tables past a failed seal. |
| V6 | `T031`'s note: the signed-out account's remedy reads `SyncNow`. Change `status.rs`? | **No status code change.** After V1, V3 and V4 no `Status` is answered while the engine records signed_out: the phase leaves `Open` in the answer that recorded it. The API page and the doc on `AccountState::SignedOut` say so; a test pins that `Status` after each path is refused `NoAccount`. | Code for a state no shell can read is dead code; the claim that it is unreachable is what needs a test. | `Remedy::None` for signed out: unreachable code. A new `Remedy::SignInAgain`: a message change and shell words for an unreachable state. Removing `AccountState::SignedOut`: a message change, and the engine still records it. |
| V7 | Is a core message changing? | **No shape changes.** Two doc comments in `messages.rs` change (`Reply::Opened`, `AccountState::SignedOut`); the generator copies doc comments into the Dart, so the binding is regenerated. | `Opened`'s "The account is open" is false for a signed-out first sync after V1. | Leave the doc comment and say it on the API page only: a false doc on the type a shell reads. |
| V8 | Order against tasks in flight? | **`depends_on: [T033]`.** V4 relies on `T033`'s `close_open_notes` closing every session past a refused seal. `T031` is not a dependency: whichever of the two lands second regenerates. | Without `T033`, a refused seal leaves later notes open on a database the drop then gives away. | Run before `T033`: V4 would need `T033`'s fix inside this task. |

## Analysis

What the code does at `aea760ac`.

```yaml
core/crates/keepclone-core/src/application/session.rs:
  open (:366-388):
    open_account -> Application::new -> held = Open
    moved_to(Open)                      -> PhaseChanged { Open }
    (Opened { bootstrap }, events)      bootstrap SignedOut is data only
  delegate (:414-427), arrived (:462-475):
    says_signed_out(reply) || ended_signed_out(events)
      -> the_server_signed_this_device_out
    open is not delegated, so its bootstrap never reaches that check
  the_server_signed_this_device_out (:503-516):
    secrets.remove(DEVICE_TOKEN_ENTRY) refused -> return no events
    closing() refused                          -> return no events
    else held = Closed, cancelled passes, moved_to(left_by_the_servers_drop)
  closing (:542-567):
    close_every_editor refused -> application put back, Err
    (T033: every session is closed before that Err; the doc on `closed`
     changes there)
core/crates/keepclone-core/src/enrolment.rs:502-538 open_account:
  reads keyring and token, opens, runs Account::bootstrap
core/crates/keepclone-sync/src/fetch.rs:34-36 bootstrap,
core/crates/keepclone-sync/src/pass.rs:327, :456-463 stopped:
  a cursor whose account_state is SignedOut ends every pass and the
  bootstrap at once with SignedOut, without the network
core/crates/keepclone-sync/src/http.rs:240-243:
  a 401 records account_state SignedOut in the cursor
core/crates/keepclone-core/src/application/sync.rs:298-306 passes_run:
  no pass scheduled while signed_out
core/crates/keepclone-core/src/application/status.rs:
  health_of ignores account_state SignedOut; a fresh SyncState after
  Open has no failed attempt, so the status reads Healthy unless the
  last pull is over a day old (Blocked, remedy SyncNow)
```

The result today: an `Open` whose first sync meets a 401 leaves the
phase `Open`, the token in the keychain and the engine's record at
signed_out. No pass runs. Every later launch settles `Enrolled` and
opens the same way, answering `SignedOut` from the record. The drop
comes only from Sync now, a command that reaches the server, or the
exit flush when the app is left (`Lifecycle(Background)` is
delegated). The description's Context has the person's steps.

What `B069` left: the shell side is done. `main.dart` `_followed` pops
every route over the notes when a `PhaseChanged` moves the phase off
`Open`; from `Enrolled` nothing is pushed over the opening screen, and
the connect screen draws the sentence from the cause
(`mobile/test/phase_route_test.dart` "a device the server signed out is
told so"). A `PhaseChanged` straight from `Enrolled` to
`NoAccount { SignedOut }` needs nothing new there.

Tests that pin today's behaviour:
`core/crates/keepclone-core/tests/session.rs:785-815`
`a_bootstrap_that_ended_signed_out_drops_with_the_cause_on_the_next_pass`
— its doc names this task and expects the drop on the next pass.

Docs that say less than the code will do:

```yaml
core/doc/architecture/application-api.md:
  :2740-2760  SC "the phases": Open -> Opened { bootstrap }; the drop
              edge leaves only from Open, "a refusal, or either pass"
  :2787-2793  "Both passes carry the token, so both reach that edge"
  :1351-1354  "None for a pass means ... the account is signed out"
  :2931-2933  "Open bootstraps: ... Offline is one of those outcomes"
  the Status section (facts, :1404): nothing on account_state
    SignedOut being unreachable
core/doc/architecture/account.md:369-376
  "The session does this itself on seeing a refusal or a pass that
   ended SignedOut"
core/crates/keepclone-core/src/application/messages.rs:
  :693-697   Reply::Opened "The account is open."
  :1525-1533 AccountState, no word on SignedOut
mobile/lib/auth/opening_screen.dart:7-13 class doc:
  "the account is open either way, and the route moves"
```

## Implementation Strategy

1. **`open` hands a signed-out first sync to the drop.** When the
   bootstrap is `SignedOut`, the session holds the new application,
   does not announce `Open`, and runs the server's drop from
   `Enrolled`, so `moved_to` raises the one `PhaseChanged` to
   `NoAccount { cause: SignedOut }`. The reply stays
   `Opened { bootstrap: SignedOut }` (V2). Every other bootstrap
   outcome is unchanged.
2. **The drop always lands** (V3, V4). A refused removal of the token
   entry does not stop it. A refused seal does not either: the drop
   closes the account past `close_every_editor`'s error, while
   `SignOut` keeps refusing on it (V5). One private path with that one
   difference, not a copy of `closing`. A failure that leaves the
   session holding nothing (`lost()`) stays what it is today.
3. **The test that pinned the delay is rewritten** to the new claim,
   and its doc no longer names a task.
4. **New tests in `tests/session.rs`**, beside the drop's tests
   (:674-1000), claims only:
   - an `Open` whose first sync meets a 401 answers
     `Opened { SignedOut }`, raises exactly one `PhaseChanged`
     (`SIGNED_OUT`) and none for `Open`, leaves the keyring alone in
     the store and the database bound;
   - an `Open` on a device whose engine already recorded signed_out
     does the same with the server answering nothing (no request
     made), and a restart after it settles `SIGNED_OUT`;
   - the server's drop with the keychain refusing every call ends in
     `SIGNED_OUT` with one `PhaseChanged`; once the keychain works
     again, a restart settles `Enrolled` and the next `Open` lands in
     `SIGNED_OUT` with the token gone;
   - the server's drop while an open note's seal is refused
     (`refuse_writes_of`) ends in `SIGNED_OUT` with one
     `PhaseChanged`, and the note's typed text is still in the
     database the drop kept;
   - a `Status` after each of those is refused `NoAccount`;
   - `T033`'s refused-sign-out test still holds unchanged.
   Each new claim is shown red on the unchanged tree in `40-log.md`.
5. **Docs**: the doc comments on `open`, on
   `the_server_signed_this_device_out` and on `says_signed_out` /
   `ended_signed_out` where they list what triggers the drop;
   `messages.rs` `Reply::Opened` (open unless the first sync ended
   signed out, in which case the phase already moved) and
   `AccountState::SignedOut` (never answered to a shell; the phase
   leaves `Open` in the answer that records it); the API page
   passages listed in Analysis (the SC diagram gains the
   `Enrolled` → `NoAccount` edge on an `Open` whose first sync ended
   signed out; the sentence at :1351-1354 keeps "needs a newer app"
   and says why signed out never reaches the schedule); `account.md`
   :369-376; the class doc of `opening_screen.dart`.
6. **Regenerate the binding** (V7) and run the gate.

Rejected on the way:

- **Check the engine's record before opening, and refuse to open.**
  It misses the first 401, which the bootstrap itself meets; one path
  after the bootstrap covers both.
- **A status rung for signed out** (V6).
- **Mobile code for the case**: the route already follows a
  `PhaseChanged` from `Enrolled`; a mobile test would only test the
  fake core.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/session.rs:
  open: the signed-out first sync goes to the drop, Open not announced
  the_server_signed_this_device_out: lands past a refused removal and
    a refused seal; its doc says so
  closing (or a private sibling): the seal's refusal is the one
    difference between the sign-out and the drop
  doc comments on says_signed_out / ended_signed_out where they list
    the triggers
core/crates/keepclone-core/src/application/messages.rs:
  doc comments on Reply::Opened and AccountState::SignedOut — no shape
core/crates/keepclone-core/tests/session.rs:
  the rewritten bootstrap test (:785-815) and the new claims (step 4)
core/doc/architecture/application-api.md:
  :1351-1354, the Status section on account_state, :2740-2760,
  :2787-2793, :2931-2933
core/doc/architecture/account.md:
  :369-376
mobile/lib/auth/opening_screen.dart:
  the class doc only
core/bindings/flutter/src/frb_generated.rs and
mobile/packages/keepclone_core/lib/src/rust/:
  regenerated, never edited by hand
```

## Task Checklist

1. Check the assumptions below against the tree, `T033` landed.
2. Write the claims of step 4; record each one red on the unchanged
   tree in `40-log.md`.
3. `open` hands a signed-out first sync to the drop.
4. The drop lands past a refused removal and a refused seal; the
   sign-out keeps its refusal.
5. Rewrite the old bootstrap test.
6. Doc comments in `session.rs` and `messages.rs`; the API page;
   `account.md`; the opening screen's class doc.
7. Regenerate the binding; run the gate twice.
8. Core and mobile product checks.
9. `grep -rn T035` over the repository, `frontend/` aside, finds
   nothing.

## Boundaries

- **No message shape changes.** No new variant, field, `Failure`,
  `Remedy` or `AccountState` value; `Reply::Opened` keeps its field.
  Only the two doc comments in `messages.rs` move.
- **No change to `status.rs`** (V6). `T031` edits `:59-60` there.
- **`passes_run`'s signed-out arm stays** (`sync.rs:298-306`): it is
  the engine's own guard, and between the 401 and the drop inside one
  call it still holds.
- **The in-app `SignOut` keeps `T033`'s refusal** on a refused seal,
  and empties the tables only when it succeeds.
- **Only the token entry goes on the server's drop.** The keyring and
  every record stay (`account.md`, ADR-0008's split); nothing in this
  task removes a record or the keyring.
- **No change to the engine** (`keepclone-sync`): the signed_out
  record, `stopped` and `set_token` / `rejoin` stay as they are.
- **No mobile code change** beyond the opening screen's class doc and
  the regenerated files. `main.dart`'s route and `B069`'s pops are not
  touched.
- **Do not edit `T033`'s passages**: the doc on `closed`, the comment
  in `Session::start`, `application-api.md` "Leaving an open account
  cancels its passes" (:2795 on, at `aea760ac`). Read them whole after
  the rebase; add to them only what V4 makes false.
- **Do not edit the `Command::Start` row** of "`Start` settles the
  phase" (`application-api.md` :2838 on, at `aea760ac`): `T031`'s
  S19.
- **No ADR is edited.** ADR-0003, ADR-0008 and ADR-0032 stand as
  written; if a change here seems to need one, stop and report it.

## Definition of done

Product checks the paths imply:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
find core/bindings/flutter/src/frb_generated.rs \
  mobile/packages/keepclone_core/lib/src/rust -type f -exec md5sum {} +
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No device check and no live run is part of done: the fake server's
401 is the same bodiless answer the backend gives, and the shell's
side is covered by `phase_route_test.dart`.

Assumptions about the tree, to check before the first edit:

- `T033` has landed: `Account::close_open_notes` closes every session
  and returns the first refusal after the loop.
- `Session::open` is the only place `Reply::Opened` is built.
- Of the commands the session answers itself (`Start`, `Phase`,
  `ServerInfo`, `CreateAccount`, `Enrol`, `RestoreKeysAndEnrol`,
  `Open`, `SignOut`), only `Open` sends the device token to the
  server; `SignOut` only removes entries and clears tables
  (`enrolment.rs:185-190`).
- `Command::Lifecycle` is delegated, so the exit flush already reaches
  the drop.
- `FakeSecureStore::refuse_with` refuses every call, removal included;
  `refuse_writing` refuses writes of one name only.
- No mobile test asserts a `PhaseChanged { Open }` after an `Opened`
  whose bootstrap is `signedOut`; `opening_screen_test.dart` "a
  bootstrap that ended signed out is still not a failure" still holds.
- The doc comment on `Reply::Opened` appears in
  `mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart`.

## Shared with tasks in flight

```yaml
T033 (review; core) — depends_on:
  application/session.rs — the doc on `closed` and the comment in
    `start`; this task changes `open`, the drop and the closing path
    beside them. Rebase on T033 and read `closing` whole.
  tests/session.rs — T033 adds tests near :1797; this task near
    :674-1000.
  application-api.md — T033 :2795 on ("Leaving an open account
    cancels its passes"); this task :2740-2760 and :2787-2793, the
    paragraphs around it.
T031 (ready, after T030; core and mobile):
  application/messages.rs and the generated binding — T031 regenerates
    (S8, S27); whichever lands second regenerates again.
  application-api.md — S19, the Start row under :2838, S23 :1337, S24 near
    :1294; this task :1351-1354 is close to S23/S24.
  account.md — S22 moves :335-344; this task edits :369-376.
  tests/session.rs — S18 at :1463.
  status.rs — T031 edits :59-60; this task does not touch the file.
T034 (being prepared; core):
  possibly tests/session.rs or account_sync.rs for its one test; no
  shared code.
```

## Risks

- **The drop at `Open` raises more than one event.** Cancelled passes
  or a status restate could ride with it. The claim is one
  `PhaseChanged` and none for `Open`; whatever else rides with it must
  not be a `PhaseChanged`.
- **A removal refused for good** (a keychain that never works again):
  every launch opens, lands in `NoAccount`, and the token stays. The
  person sees the sentence each time and can join again, which
  overwrites the token. A removal refused after a drop that came from
  a refusal rather than a pass leaves no signed_out record: an offline
  restart then opens the notes until the next 401. Both are reachable
  only with a broken keychain.
- **A seal refused for good** (a store refusing writes): after the
  drop, the join or the sign-out may meet the same store. Nothing is
  lost; the records keep every operation.
- **The regenerated Dart differs by more than two comments**: a
  generator version mismatch. The md5 gate and the diff show it.
- **The `Enrolled` → `NoAccount` edge confuses a shell** that assumed
  `Opened` means `Open`. The mobile shell follows `PhaseChanged`, not
  the reply (`opening_screen.dart`); the browser shell does not exist
  yet (F099). The API page states it.
