# Plan: B227

Read at main `86f316a7`, against `B226`'s plan: nothing of `B226` had
landed on its branch when this was written. Line numbers are from
`86f316a7`; `B226` changes `connect_screen.dart` only at its four call
sites.

## Open to veto

Each row is a default taken in preparation, without the maintainer.
Rows 1 to 7 are every sentence the screen shows; the executor uses them
word for word, and a change is a line in `40-log.md` and a word to the
lead.

```yaml
1-warning:
  text: >-
    This address is not encrypted. Someone on the network could use
    what this device sends to delete every note on every device, for
    good.
  rejected: today's caution ("... They cannot read your notes ...")
  why: >-
    ADR-0044 requires both halves in the always-visible part: not
    encrypted, and the permanent loss. Today's "cannot read your
    notes" is untrue for a weak passphrase (doc/security.md).
2-box:
  text: >-
    I understand someone on the network could delete all my notes, for
    good.
  rejected: I accept the risk
  why: >-
    ADR-0044 says the box names the consequence; this is RFC014's
    wording plus "for good".
3-info-button-name:
  text: About unencrypted addresses
  where: the (i)'s tooltip and its icon's semanticLabel
  rejected: Learn more
  why: A screen reader names what it opens; "Learn more" says nothing.
4-info-title:
  text: About unencrypted addresses
5-info-body:
  reads: >-
    Over http://, your notes stay sealed: they are encrypted on this
    phone before they leave. What is not sealed is how this device
    proves it belongs to your account. Anyone on the network can read
    the API key when a device joins, and this device's sign-in token
    every time it syncs.
  can-do: >-
    With either one, they can delete every note on every device, for
    good, sign every device out, and stop your recovery code from
    joining a new device.
  cannot: >-
    They cannot read your notes, unless they guess your passphrase. A
    long passphrase keeps them out, and so does having none: your
    recovery code cannot be guessed.
  reasonable: >-
    http:// is reasonable when the network itself is private: inside
    WireGuard or Tailscale, or on a home network only you control. It
    is not safe over the internet, or on café, office or hotel Wi-Fi.
  https-at-home: >-
    To use https:// at home, make your own certificate and install its
    certificate authority on this phone once. Or get a free Let's
    Encrypt certificate with a DNS challenge, for a name under a domain
    you own. The server itself does not need to be reachable from the
    internet.
  close-button: Close
  rejected: one paragraph; technical names (wrapped keyring, bearer token)
  why: >-
    One paragraph per point ADR-0044 lists, in its order. Each claim
    is doc/security.md's table and no more: the token, the key, purge,
    sign-out, the replaced keyring, the weak passphrase. "API key" is
    the label of a field on the same screen; the token is named by
    what it does.
6-refusal-sentence:
  text: To connect over http://, tick the box above first.
  for: Failure.plainHttpNotConfirmed, in refusal_text.dart
  rejected: leave it to the default arm ("That did not work ...")
  why: >-
    Enter in the recovery field reaches the core while the button is
    disabled (row 9); the person needs to be told what to do.
7-hint:
  text: https://notes.example.com
  rejected: keep http://192.168.1.10:8080; https://192.168.1.10:8443
  why: >-
    An http:// example is the one address that always asks. An https
    address on a bare IP needs a certificate naming that IP, which
    few home setups have. example.com is the name reserved for
    examples.
8-when-the-verdict-is-asked:
  chosen: >-
    once, in Test connection, before ServerInfo; the warning, the (i)
    and the box are drawn at the top of the join form, under
    "Connected ...", above the API key field
  rejected: ask on every change of the field and draw them under it
  why: >-
    Nothing can join before Test connection answers. The field is
    disabled while it runs, and an edit already takes the join form
    away, so the box leaves with it and returns unticked: no answer
    can arrive for text the field no longer holds. Asking per change
    is one core command per keystroke, an answer that can be stale,
    and the Test connection button moving down mid-typing. Cost: the
    warning shows only once the server has answered; with no answer,
    nothing can be joined anyway.
9-enter-in-the-recovery-field:
  chosen: >-
    Enter still calls _connect, which passes the box's state; unticked,
    the core refuses and row 6 is shown
  rejected: Enter does nothing while the button is disabled
  why: >-
    With the keyboard up, the box can be scrolled out of sight; a
    silent Enter leaves the person guessing. The refusal is the
    core's, so Dart decides nothing.
10-which-controls-wait:
  chosen: >-
    all four that send a credential: Connect this device, Create a new
    account instead, Join the account just created, and the keys-back
    repair
  rejected: only the first two (the description's first wording)
  why: >-
    The other two send the API key as well; ADR-0044 gates the
    commands, not two buttons.
11-what-crosses:
  chosen: the box's state as it stands, false whenever no box is shown
  rejected: true for an https address
  why: >-
    B226's gate needs nothing for https; passing the tick as it stands
    keeps Dart from judging the address.
12-golden-path-check:
  chosen: >-
    ticks the box when it is on screen, and fails if an http:// URL
    shows none or an https:// URL shows one
  rejected: tick only, with no check on the scheme
  why: >-
    The device walk is the one place the real core's verdict meets the
    real screen.
13-backend-component:
  chosen: >-
    keep "backend": backend/README.md gains what the app accepts. No
    Kotlin, no test, no endpoint changes
  rejected: drop the component
  why: >-
    README.md is under backend/; docker-compose.yml and deployment.md
    are at the root.
```

