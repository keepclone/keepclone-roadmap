# Result: B046

## Commit

Committed by the executor on `fix/B046-complete-a-bare-server-name`, by
the lead's permission. Tip **c5a6880a**: one commit on B162's ce7a63db,
review round 2 folded in (round 1 was reviewed at 0f8f4e76; first
committed as 69fb365b on f35f1335).

```text
feat(auth): complete a server name typed without http:// or https://

A bare name such as notes.example.com was refused with "Enter a full
address", though it is what a self-hoster reads off a router. The
core's verdict now completes it to https:// and answers the completed
address; the connect screen writes it into the field before it asks
the server, and every later command goes there. When that address
cannot be reached, the message suggests http://, which the person
types and which gets the warning and the box as before. The gate on
the credential commands still reads the text as sent.

ServerInfo and CreateAccount trim a trailing slash as Enrol does, so
https://x/ no longer asks https://x//server/info.

Closes B046
```

Steps the lead took over: `roady task start` / `roady task review`, the
store's commit. Nothing in the store is committed by the executor.

## Summary

- Core: `server_address::completion_of` completes a name with no scheme
  to `https://` + the trimmed text. `Reply::AddressVerdict` gains
  `completed_address: Option<String>`; the verdict is on the completed
  address. `verdict_on` and the gate are unchanged (row 2).
  `server_info_over` and `create_account_over` trim a trailing slash
  (row 9).
- Shell: `addressVerdict` returns `({verdict, completedAddress})`. Test
  connection writes the completion into the field, then sends
  `ServerInfo` with it; `Offline` after a completion gets "If your
  server uses http://, put http:// in place of https://." The unusable
  sentence is "Enter your server's address, such as notes.example.com."
- Binding regenerated; no other message changed.

## Acceptance Criteria

