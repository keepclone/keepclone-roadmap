# Result — F111

`mobile/` has a way in. A person types their server's address, is
cautioned if it is plain `http://` to somewhere that is not local,
tests it, creates or joins an account, watches it open by itself, and
reaches the account's own screens — the devices on it and the keys that
add more, the passphrase, the recovery kit, the repair for a server that
lost its keys, and the way off. No key, no HTTP call and no rule about
the enrolment ladder is in Dart.

## What was built

```yaml
lib/auth/:
  connect_screen.dart       Phase.noAccount
  opening_screen.dart       Phase.enrolled, which opens by itself
  account_screen.dart       reached from the open-phase probe (D4)
  passphrase_screen.dart    set, change, remove
  devices_screen.dart       the devices, and the keys that add more
  recovery_kit_dialog.dart  the one widget that reveals a secret
  secret_crossing.dart      the only file here naming either crossing
  server_address.dart       pure, table-tested (D1)
  widgets/                  secret_field, refusal_text, busy_button

test/auth/:                 101 tests, all with no core library present
docs:                       mobile/doc/architecture/auth.md, the auth
                            slice, and the three index fixes
```

## The decisions, as taken

```yaml
D1-A:  a non-local plain http:// address raises a caution under the
       field and stops nothing. Local means loopback, RFC1918,
       link-local and localhost
D2-B:  the kit is revealed, selectable, and has a copy button; the page
       says plainly what the clipboard costs on Android 13+
D3:    AccountHasRecords raises a second button offering
       RestoreKeysAndEnrol, and KeyringNotHeld says so plainly
D4:    one `account` action on the open-phase probe, which F112
       re-points
vetoes: every row stands as written
```

## Where the plan was departed from, and why