Questions with a signal: none. The words (rows 1 to 7) are drafted
from ADR-0044 and RFC014 and have not been shown to the maintainer on
a screen; the lead may want a screenshot read before accepting.

## Where the line is

```yaml
B226 (before this): the core's gate, Failure.plainHttpNotConfirmed,
  Command.addressVerdict answering empty | unusable | https | http,
  the regenerated bindings, core_account.dart's plainHttpConfirmed,
  true at the screen's four call sites
B227 (this task):
  - the Dart wrapper for the verdict; FakeCoreClient's answer to it
  - the warning, the (i) and its dialog, the box; the four trues
    replaced by the box's state; the refusal sentence; the hint
  - server_address.dart and its test deleted
  - golden_path_check.py, the mobile docs, ADR-0044 built: full,
    security.md, the operator docs
B046 (after this):
  - the core completes a bare name to https:// and the verdict carries
    the completed address; the field shows it
  - the sentence suggesting http:// when a completed https:// fails
  - "Enter a full address, including http:// or https://." stays
    exactly as it is here; B046 changes it
  - B046's description cites server_address.dart lines that this task
    deletes; it is re-read when B046 is prepared, not edited here
```

## Analysis

```yaml
mobile/lib/auth/connect_screen.dart:
  :8         imports server_address.dart
  :88-95     _addressChanged clears _server, _keysAreMissing, _said
  :97-123    _testConnection: verdictOn(address) empty|unusable ->
             _typeAnAddress, no command; otherwise ServerInfo. The field
             is disabled while _busy (:298)
  :125-205   the four credential sends: _connect :138, _restoreKeysAndJoin
             :149, _createAccount :165 and :167, _joinTheNewAccount :202.
             Each reads the fields before its first await
  :303       hintText http://192.168.1.10:8080
  :308-312   _CleartextCaution under the field when the Dart verdict is
             cleartextElsewhere
  :344-394   _joinForm: banner, two SecretFields, BusyButton "Connect
             this device", then the tonal and text buttons; the recovery
             field's onSubmitted is _connect
  :397       _typeAnAddress
  :439-469   _CleartextCaution, struck padlock in the error colour
mobile/lib/auth/server_address.dart: verdictOn, isLocalHost; its only
  importer is connect_screen.dart; its test is
  test/auth/server_address_test.dart
mobile/lib/auth/widgets/busy_button.dart: onPressed is a non-null
  VoidCallback, so it cannot be drawn disabled while idle
mobile/lib/auth/widgets/refusal_text.dart:25-79: refusalSentence, with
  a default arm
mobile/lib/core/core_account.dart: the typed surface; B226 adds
  plainHttpConfirmed to createAccount, enrol, restoreKeysAndEnrol
mobile/test/support/fake_core_client.dart:125-132 plainly answers
  Reply.done for every command it does not name
tests that press Test connection: test/auth/connect_screen_test.dart,
  largest_font_sideways_test.dart, no_secret_is_rendered_test.dart.
  Each fake falls back to `_ => const Reply.done()`, which the verdict
  wrapper would read as CoreAnsweredOtherwise. connect_screen_test
  asserts whole command lists at :30, :59, :226, :280, :453
mobile/tool/golden_path_check.py:823-879 step_enrol: address, Test
  connection, Create a new account instead, the question, the kit
mobile/tool/measure/: the real core on the host; no verdict test
docs: mobile/doc/architecture/auth.md:188-219 "The cleartext caution,
  and where its verdict is decided"; mobile/doc/slices/auth/auth.md:29,
  47-50; doc/security.md:339-344 and :428-433; ADR-0044 built none;
  doc/adr/README.md:95; doc/toolbox.md:1461- the golden path row
operator docs: docker-compose.yml:7-11, backend/README.md:29-35,
  doc/architecture/deployment.md (no section on what the app accepts)
```