| Criterion | Evidence | Can it fail? |
|---|---|---|
| A bare hostname is completed to `https://`, shown in the field before anything is sent, and every later command goes to the field's address | `connect_screen_test.dart`, group "a name typed without http:// or https://": "is completed to https:// in the field, and asked there" (commands are `AddressVerdict(notes.example.com)`, `ServerInfo(https://notes.example.com)`; field holds the `https://` text); "shows the completed address before the server answers" (`WithholdingCore` holds `ServerInfo`; field already holds it, disabled); "joins and makes an account at the completed address" (both `Enrol` and `CreateAccount` carry `https://notes.example.com`). Device step below | Mutation: `_show` not writing the field → 4 tests fail. `serverInfo(typed)` instead of the completion → 2 fail |
| When the completed address cannot be reached, the message suggests `http://`; choosing it goes through the same warning and box | Widget: "that cannot be reached suggests http://" (exact sentence); "typed again as http:// gets the warning, and waits for it" (warning shown, box unticked, Connect disabled, then `Enrol(http://notes.example.com, plainHttpConfirmed: true)`); "that answers as something else suggests nothing"; "a server that cannot be reached says so…" now also asserts no suggestion for a typed `https://`. Core: `plain_http.rs::https_to_a_plain_http_server_is_offline` (real `NativeHttp`, a listener that receives a TLS hello byte `0x16` and answers a plain-text 400 → `Failure::Offline`). Device step below | Mutations: suggestion on every `Offline` → "a server that cannot be reached…" fails; suggestion on every refusal after a completion → "answers as something else" fails; enrolment mapping `Unreachable` to `NotAKeepcloneServer` → the core test fails; after the rebase, `classify` answering otherwise for `NotConnected` alone → the core test fails (it runs through B162's `NotConnected`). The core test passes on the base too: it pins existing behaviour the sentence relies on |
| Host with port, path, trailing slash, and IP with port handled the same | `plain_http.rs::a_name_with_no_scheme_completes_to_https`: `notes.example.com`, `:8443`, `/keep`, `/`, `nas.lan:8080`, `localhost`, `localhost:8080`, `192.168.1.10:8080`, `[fd00::1]:8080`, each also wrapped in spaces and a tab, answer `Https` and `https://`+trimmed, sending nothing. `server_info_with_a_trailing_slash_asks_what_it_asks_without`, `creating_an_account_with_a_trailing_slash_asks_what_it_asks_without`. `tool/measure` against the real core: `' nas.lan:8080/ '` → `(https, https://nas.lan:8080/)`. Device: `10.0.2.2:8146` | Mutation: no `<name>:<port>` rule → fails at `notes.example.com:8443`. Removing either trim → its trailing-slash test fails (`NotAKeepcloneServer` / 404 on `/accounts`) |
| A genuinely unusable address still says so, in words that no longer demand a scheme | Widget: "text that is not an address is refused before it is sent" (`ftp://notes.example.com` → "Enter your server's address, such as notes.example.com.", only `AddressVerdict` sent, field unchanged); "nothing typed…" same words. Core: `text_that_cannot_be_a_server_name_is_not_completed` (`notes example.com`, `http//notes.test`, `notes.test:abc`, `localhost:`, `:8080`, empty) | On the base the old words were shown; mutations: no `//` rule → `http//notes.test` completes; no after-check → `notes example.com` completes. Both fail the table |
| Completion is the core's; core tests cover hostname, host and port, path and slash, unusable; the gate reads a bare name as before | `completion_of` in `server_address.rs`; Dart reads no scheme under `lib/` (the screen writes `completedAddress`). `text_with_a_scheme_of_its_own_is_not_completed` (incl. `http:notes.test`, `http:8080`, `ht\ttp:8080`, `mailto:`, `file:///`). `a_bare_name_given_to_a_credential_command_is_refused_unconfirmed`: every bare name is `verdict_on` `Unusable`, and `CreateAccount`, `Enrol`, `RestoreKeysAndEnrol` refuse it `PlainHttpNotConfirmed` with no request and no device id. The existing `verdict_on` table rows `notes.test`, `localhost:8080` → `Unusable` are untouched | Mutation: gate reading the completion → this test and `text_that_is_not_a_usable_address_is_refused…` fail (404 instead of the refusal). No `http`/`https`-always rule → `http:8080` completes. No tab filter → `ht\ttp:8080` completes |
| (same criterion) The completed address is the text as `url` reads it, so the field shows no tab | `a_tab_or_line_break_inside_a_name_is_left_out_of_its_completion`: `notes.exa\tmple.com` → `https://notes.example.com`, `nas.lan:80\n80/keep` → `https://nas.lan:8080/keep` | Completing from the trimmed text instead (the round-1 code) → fails with `left: … Some("https://notes.exa\tmple.com")` |
| fmt, clippy, cargo test, flutter analyze, flutter test clean | Tests section | — |

## Changes

```yaml
core/crates/keepclone-core/src/server_address.rs: completion_of and its
  scheme reading; module doc says the gate does not complete
core/crates/keepclone-core/src/application/messages.rs:
  Reply::AddressVerdict.completed_address; both doc comments
core/crates/keepclone-core/src/application/session.rs: address_verdict
  answers the completion and the verdict on it
core/crates/keepclone-core/src/lib.rs: completion_of re-exported
core/crates/keepclone-core/src/enrolment.rs: server_info_over and
  create_account_over trim the base URL
core/crates/keepclone-core/tests/plain_http.rs: the tables, the gate,
  the trailing slash, https:// against a plain-http listener
generated: core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/{frb_generated.dart,
  third_party/.../messages.dart, messages.freezed.dart}
mobile/lib/core/core_account.dart: addressVerdict returns a record
mobile/lib/auth/connect_screen.dart: writes the completion, sends it,
  the http:// sentence, the new unusable words
mobile/test/support/fake_core_client.dart: completes text with no ://
mobile/test/core/core_client_test.dart: the record, the completion
mobile/test/auth/connect_screen_test.dart: the bare-name group; the
  unusable example is ftp://; _pump gains httpsUnreachable
mobile/tool/measure/core_bridge_test.dart: the real core completes
docs: core/doc/architecture/account.md, mobile/doc/architecture/auth.md,
  doc/architecture/deployment.md
```

## Tests

On 0f8f4e76 (round 1), unless named otherwise. Round 2 (c5a6880a)
changed one core function, one test file and one doc line, and no
message, so there was no regeneration; on it: `cargo fmt --check` and
`cargo clippy --all-targets -- -D warnings` clean, `cargo test
--no-fail-fast` 1889 passed, 0 failed, 60 ignored, 106 suites; `fvm
dart format .` 0 changed, `fvm flutter analyze` no issues, `fvm flutter
test` +2282 all passed.

| Check | Result |
|---|---|
| `cd core && cargo fmt --check` | clean |
| `cd core && cargo clippy --all-targets -- -D warnings` | clean |
| `cd core && cargo test --no-fail-fast` | 1888 passed, 0 failed, 60 ignored, 106 suites (1875 before the rebase) |
| `cd core && wasm-pack build bindings/wasm --release --target web` | built |
| `cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings` | clean |
| `flutter_rust_bridge_codegen generate`, md5sum, generate again | the two hash lists are identical; `git status` clean after both |
| collision check (the perl line) | prints nothing; 4 `randomly pick one` lines (`Account`, `Enrolment`, `SecureStore`, `Storage`, the known same-item four) |
| `cd core && cargo build -p keepclone-flutter` | built |
| `cd mobile/packages/keepclone_core && fvm flutter test` | +20, all passed |
| `cd mobile && fvm dart format .` | 0 changed |
| `cd mobile && fvm flutter analyze` | No issues found |
| `cd mobile && fvm flutter test` | +2282, all passed |
| `cd mobile && fvm flutter test tool/measure` (release library, `KEEPCLONE_SERVER_URL=http://localhost:8146`, own stack `keepclone-b046`) | +5, all passed |

## Device check

`cargo ndk` (both ABIs, release) → `fvm flutter build apk --debug` →
`install -r` on `emulator-5554` → `pm clear`, launch. Stack of my own,
plain `http://`, backend on host port 8146 (`10.0.2.2:8146` from the
emulator). Screen text read with `uiautomator dump`; frames in the
scratchpad as `B046-1-typed.png` … `B046-5-joined.png` (not kept).

1. Typed `10.0.2.2:8146` (field: `text="10.0.2.2:8146"`), tapped Test
   connection.
2. Field: `https://10.0.2.2:8146`. Sentence: "Could not reach that
   server. Check the address, and that you are online. If your server
   uses http://, put http:// in place of https://."
3. Deleted the `s` (cursor home, five right, delete). Field
   `http://10.0.2.2:8146`; the sentence went with the edit. Test
   connection.
4. "Connected. This server can create new accounts.", the warning
   "This address is not encrypted. …", the box unticked, "Connect this
   device" and "Create a new account instead" both `enabled="false"`.
5. Ticked: box `checked="true"`, both controls `enabled="true"`.
   Create a new account instead → Create account → "Save your recovery
   kit?" over the Notes list: joined over `http://`.
6. `logcat`: no "content hash" line; no app line holds the address.

The step "see https://… in the field" before the answer could not be
caught on the device: the handshake against the plain listener fails
in milliseconds. The held-fake widget test shows that ordering.

## Documentation

- `core/doc/architecture/account.md`: the completion, "The gate does not
  complete", and the trap "`url` reads `nas.lan:8080` as a scheme, not a
  host and port" bound to `server_address.rs`.
- `mobile/doc/architecture/auth.md`: the new unusable words, the fake's
  completion, and a section "A name typed with no scheme is completed,
  and shown before it is asked".
- `doc/architecture/deployment.md`: "a bare name" row under "What the
  app accepts".
- Left alone: ADR-0044 and ADR-0042 (Boundaries), `frontend/`,
  `tool/golden_path_check.py`, `backend/README.md` (still true).

## Follow-up

None filed. The plan's Risks stand as written: a self-signed
`https://` server the phone does not trust also gets the `http://`
sentence; a bare name whose `:443` answers something else gets "not a
keepclone server" and no suggestion.