1. **No "Server" row on the account screen.** Nothing in the command
   vocabulary answers the account's base URL — `Reply::RecoveryKit` is
   the only value carrying one, and reading it mints an API key. A
   command or a settings field for it is a change to `api.rs`, which is
   serial (`B041`'s queue), so the row was left out rather than the file
   touched. **This is the one thing F111 needs from a serial file.**
2. **The kit is not shown once, automatically, right after a
   just-created account opens** (veto 5's first half). `Command::
   RecoveryKit` is a `Phase.open` command, and the core raises
   `PhaseChanged` *before* the `Open` reply lands — so the opening
   screen is already being replaced when it could ask. The host for it
   is whatever draws `Phase.open`, which is `F112`'s. The second half is
   built: the account screen's kit row reads "Not saved yet" while
   `settings.account.recoveryKitSaved` is false.
3. **`MintApiKey` is unused.** "Create a key for a new device" sends
   `RecoveryKit`, which mints the key *and* answers the server address
   and this device's recovery code — the three things the other device
   needs, in the one command whose answer the kit dialog already
   reveals. Using `MintApiKey` would have meant revealing a secret
   somewhere other than that dialog.
4. **The API key field is a `SecretField` too**, not a plain one: the
   properties the plan pins are worth having on every field a secret is
   typed into, and it is what makes the by-hand autofill check below
   meaningful.

## What the review added

Accept with follow-ups; nine items, folded into the same commit. Each
has a test that was seen red against the broken line (`40-log.md`).

```yaml
one pop, ever:       the kit dialog sets a flag before its first await
                     and disables both actions, so a second tap inside
                     the write cannot pop the screen underneath. The
                     same shape guards signing out
a core that is not
there:               the three handlers that caught only CoreRefused
                     catch Object now: one fixed sentence, and the row
                     works again. A CoreUnavailable used to leave a row
                     busy for ever with nothing said
a kit that will not
open:                a sentence and a Close, rather than "Opening the
                     kit…" for ever behind a barrier that cannot be
                     dismissed. Nothing of the error is rendered
the second leg:      Enrol refusing after CreateAccount succeeded no
                     longer claims nothing was changed. The screen says
                     the account exists, keeps the key it was handed —
                     a handle, never rendered — and offers to join with
                     it; making a second account is withdrawn until the
                     join lands
the minted key:      the reminder says a fresh key was made and that
                     the older ones work until they are revoked, which
                     is where a growing list gets explained
the probe:           main.dart's probe no longer prints the thrown
                     value — the one live counter-example to "nothing
                     generated is rendered" — and the walk test covers
                     it
what is local:       .local (mDNS), fc00::/7 and a trailing dot join
                     loopback, RFC1918 and link-local
the pinning tests:   a command cannot be sent twice, a screen disposed
                     mid-await writes nothing, the fields are cleared on
                     leave, and every screen is walked refused as well
                     as answered
```

## The gate

```sh
cd mobile && fvm flutter analyze       # No issues found!
cd mobile && fvm flutter test          # All tests passed! (298, was 168)
cd mobile && fvm dart format .         # Formatted 78 files (0 changed)
cairn arch check 2>&1 | grep "mobile/" # nothing
```

```sh
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l     # 1
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l       # 1
grep -rln "secretOf\|plaintextOf" mobile/lib/auth | wc -l         # 1
grep -rn "package:http\|dart:io\|HttpClient\|Socket(" mobile/lib/auth | wc -l   # 0
grep -rn "flutter_secure_storage\|FlutterSecureStorage" mobile/lib/auth | wc -l # 0
grep -rn "minApiVersion <\|apiVersion <\|apiVersion >" mobile/lib | wc -l       # 0
grep -rn "enableIMEPersonalizedLearning: false" \
  mobile/lib/auth/widgets/secret_field.dart | wc -l                             # 1
grep -c "Two slices" mobile/doc/slices/README.md                  # 0
git status --porcelain mobile/pubspec.yaml mobile/lib/core \
  mobile/test/support core frontend | wc -l                       # 0
```

The crossing's way back is named `revealed` rather than `plaintextOf`
so that the third line stays exactly one file; the reason is on
`mobile/doc/architecture/auth.md`.

## The claims, and the test that carries each

```yaml
a typed secret crosses once, as a handle, at send time:
  connect_screen_test "a typed secret crosses once, and the fields are
  emptied", which also asserts nothing crossed while typing
the controller is empty afterwards:      the same test
nothing generated is ever rendered:      no_secret_is_rendered_test walks
  all five screens and the probe, answered and refused, with a handle
  whose toString() IS the plaintext and a Failure carrying it, and
  asserts the kit dialog is the one exception
a command cannot be sent twice:          connect_screen_test and
  passphrase_screen_test, each holding the command open across a frame
a screen disposed mid-await writes nothing:
  connect_screen_test "writes nothing into a screen that has gone"
the fields are cleared on leave:
  connect_screen_test "a field is emptied when the screen goes"
a dialog pops once, whatever is tapped:
  account_screen_test "a second tap while it is saving does not pop the
  screen"
a core that is not there is a sentence, not a dead row:
  three tests, one per handler
the kit's plaintext does not outlive its dialog:
  account_screen_test "does not outlive the dialog that showed it"
MarkRecoveryKitSaved is sent only when the person says so:
  three tests — said, copied, and merely shown
every field property is pinned, reveal included:
  secret_field_test, four tests
the phases route, and PhaseChanged moves them:  phase_route_test
```

Each was also **proved able to fail**: the production line was broken,
the assertion seen red, and the output pasted into `40-log.md`.

## The permanent failures, each a test

```yaml
a wrong secret:                    connect_screen_test, passphrase_screen_test
SecureStoreRefused mid-enrol:      connect_screen_test — the platform's
                                   message, nothing was written, the form
                                   stays and the button can be pressed again
SecureStoreUnavailable mid-enrol:  the same, saying to unlock the device
Open failing:                      opening_screen_test — the reason,
                                   Try again, Sign out. B040 is NOT fixed
a server below the floor:          connect_screen_test — a dead end naming
                                   both numbers, and no retry
signing out with no server:        account_screen_test — it succeeds and
                                   says so
offline, everywhere else:          a sentence and a retry, never an error
```

## By hand, for the maintainer — not run here

No APK was built and no phone is attached to this machine.

| # | What to check | Steps | Result |
|---|---|---|---|
| 1 | `SecureStoreUnavailable` reaches the screen | Boot the phone and do not unlock it; run the app; type a server and an API key; tap `Connect this device` | not exercisable on the Galaxy S23 (Android 16, 2026-09-22): the phone asks for the SIM PIN and the pattern at boot, USB debugging is not up before that unlock, and Android does not start an app that is not direct-boot aware while user storage is locked — so no person reaches the app before the first unlock. The path stays covered by its widget test |
| 2 | Nothing typed enters the keyboard's dictionary | Set a passphrase of a nonsense word; open any other app; type its first three letters and read the suggestion strip || Galaxy S23, Android 16, SwiftKey. Pass: SwiftKey showed its incognito mark on both fields; typing `vor`/`vorpa` in Brave offered no `vorpalquex` |
| 3 | No password manager is offered the secrets | Install one; open the connect screen; tap the API key field, then the secret field; confirm neither offers to fill or to save | |
| 4 | The Android 13+ clipboard preview | Account → Recovery kit → `Copy and close`; read what the system preview shows || Partly: One UI shows only a `Kopiert.` toast, no preview; but the copy is not marked sensitive, and SwiftKey then offers the kit as a paste chip in any app |
| 5 | The recents thumbnail and a screenshot | Reveal the kit; press Overview; take a screenshot. Both are allowed today (veto 12) — confirm that is wanted || As built: the recents thumbnail shows the kit readable, and a screenshot of it is allowed (not black) |
| 6 | The whole path against a stack of this branch | Create an account; save the kit; set a passphrase; enrol a second device with the recovery code, and a third with the passphrase; rename a device; revoke one; sign out; sign back in || Partly: all steps work (join by code, rename, revoke, re-enrol by passphrase — the emulator, not a third phone — sign out, sign in); the revoked device lands on the connect screen with no word of why |
| 7 | A plain `http://` address on a real network | Type a non-local `http://` address: the caution appears; enrol past it and confirm it works || Partly: the caution appears and the screen lets you test past it; enrolling past it on a real public address was not run |
| 8 | Font scale, landscape, both brightnesses | Raise the system font scale to its maximum and walk all five screens, rotated, in light and dark || Fail: no dark theme (both modes identical); at 2.0 landscape the kit dialog overflows 372 px hiding the kit, the rename dialog overflows 78 px with the keyboard up, join-form labels truncate |
| 9 | The account made but not joined | Create an account with the server reachable, then take the network down before the join lands (or point at a server that refuses the enrol): the screen says the account was made, `Join the account just created` finishes it, and the server has one account and not two | |
| 10 | A `.local` address on a real network | Type the server's mDNS name over plain `http://`: no caution, and enrolment works | |

## What is left for a sibling unit

```yaml
F112:  the notes list on Phase.open, which takes the account screen's
       push off the probe — and is the host the kit dialog needs to be
       shown once after a just-created account opens
F115:  what the first pass did, and the sync surface the sign-out dialog
       would count with
B040:  a partial Open is shown, never recovered from
B041:  the server address as something a command answers, if the account
       screen is to have its Server row
```

And two the review left standing, neither a blocker:

```yaml
a bare host name:   `notes.example.com`, with no scheme, is `unusable`
                    and the screen asks for a full address rather than
                    assuming https://. Guessing a scheme for a person
                    who is about to type an API key into it is a choice
                    worth making deliberately, not in a follow-up patch
signing out twice:  the in-flight guard is there and behaves like every
                    other action's, but no widget test can show it —
                    `showDialog` pushes its route synchronously, so the
                    modal barrier absorbs the second tap whatever the
                    code does. It is a by-hand check on a handset
```