## Implementation Strategy

1. **The wrapper.** `core_account.dart` gains
   `Future<AddressVerdict> addressVerdict(String typed)`, reading
   `Reply_AddressVerdict`. Its doc comment says the verdict is the
   core's, asked of text before anything is sent.
2. **The fake.** `FakeCoreClient.plainly` answers
   `Command_AddressVerdict` with a reading of the scheme only: empty
   after trimming, `https://` with a host, `http://` with a host, else
   unusable. Its comment says this is the fake's reading and the core's
   table test owns the rule. The screen tests that press Test
   connection fall back to `FakeCoreClient.plainly(command)` instead of
   `Reply.done()`.
3. **The screen.** State gains `_verdict` (the core's answer for the
   text Test connection sent) and `_plainHttpConfirmed`.
   `_testConnection` is busy from before it asks the verdict, so the
   field is disabled while either answer is awaited. Empty or unusable
   says
   `_typeAnAddress` as today and sends no `ServerInfo`; otherwise it
   keeps the verdict and asks `ServerInfo`. `_addressChanged` clears the
   verdict and unticks. The join form starts with a private widget
   holding the warning (row 1, the struck padlock in the error colour
   as today), the (i) (row 3) and a `CheckboxListTile` (row 2), drawn
   only when the verdict is `http`. A getter says whether a credential
   may be sent (`_verdict` is not `http`, or the box is ticked); the
   four controls are disabled when it says no and not busy. The four
   call sites pass `_plainHttpConfirmed`, read before the first await
   with the other fields. `B226`'s comment above them goes.
