# Plan — F111: enrolment, opening and the account screens in `mobile/`

Baseline: `c1af3be` (main's tip). Every gate line below was run there.

# Open to veto

Defaults the executor will follow unless the maintainer strikes a row.
Each is a real choice; none needs a fork drawn for it.

| # | Default | Strike it if |
|---|---|---|
| 1 | `lib/auth/` holds the screens flat (`connect_screen.dart`, `opening_screen.dart`, `account_screen.dart`, `passphrase_screen.dart`, `devices_screen.dart`) with `widgets/` under it — the editor's shape, not `data/ domain/ presentation/` | you want the client's three-folder layout even where two of the folders would be empty |
| 2 | **No ChangeNotifier in this unit.** Every screen's view state is its own `State`; there is nothing two widgets share | you want the editor's `OpenNoteEditor` pattern repeated for symmetry |
| 3 | **No new pub dependency.** No form library, no validator package, no `url_launcher` | you want a package; say what it buys |
| 4 | `Phase.enrolled` opens the account **by itself** on arrival; no "Open" button. A failure shows the reason, `Try again`, and `Sign out` | you want an explicit tap before the device opens |
| 5 | An account this device **just created** shows the recovery kit once, as a dialog, right after it opens. Otherwise the kit is a row on the account screen that reads "Not saved yet" while `settings.account.recoveryKitSaved` is false | you want the standing banner instead — it needs a host screen, and that screen is F112's |
| 6 | The sign-out dialog warns in words ("changes that have not reached the server are lost") and **counts nothing**. The count needs the sync surface, which is F115's | you want a number now, and F111 to read `Status` for it |
| 7 | A bootstrap outcome other than `Completed` (offline, unreachable, upgradeRequired) is **not** an open failure: the account is open, the route moves, and showing it is F115's | you want the opening screen to say what the first pass did |
| 8 | Device names and API keys live on **one** screen, `Devices` — as `frontend/` has them — reached from the account screen | you want two screens |
| 9 | The `Passphrase` row on the account screen is always shown; `NoKeyMaterial` from `Command.passphrase` is what raises the "Put this account's keys back" row above it | you want the passphrase row hidden while keys are missing |
| 10 | Strings are ported from `frontend/` verbatim where the flow is the same, and re-worded only where the command vocabulary changed the flow | you want a wording pass in this unit |
| 11 | Wrong secret: no attempt counter anywhere. The core answers `WrongSecret` and counts nothing, so neither does the shell | you want a lockout — it is a core rule and a different task |
| 12 | No `FLAG_SECURE`, no screenshot blocking on the kit dialog | you want the app to refuse screenshots while a secret is on screen (a platform channel, and out of baseline) |

# Decisions for the maintainer

**Taken on 2026-09-21, each as recommended below, and each still a line
the maintainer can strike:** D1 option A (warn about a plain `http://`
address that is not local, and let the person continue — whether the app
offers cleartext at all is `U011`'s, and this unit does not decide it);
D2 option B (the kit is revealed, selectable and has a copy button, as
`frontend/` has it); D3 (the connect screen offers `RestoreKeysAndEnrol`
when the account already has records); D4 (one `account` action on the
open-phase probe, which `F112` re-points).

## D1 — The `http://` warning: what it says, how hard it is to pass, and where the check lives

The one open question the description carries. A person types their
server's address on the first screen; that address is the only place
they can be told before anything is sent.

What is actually at stake, from the user's side: on plain `http://`
over a network they do not control, an eavesdropper sees the device
token and the request metadata — which records moved, how big they
were, how often. **Never the note content** (ADR-0001). So the honest
sentence is not "your notes are exposed"; it is "someone on this
network can see that you are syncing, and can use what they capture to
act as your device".

```text
OD  what the connect screen knows when the warning is decided

  typed text ──▶ Uri.tryParse ──▶ scheme == 'http'
                                       │
                                       ├─ host is loopback / private ──▶ no warning
                                       └─ anything else ──────────────▶ warn
```

| | A — warn, and let them continue (recommended) | B — warn, and make them confirm | C — refuse a non-local `http://` |
|---|---|---|---|
| what the person sees | a caution under the field, always visible while the address is `http://` and non-local; `Test connection` still works | the same caution, and a dialog with `Connect anyway` / `Cancel` before the first request | the address is rejected with the reason and there is no way past it |
| pro | honest, cheap, one widget, no modal in the first thirty seconds of the app | the person cannot miss it; it is one deliberate act | nothing can leak a token by accident |
| con | a person in a hurry scrolls past it | a modal on the very first screen, for a case that is often a homelab on a trusted LAN | ADR-0042 already says a private server is reached by installing a CA; refusing here makes the app unusable for someone who genuinely wants plain HTTP on a LAN they own, and there is no in-app waiver by design |

**Recommendation: A.** ADR-0042 settles that there is no in-app trust
waiver for TLS; it says nothing that forbids plain HTTP, and `F106`
measures the cleartext question separately. A warning that explains and
does not block is the smallest thing that is true.

**Non-local**, recommended reading: loopback (`127.0.0.0/8`, `::1`,
`localhost`), RFC1918 (`10/8`, `172.16/12`, `192.168/16`), link-local
(`169.254/16`, `fe80::/10`) and `10.0.2.2` (the emulator's host route)
are local; everything else, a hostname included, is not. Loopback-only
would warn on every homelab address, which trains people to ignore it.

**Where the check lives.** The core has no verdict for this — no
command answers it, and adding one is a change to `api.rs`, which is
serial (B041's queue). So the classification is a pure function in
`lib/auth/server_address.dart`, table-tested. That is a deliberate,
named exception to "no rule in Dart": it is a caution about text the
person has typed, not a decision about the account. If it ever needs
to grow (a per-server policy, a remembered choice), it goes to the
core. **Strike this and the unit ships with no warning** rather than
with a half-check.

Proposed wording, to be struck or replaced:

> This address is not encrypted. Someone on the same network can see
> that this device is syncing and could use what they capture to act as
> it. They cannot read your notes — those are encrypted before they
> leave. For a server of your own, `https://` with your own certificate
> authority is the fix.

## D2 — How the recovery kit is shown, and whether it can be copied

`Command.recoveryKit` answers a server URL and two `SecretString`
handles. To be written down, they must be turned into Dart `String`s by
`plaintextOf` — that is the one named crossing and it is unavoidable.
The question is the copy button.

Flutter's clipboard API is `Clipboard.setData(ClipboardData(text:))`
and carries **no sensitivity flag** — `flutter/lib/src/services/clipboard.dart:14-23`
and `:34-39`. On Android 13 and later the system shows a preview of
whatever was copied, and there is no way from Dart to mark the item
sensitive. So a "Copy" button puts the recovery code in a system toast
and in every clipboard-history app on the device.

| | A — reveal, select, no copy button | B — reveal, select, and a copy button (what `frontend/` does) | C — reveal only, no selection |
|---|---|---|---|
| the person | reads it and types it into a password manager, or long-presses to select | one tap, straight into a password manager | must transcribe by hand |
| pro | nothing reaches the clipboard through a button this app drew | it is the path a password-manager user actually takes; a recovery code is 24 characters and mistyping it is a real failure mode | nothing leaves the dialog |
| con | a long-press still copies it — `SelectableText` gives the toolbar a copy action, so the gain is smaller than it looks | the Android 13 preview, and clipboard history | people will screenshot it instead, which is worse |

**Recommendation: B, as `frontend/` has it**, and say so on
`mobile/doc/architecture/auth.md` rather than pretending the clipboard
is safe. A: the copy action is reachable anyway through the selection
toolbar, so removing the button buys a step, not a property. C loses
more than it protects.

What the executor must implement either way, as tests:

- the kit is revealed only inside the dialog; the two plaintexts are
  read in the dialog's own `State` and nothing above the route holds
  them
- leaving the dialog (either button, or the route being popped) drops
  them. Dart cannot wipe a `String` — say that on the page rather than
  implying the memory is cleared
- `MarkRecoveryKitSaved` is sent for `I have saved this` and for
  `Copy and close`, and for nothing else

## D3 — What the connect screen offers when the server's keys are missing

`Enrol` against an account whose server lost its key material refuses
with `AccountHasRecords`. There are two devices that can meet this and
they need different things:

- a device that **still holds the keyring** (it was signed in before, or
  was never fully taken off): `RestoreKeysAndEnrol` puts the keys back
  and joins, in one command, and needs only an API key
- a device that does not: nothing it can do; a signed-in device has to
  repair the account first

The core tells them apart — `RestoreKeysAndEnrol` refuses with
`KeyringNotHeld` when this device holds nothing.

| | A — offer it, and let the core answer (recommended) | B — never offer it; tell them to use a signed-in device |
|---|---|---|
| the person | on `AccountHasRecords` a second button appears: "This device still has this account's keys — put them back and join". If it does not, `KeyringNotHeld` says so plainly | reads `frontend/`'s sentence and goes to find another device |
| pro | it is the only path back for a device whose enrolment failed after the keyring write (`account.md`: "the database" and "the token write" failure points leave exactly that state) | one fewer button on the first screen |
| con | a button most people will never see, and pressing it when the keyring is not held costs a round trip | the state `account.md` describes as recoverable is unreachable from the UI |

**Recommendation: A.** The command exists for this and nothing else
reaches it from `NoAccount`.

## D4 — Where the account screen is reached from, while the list is F112's

`Phase.open` belongs to F112 (the notes list). F111 needs the account
screen reachable on a device to be checkable at all.

**Recommendation:** leave `main.dart`'s open-phase probe in place and
add exactly one entry to its action map — `account` — which pushes
`AccountScreen`. It is two lines in the known merge point, and F112
deletes the probe and re-points that push from the list's drawer. The
alternative, routing `Phase.open` straight to `AccountScreen`, would
make F111 and F112 fight over the same route and hide the editor probe
F113 left there.

# Analysis — what is there at `c1af3be`

```yaml
the seam, complete for this unit, and NOT to be touched:
  mobile/lib/core/core_account.dart:   startSession, phase, serverInfo,
    createAccount, enrol, restoreKeysAndEnrol, openAccount, signOut,
    passphraseIsSet, setPassphrase, removePassphrase, restoreKeys,
    recoveryKit, apiKeys, mintApiKey, revokeApiKey
  mobile/lib/core/core_notes.dart:     devices, renameDevice, revokeDevice
  mobile/lib/core/core_sync.dart:      settings, markRecoveryKitSaved
  mobile/lib/core/core_secrets.dart:   secretOf, plaintextOf
  mobile/lib/core/secure_store_adapter.dart:  the keystore, already
    filled by flutter_secure_storage and already wired in main()
  mobile/lib/core/core_client.dart:    CoreRefused(Failure), Sent,
    CoreAnsweredOtherwise; events never carry an error
  every typed method throws CoreRefused for a refusal and CoreUnavailable
    when the actor is not there

main.dart today:
  loads the library, starts BridgeCoreClient over SecureStoreAdapter and
  a database path, and routes on Phase with a _Probe per phase.
  _probeServer ('http://10.0.2.2:8080') and _appVersion ('0.1.0') are
  consts there; the noAccount probe does createAccount+enrol in one tap
  and the enrolled probe does open

test/support:
  FakeCoreClient (answering: or replaying: the golden path) and
  CoreHarness.pump(tester, build). NOT to be touched
  a SecretString can be faked in a test — it is an abstract class with
  dispose()/isDisposed only; test/core/core_secrets_test.dart already
  does exactly that (_AHandle)

docs:
  mobile/doc/architecture.md still says the account screens "arrive a
  unit at a time" and lists the editor among them
  mobile/doc/slices/README.md still opens "Two slices" and has three
```

**The one thing the seam cannot do in a widget test.** `secretOf` calls
the generated `secretFromText`, which needs the core library, and
`fvm flutter test` runs with none. A screen that calls it directly is
untestable. This needs **no change to `lib/core/**` or `test/support/**`**:
one new file in the auth slice, `lib/auth/secret_crossing.dart`, wraps
the two crossings in an injectable `SecretCrossing` whose default is
`const SecretCrossing()` calling `secretOf`/`plaintextOf`; a widget test
passes its own, answering a stub handle. That file is then the only
file under `lib/auth/` naming either crossing, which is a gate line.

# The phases, and which screen draws each

```text
SC  what F111 draws, and what it leaves to a sibling

  main.dart · PhaseRoute — routes on Phase, and on nothing else
        │
   ┌────┴─────────────────────────────────────────────────────────┐
   │                                                              │
 Phase.noAccount                Phase.enrolled              Phase.open
   │                              │                              │
 ConnectScreen                 OpeningScreen                 [F112's list]
  server address + warning      opens by itself on arrival    ── probe today
  Test connection (ServerInfo)  Command.open(appVersion)         + one action:
  too_old  -> a dead end        offline -> still opens           "account"
  registrationOpen -> "Create                                       │
   a new account instead"       refused -> the reason,              ▼
  API key + secret field         Try again, Sign out        AccountScreen
  Connect this device (Enrol)                                 Server row
  AccountHasRecords ->                                        Devices ──▶ DevicesScreen
   RestoreKeysAndEnrol (D3)                                   Keys back (NoKeyMaterial)
                                                              Passphrase ──▶ PassphraseScreen
  Create a new account                                        Recovery kit ──▶ the dialog
   = CreateAccount then Enrol                                 Sign out
   (the kit is shown after
    the first Open — D2/veto 5)
```

The phase is the only thing routed on. `PhaseChanged` moves the route
with no round trip; nothing in Dart decides which phase follows which.

# Implementation strategy

**Port the flow and the phrasing, re-base the calls.** `frontend/lib/auth/presentation/`
is the reference for what each screen says and offers; every rule under
it (`auth/domain`, `auth/data`, `core/crypto`, `core/network`) is the
core's and is not ported. The `AuthService`/`ApiException` layer the
frontend screens call becomes `CoreClient` + `CoreRefused(Failure)`, and
a `switch` on the generated `Failure` replaces the string error codes
(`invalid_api_key`, `no_key_material`) the frontend matched on.

**Screens are dumb about order.** The ladder, the write order, what a
rejoin does to the database, whether the passphrase or the recovery
code opened the keyring — none is re-derived. The screen sends a
command and draws the answer.

**One secret field widget.** `lib/auth/widgets/secret_field.dart`, used
by the connect screen (recovery code or passphrase) and all three
passphrase fields. Its properties are a design point, below.

## Secrets: where a typed string becomes a handle

```yaml
while the field holds it:  a Dart String in a TextEditingController.
                           Unavoidable — the platform hands text over as
                           a String
the one crossing in:       SecretCrossing.of(text) -> secretOf ->
                           secretFromText. Called at the moment the
                           command is built, never earlier
right after:               the controller is cleared (controller.clear())
                           on a successful command and on leaving the
                           screen, and disposed in State.dispose()
the one crossing out:      SecretCrossing.plaintextOf, called only by
                           recovery_kit_dialog.dart, only while the
                           dialog is mounted
never:                     no Command, Reply, Failure or StoreEntry is
                           interpolated into a SnackBar, a Text, a log
                           line or an exception message. A screen
                           switches on the Failure and writes its own
                           sentence; the two Failure variants that carry
                           a platform message (SecureStoreRefused,
                           SecureStoreUnavailable) may show that message
                           and nothing else
logging:                   package:logging only, and no logger in this
                           slice takes a value that came from a field
```

Claims to prove, each a test and not a Risk:

1. a typed secret reaches the core as a `SecretString` and the
   controller is empty afterwards
2. no widget in `lib/auth/` renders a `Command`, a `Reply`, a
   `StoreEntry` or a `StoreWrite` — the refusal paths show sentences the
   screen owns
3. the kit dialog is the only place `plaintextOf` is reached, and what
   it reveals does not outlive the route
4. `MarkRecoveryKitSaved` is sent exactly when the person says they
   saved it

## The secret field's properties — no default taken on trust

Read in the pinned SDK, `~/fvm/versions/3.41.9` (`mobile/.fvmrc`:
`3.41.9`). Every one of these must be set explicitly; the default is
wrong for a secret:

| property | Flutter's default | citation | why it is set |
|---|---|---|---|
| `obscureText` | `false` | `packages/flutter/lib/src/material/text_field.dart:275` | the field must start obscured |
| `enableSuggestions` | `true` | `text_field.dart:279` | a suggestion strip built from a passphrase |
| `autocorrect` | **nullable**, inferred | `text_field.dart:276`, `widgets/editable_text.dart:920` → `_inferAutocorrect` at `editable_text.dart:2193-2196`, documented `editable_text.dart:1061-1064`: *"False on iOS if autofillHints contains password-related hints, otherwise true"* | **on Android it stays `true` whatever the autofill hints** — it must be set `false` by hand |
| `enableIMEPersonalizedLearning` | `true` | `text_field.dart:324`; what it does: `services/text_input.dart:670-675` — *"Whether to enable that the IME update personalized data such as typing history and user dictionary data. This flag only affects Android"* | a typed passphrase entering the keyboard's user dictionary, where it is offered in every other app |
| `smartDashesType` / `smartQuotesType` | derived **at construction** from `obscureText`: disabled while obscured, enabled otherwise | `editable_text.dart:921-924` | **the reveal toggle re-enables them.** Rebuilding the field with `obscureText: false` turns smart quotes back on, and the recovery code's hint is `XXXX-XXXX-…` — smart dashes over a typed `--` is a silently wrong secret. Both are pinned `disabled` |
| `autofillHints` | `const <String>[]` | `text_field.dart:314`; empty means `AutofillConfiguration.disabled` (`editable_text.dart:5165-5169`, `:3936`) | left empty on purpose — a password-manager hint would offer to save the passphrase outside the app |
| `textCapitalization` | `none` (`TextInputConfiguration` default, `services/text_input.dart:528`) | | stated anyway, as `frontend/` does |
| `maxLines` | `1`, and **asserted** for an obscured field — `editable_text.dart:934`: *"Obscured fields cannot be multiline"* | | a recovery code is one line |

Two more facts, for the page rather than the code:

- an obscured, writable field's selection toolbar is `selectAll` and
  `paste` only — no copy, no cut (`editable_text.dart:940-947`,
  `:2643-2645`). **Revealing the field gives it a copy action.**
- `Clipboard.setData` has no sensitivity flag (`services/clipboard.dart:14-23`,
  `:34-39`), so anything copied is visible in Android 13+'s preview.

These belong on `mobile/doc/architecture/auth.md` as a `trap:` block
binding `mobile/lib/auth/widgets/secret_field.dart` — they are exactly
the kind of thing the next reader would get wrong.

## Offline, and the permanent failures

Being offline is an expected state. What each surface does:

```yaml
ConnectScreen / Test connection (ServerInfo):
  Failure.offline -> "Could not reach that server. Check the address,
  and that you are online." The form stays as it was; no dialog
ConnectScreen / Enrol, CreateAccount:
  Failure.offline -> nothing was written, nothing was sent; the same
  sentence and the fields are kept (the secret field included)
OpeningScreen / Open:
  succeeds offline. bootstrap == unreachable is NOT a failure: the
  phase moves to Open and the route follows (veto 7)
AccountScreen / Devices, ApiKeys, RestoreKeys, passphrase commands:
  Failure.offline -> an inline line "Not available offline" with a
  retry, never a red error
Sign out:
  succeeds offline — the core removes the entries and empties the
  tables; revoking the token at the server is best-effort and is F105.
  The dialog says the device will stop syncing and that a revoke may
  not have reached the server
```

Permanent failures, each a design point with a test:

| what happens | what the core answers | what F111 shows |
|---|---|---|
| wrong passphrase or recovery code | `WrongSecret` — and nothing more, on purpose | "That passphrase or recovery code did not open this account." The field is kept and cleared of nothing; **no attempt counter** (veto 11) |
| nothing typed where the account has keys | `SecretRequired` | the secret field is marked required, with the sentence saying either secret works |
| the keystore refuses mid-enrol | `SecureStoreRefused{message}` / `SecureStoreUnavailable{message}` | the platform's own message, and: nothing was written. The phase has **not** moved (`account.md` — the token write is last and the keyring write is first; a failure leaves at worst keys with no session), so the connect screen stays and `Connect this device` can be pressed again. The ladder converges because it tries the keyring this device already holds before asking for a secret |
| the build is below the server's floor | `ServerDescription.too_old` from `ServerInfo` (verdict **and** both numbers), `Failure.upgradeRequired{minApiVersion}` from a command | the connect form is replaced by a dead end naming both versions. **No Dart compares the numbers** |
| `Open` fails part-way | whatever `Failure` it answers | the reason, `Try again`, and `Sign out`. **B040 is not fixed here** — the plan does not attempt a partial-open recovery, and the screen never claims the account is open |
| the server signed this device out | `Failure.signedOut`, or a pass ending there; the core moves the phase to `NoAccount` and announces it | the route changes by itself, to the connect screen. The screen says nothing extra: the person is looking at a sign-in form, which is the message |
| revoking a device that is already gone | `NoSuchDevice{deviceRowId}` | "That device was already removed." and the list reloads |
| revoking this device from the device list | `ThisDeviceCannotBeRevoked` | the tile for `current` offers "Sign out" and routes to the account screen's sign-out, never `RevokeDevice` |
| revoking an API key that is gone | `NoSuchApiKey{keyId}` | "That key was already revoked." and the list reloads |
| the account will take no more devices | `Failure.accountFull` | the sentence, on enrol and on mint |

# Files

## New — `lib/auth/`

| file | why |
|---|---|
| `lib/auth/connect_screen.dart` | `Phase.noAccount`: address, `Test connection`, the `http://` caution, API key, secret, `Connect this device`, `Create a new account instead`, the `AccountHasRecords` second path (D3) |
| `lib/auth/opening_screen.dart` | `Phase.enrolled`: sends `Open` on arrival, draws the failure and the two ways out |
| `lib/auth/account_screen.dart` | server row, devices row, keys-back row, passphrase row, recovery-kit row, sign out, and the sign-out dialog |
| `lib/auth/passphrase_screen.dart` | set / change / remove, over `Passphrase`, `SetPassphrase`, `RemovePassphrase` |
| `lib/auth/devices_screen.dart` | `Devices`, `RenameDevice`, `RevokeDevice`, `ApiKeys`, `MintApiKey`, `RevokeApiKey` |
| `lib/auth/recovery_kit_dialog.dart` | the one place `plaintextOf` is reached; `MarkRecoveryKitSaved` |
| `lib/auth/secret_crossing.dart` | `SecretCrossing` — the injectable wrapper over `secretOf` / `plaintextOf`, the **only** file under `lib/auth/` naming either |
| `lib/auth/server_address.dart` | pure: is this text a URL, is its scheme `http`, is its host local (D1) |
| `lib/auth/widgets/secret_field.dart` | the obscured field and its reveal toggle, with every property above pinned |
| `lib/auth/widgets/refusal_text.dart` | `Failure -> String`, one switch, so no screen interpolates a generated value |
| `lib/auth/widgets/busy_button.dart` | the button-with-spinner `frontend/` has as `_ButtonSpinner`, once |

## New — tests

One file per screen under `mobile/test/auth/`, plus
`test/auth/server_address_test.dart` (a table) and
`test/auth/secret_field_test.dart` (the properties, read off the built
`TextField`). Each screen test drives `CoreHarness` with a
`FakeCoreClient(answering:)` and a local `FakeSecretCrossing`; the
fake handle is the `_AHandle` shape `test/core/core_secrets_test.dart`
already uses, written into the test file that needs it (the shared
fake is not extended — `test/support/` is not touched).

## Modified — the merge points, minimally

| file | the whole change |
|---|---|
| `mobile/lib/main.dart` | `Phase.noAccount` → `ConnectScreen`; `Phase.enrolled` → `OpeningScreen(appVersion: _appVersion)`; one entry `'account'` added to the open probe's action map; `_probeServer` and its two probe actions (`_askTheServer`, `_enrol`, `_open`) deleted; the doc comments naming F111 as "not this unit's" corrected |
| `mobile/test/phase_route_test.dart` | the three tests assert the new routes instead of the probe's strings |
| `mobile/doc/slices/app/meta.yml` | one `may_depend_on: auth` edge, `via` the three screens `main.dart` pushes or routes to |
| `mobile/doc/slices/README.md` | an `auth` row, and the opening line stops saying "Two slices" |
| `mobile/doc/architecture.md` | an index row for `architecture/auth.md`; the tree gains `lib/auth/`; the sentence listing what "arrives a unit at a time" drops the editor **and** the account screens |

## New — docs

- `mobile/doc/slices/auth/meta.yml` and `auth.md`: owns
  `mobile/lib/auth/**`, `mobile/test/auth/**`; `may_depend_on: core`
  via `mobile/lib/core/**`; no other edge
- `mobile/doc/architecture/auth.md`: the phases and which screen draws
  each, where a typed secret becomes a handle and where it comes back,
  the `trap:` block for the field properties above, the `http://`
  caution and where its verdict is decided, and what each refusal shows

# Task checklist

1. Establish the baseline: run every gate line below and record what it
   says before the first edit.
2. `lib/auth/server_address.dart` and its table test (D1's rule).
3. `lib/auth/secret_crossing.dart`; `widgets/secret_field.dart` with the
   pinned properties and its test.
4. `ConnectScreen` and its test: the three steps, the caution, every
   refusal in the table above, `Create a new account`, D3's second path.
5. `OpeningScreen` and its test: opens on arrival, offline still opens,
   a refusal offers `Try again` and `Sign out`.
6. `AccountScreen`, the sign-out dialog, and the keys-back row driven by
   `NoKeyMaterial`; its test.
7. `PassphraseScreen` and its test: set, change, remove, wrong secret,
   `NoKeyMaterial`, offline.
8. `DevicesScreen` and its test: the list, rename, revoke (and the
   current device's tile), API keys, mint, revoke.
9. `recovery_kit_dialog.dart` and its test: the reveal, the copy
   decision the maintainer took, `MarkRecoveryKitSaved`, and that
   nothing above the route holds a plaintext.
10. `main.dart` and `phase_route_test.dart` — the smallest edit that
    routes the two phases and reaches the account screen.
11. The slice registry, the two README/index fixes, and
    `mobile/doc/architecture/auth.md`.
12. Run the gate. Write `50-result.md` with the by-hand list below
    copied into it, unrun and marked as the maintainer's.

# Boundaries

**Not touched, at all** — these are serial files another task is about
to change, and a conflict here costs a sibling unit its branch:

```yaml
mobile/pubspec.yaml            no dependency is added or moved
mobile/lib/core/**             the seam is complete for this unit
mobile/test/support/**         FakeCoreClient, CoreHarness, golden_path
mobile/packages/keepclone_core/**   generated; the core's registry
core/**                        no Rust, no api.rs, no new message
frontend/**                    read-only reference; not edited, not
                               imported, not deleted
```

If a screen turns out to need a message, a field, or a change to the
fake or the harness, **stop and report it** — it goes through F110's
files in another task (B041 is in that queue), not on this branch.

Touched as little as possible, because a sibling unit will touch the
same lines: `mobile/lib/main.dart` (the phase map only — the library
name, the database path, the store and the `BridgeCoreClient`
construction stay exactly as they are), `mobile/test/phase_route_test.dart`,
`mobile/doc/slices/app/meta.yml`, `mobile/doc/slices/README.md`,
`mobile/doc/architecture.md`.

Behaviour that must not change:

- `main()` still loads the library by soname, still passes
  `SecureStoreAdapter()` and the same database path, and still listens
  to `events` **before** `Command.start` is sent
- no Dart holds a key, opens a socket, parses a keyring, or compares an
  API version
- no rule moves into Dart: not the ladder's order, not what a rejoin
  does to the database, not which phase follows which, not what a valid
  passphrase is beyond the length the screen asks for as a courtesy
- nothing outside `lib/auth/recovery_kit_dialog.dart` reveals a secret;
  nothing outside `lib/auth/secret_crossing.dart` names `secretOf` or
  `plaintextOf`
- no `linux/`, `web/` or `ios/` directory appears; no Rust target
  directory is built

Out of scope, named so they are not drifted into: QR enrolment (F030),
biometric lock (F031), onboarding (F029), delete account (F102), the
sync surface and the copy notice (F115), the notes list and settings
(F112), a router (`mobile/CLAUDE.md`: plain `Navigator` pushes), and
fixing B040.

# Definition of done

Every line runs on this machine, from the repository root, spelled as
`doc/toolbox.md` spells it. The right-hand comment is what it said at
`c1af3be`.

```sh
cd mobile && fvm flutter analyze                                  # No issues found!
cd mobile && fvm flutter test                                     # All tests passed! (168 at c1af3be)
cd mobile && fvm dart format .                                    # names no file it changed
cairn arch check 2>&1 | grep "mobile/" | wc -l                    # 0
```

Narrow to this change:

```sh
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l     # 1
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l       # 1
grep -rln "secretOf\|plaintextOf" mobile/lib/auth | wc -l         # 1
grep -rn "package:http\|dart:io\|HttpClient\|Socket(" mobile/lib/auth | wc -l   # 0
grep -rn "flutter_secure_storage\|FlutterSecureStorage" mobile/lib/auth | wc -l # 0
grep -rn "minApiVersion <\|apiVersion <\|apiVersion >" mobile/lib | wc -l       # 0
grep -rn "enableIMEPersonalizedLearning: false" mobile/lib/auth/widgets/secret_field.dart | wc -l  # 1
grep -c "Two slices" mobile/doc/slices/README.md                  # 0
git status --porcelain mobile/pubspec.yaml mobile/lib/core mobile/test/support core frontend | wc -l   # 0
```

And the claims the tests carry, each proved by a widget test that runs
with no core library present:

- every phase routes to its screen, and a `PhaseChanged` moves it
- each refusal in the failure table above shows its own sentence, and no
  generated value is rendered into it
- a typed secret crosses once, as a handle, and the controller is empty
  afterwards
- the kit's plaintext does not outlive its dialog
- `MarkRecoveryKitSaved` is sent only when the person says they saved it
- a non-local `http://` address raises the caution and a local one does
  not

# By hand, for the maintainer — not the executor's gate

The executor builds no APK and there is no phone attached to this
machine. These are carried into `50-result.md` unrun:

1. A real Android keystore refusing, and a device not unlocked since
   boot — that `SecureStoreUnavailable` reaches the connect screen as a
   sentence and the device stays in `NoAccount`.
2. That no typed passphrase turns up in the keyboard's suggestion strip
   or user dictionary afterwards (what `enableIMEPersonalizedLearning:
   false` buys; a widget test cannot see it).
3. With a password manager installed: that no field offers to save the
   passphrase, and that autofill does not fire on the API key field.
4. The Android 13+ clipboard preview when the kit is copied, and what
   it shows.
5. The recents thumbnail and a screenshot while the kit is revealed —
   both are allowed today (veto 12); confirm that is what is wanted.
6. The whole path against a stack of the branch: create an account,
   save the kit, set a passphrase, enrol a second device with the
   recovery code and again with the passphrase, rename and revoke a
   device, sign out, sign back in.
7. A plain `http://` non-local address on a real network: the caution,
   and that enrolment still works past it.
8. The screens at a raised system font scale, in landscape, and in
   both brightnesses.

# Risks

| risk | what would show it |
|---|---|
| The reveal toggle re-enables smart quotes or dashes and a typed recovery code is silently altered | a field test that rebuilds with `obscureText: false` and asserts both `smartQuotesType` and `smartDashesType` are still `disabled` |
| The secret crossing is called on every keystroke rather than at send time, putting handles the core must free on the hot path | the crossing is reached from the submit handler only; a test counts the crossings for a typed secret and expects one |
| `AccountHasRecords` / `KeyringNotHeld` is drawn as a generic error and the only route back from a half-finished enrolment disappears | the connect screen's test drives both refusals and asserts the second button and its sentence |
| The opening screen treats a non-`Completed` bootstrap as a failure and an offline device cannot get past it | a test opens with `PassOutcome.unreachable` and expects the route to move to `Phase.open` |
| `main.dart` drifts beyond the phase map and collides with F112 or F115 at rebase | `git status --porcelain` on the untouched paths, and a diff of `main.dart` that is the phase map and the deleted probe helpers only |
| The `http://` classification grows a special case per environment and becomes a rule in Dart | it is one pure function with a table test; anything it cannot answer goes to the core, not to the function |