4. **The (i).** It drops the focus first (the trap "A dialog gives the
   focus back to the field that had it"), then opens a scrollable
   `AlertDialog` (the trap "An AlertDialog that does not scroll cuts
   its words at a large font") with rows 4 and 5.
5. **`BusyButton`** takes a nullable `onPressed`; null draws it
   disabled. `passphrase_screen.dart` is unchanged.
6. **The refusal sentence** (row 6) is an arm in `refusalSentence`.
7. **Delete** `server_address.dart`, its test and the import.
8. **The device walk.** `golden_path_check.py` names the box's
   sentence beside the other labels; after Test connection it ticks
   the box when the URL is `http://` and checks it reads checked, and
   fails when the box's presence does not match the URL's scheme.
9. **Docs**, in the same change (Files to Modify).

Shapes rejected on the way, beside the veto table:

- A Dart reading of the scheme on the screen (`startsWith('http://')`):
  a second rule beside the core's, which ADR-0044 r3 and P001 refuse.
- A shared "info dialog" in `shared/`: one caller.

## Files to Modify

```yaml
mobile/lib/core/core_account.dart:     addressVerdict
mobile/lib/auth/connect_screen.dart:   verdict, box, warning, (i), the
                                       four sends, hint; caution removed
mobile/lib/auth/widgets/busy_button.dart:   nullable onPressed
mobile/lib/auth/widgets/refusal_text.dart:  row 6
mobile/lib/auth/server_address.dart:   deleted
mobile/test/auth/server_address_test.dart:  deleted
mobile/test/support/fake_core_client.dart:  the verdict in plainly
mobile/test/auth/connect_screen_test.dart:  the caution group replaced;
                                       command-list assertions take the
                                       verdict into account; new tests
mobile/test/auth/largest_font_sideways_test.dart:  falls back to
                                       plainly; the http form at 2.0
mobile/test/auth/no_secret_is_rendered_test.dart:  falls back to plainly
mobile/test/core/ (the core_account test B226 adds, or
  core_client_test.dart):              the wrapper's four answers
mobile/tool/measure/core_bridge_test.dart, or a file beside it:
                                       the real core answers the wrapper
mobile/tool/golden_path_check.py:      ticks the box
mobile/doc/architecture/auth.md:       the section at :188 rewritten:
                                       the warning, the box, the (i),
                                       where the verdict comes from and
                                       why it is asked at Test connection;
                                       the error-colour paragraph kept
mobile/doc/slices/auth/auth.md:        server_address.dart row and the
                                       named exception removed; the
                                       connect_screen row names the
                                       warning and the box
doc/security.md:                       "Neither is built yet" sentence
                                       and the "Still to build" bullet
                                       removed; the rule paragraph says
                                       the screen asks
doc/adr/0044-...md:                    built: full; built_note removed.
                                       The prose is not edited
doc/adr/README.md:                     the 0044 row, as cairn adr list
                                       prints it
doc/toolbox.md:                        one sentence in the golden path
                                       row: over http:// it ticks the box
doc/architecture/deployment.md:        a section: what the app accepts
                                       (https:// silently, http:// after
                                       the person ticks the box,
                                       ADR-0044), that the stack as it
                                       comes is http:// on :8080, and
                                       the two ways to https:// at home
                                       (own CA installed on the phone
                                       once, ADR-0042; Let's Encrypt by
                                       DNS challenge)
backend/README.md:                     one sentence in "Before exposing
                                       it ...", pointing at that section
docker-compose.yml:                    one comment line, pointing there
```

## Task Checklist

1. Check the assumptions below against the tree `B226` left; a broken
   one is a line in `40-log.md`.
2. The wrapper and its test; the fake's answer.
3. `BusyButton`; the refusal arm.
4. The screen; delete `server_address.dart` and its test.
5. The screen tests; the other two test files' fallbacks.
6. The measure test, on the host library.
7. The docs and the operator docs; `cairn adr check`.
8. `golden_path_check.py` on an emulator against a stack of your own
   (`backend/README.md`), once over `http://10.0.2.2:<port>`. Removed
   afterwards. Note in the result if no device was available.
9. The result: a screenshot or a description of the http:// form and
   the dialog at the default font, for the lead.

## What the tests must prove

The executor picks the mutation that shows each one can fail.

```yaml
the screen, through FakeCoreClient:
  - an https:// address: no warning, no box, no (i); every credential
    control enabled; each command carries plainHttpConfirmed false
  - an http:// address, for a private and a public host alike: the
    warning and the box show, and all four credential controls are
    disabled until the box is ticked
  - ticked, each of the four sends carries plainHttpConfirmed true
  - the warning follows the core's answer, not the text: a fake that
    answers http for an https:// text shows it, and one that answers
    https for an http:// text does not
  - an edit of the address unticks the box: after Test connection
    again, the controls are disabled and a send carries false
  - Test connection on text the core calls empty or unusable says
    "Enter a full address ..." and sends no ServerInfo
  - Enter in the recovery field with the box unticked shows row 6 when
    the core refuses with plainHttpNotConfirmed
  - the (i) opens the dialog with rows 4 and 5 and closes it; the
    keyboard does not rise when it closes
  - the (i) has a name a screen reader reads (row 3)
  - at font scale 2.0, upright and sideways, the http:// form and the
    dialog draw with no overflow and no cut text
the wrapper:
  - each of the four verdicts comes back as itself; any other reply is
    CoreAnsweredOtherwise
  - over the real core (tool/measure): an http:// and an https://
    address are answered http and https
```

## Boundaries

- **No Rust, no regeneration.** The core, `api.rs` and
  `mobile/packages/keepclone_core/` are `B226`'s. If its `Reply` or
  enum differs from the names here, the Dart follows it.
- **No completion of a bare name**, and `_typeAnAddress` keeps its
  words: `B046`.
- **Test connection is never gated**: `ServerInfo` sends no
  credential.
- **The confirmation is not stored**: no field outlives the screen's
  `State`, nothing in secure storage or settings.
- **Nothing in Dart judges an address**: no scheme, host or "local"
  reading outside the fake in `test/support/`.
- **No log line carries the typed address**, the verdict's text or a
  `Command` whole (`mobile/CLAUDE.md`, "Logging").
- **The layout traps on `connect_screen.dart` hold**: the column hangs
  from the top; the join form appears at once, so the new rows move no
  control under a finger.
- **`passphrase_screen.dart`'s use of `BusyButton` is unchanged.**
- **The backend's code and the wire contract are unchanged**; ADR-0001
  is untouched. ADR-0044's prose and ADR-0042 are not edited.
- **`frontend/` is not touched**, though it has the same hint.
- **In `fake_core_client.dart`, only one arm in `plainly`.** `T083`
  (ready) edits the same file.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```yaml
mobile:
  - cd mobile && fvm dart format .
  - cd mobile && fvm flutter analyze
  - cd mobile && fvm flutter test
  - cd mobile && fvm flutter test tool/measure (needs the host library)
  - cd mobile && python3 tool/golden_path_check.py --server-url
      http://10.0.2.2:<port> (a device and a stack of your own)
records:
  - cairn adr check
  - cairn arch check
```

Assumptions about the tree `B226` leaves, to check before the first
edit:

- The generated Dart has `Command.addressVerdict(typed: ...)`,
  `Reply_AddressVerdict` with a `verdict` field, an enum
  `AddressVerdict` with `empty`, `unusable`, `https`, `http`, and
  `Failure_PlainHttpNotConfirmed`; `core_bindings.dart` re-exports
  them.
- `connect_screen.dart` still compiles beside two `AddressVerdict`
  names (the generated one and `server_address.dart`'s), by a `hide`
  or a prefix `B226` added; deleting the Dart file removes the clash.
- `createAccount`, `enrol` and `restoreKeysAndEnrol` take a required
  `plainHttpConfirmed`, and the screen passes `true` at exactly four
  places with one comment.
- `core_account.dart` has no verdict wrapper and `FakeCoreClient` no
  answer to the verdict.
- `refusalSentence` has no arm for `PlainHttpNotConfirmed`.
- The address field is disabled while Test connection runs.
- No golden-path fixture under
  `core/crates/keepclone-core/fixtures/golden-path/` holds a connect
  screen command.
- `server_address.dart` is imported only by `connect_screen.dart` and
  its test.
- `B226` left `doc/security.md` and ADR-0044 saying the screen's half
  is `B227`, and one sentence of its own in `auth.md`'s caution
  section.

## Risks

- **The words may be read differently on a screen.** They have not
  been shown to the maintainer rendered; the result's screenshot or
  description is what the lead reads.
- **A whole-list assertion that drops the verdict command passes for
  the wrong reason.** Where a test checked "nothing was sent", its
  claim is "no `ServerInfo` and no credential command was sent".
- **`T083` changes `FakeCoreClient`** (a rule on which phase answers
  what). If it lands first, the verdict is answered in every phase, as
  the core does.
- **A disabled button gives no reason by itself.** The box sits above
  the key fields; row 6 covers Enter. Watch the device walk for a
  person who misses the box.
