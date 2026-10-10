# Plan: B226

Read at main `7a590648`. Line numbers are from that tree.

## Open to veto

Each row is a default taken in preparation, without the maintainer.
A veto becomes a small follow-up; landed work stands.

```yaml
1-redirects:
  chosen:   the client follows no redirect (Policy::none())
  rejected: follow redirects, refusing only a move from https:// to
            http:// (Policy::custom)
  why: >-
    The API never redirects. The plain-TCP test harness can show "no
    redirect is followed" end to end; a custom rule can only be
    unit-tested, because the tests have no TLS server. Following a
    move from http:// to https:// would hide that every request first
    crosses in clear. Cost: a server that answers with a redirect
    shows as an unexpected answer (Risks).
2-what-the-screen-passes-until-B227:
  chosen:   true, at the connect screen's four call sites
  rejected: false
  why: >-
    The phone behaves exactly as today, and every device check in v2.1
    still joins http://10.0.2.2:8080. Nothing has shipped, so nobody
    is exposed in the gap. false refuses every http:// join on the
    phone with "That did not work, and nothing was changed." until
    B227, or needs a sentence for the refusal, which is B227's words.
3-fail-closed:
  chosen:   without the confirmation, only an address the verdict
            reads as https proceeds
  rejected: refuse only what the verdict reads as http
  why: >-
    Text the verdict calls unusable can still become an http://
    request: the URL sent is format!("{base_url}{path}"), and "http:"
    plus "/auth/enrol" parses as http://auth/enrol. Failing closed, a
    missed case refuses text no screen sends; it never leaks.
4-parser:
  chosen:   the verdict parses with the url crate, a new direct
            dependency of keepclone-core
  rejected: a hand-written scheme reader
  why: >-
    It is the parser reqwest sends with, so text is judged the way it
    is sent (HTTP://x, http:host, a tab inside). It is in Cargo.lock
    at 2.5.8 through reqwest already, so the phone build gains
    nothing. Cost: the browser build gains url, idna and the icu_*
    crates; the result gives the .wasm size before and after. A hand
    reader agrees with reqwest only on the rows its table lists.
5-where-the-gate-sits:
  chosen:   in Enrolment::enrol, Enrolment::restore_keys and
            create_account_over
  rejected: only in the session's command handlers
  why: >-
    Every Rust path to the wire carries it: the live tests, and a
    browser lifecycle built on Enrolment later. ADR-0044 binds
    enrolment.rs. Cost: about 60 test call sites gain one argument.
6-names:
  chosen: >-
    plain_http_confirmed: bool on the three commands and the three
    functions (plainHttpConfirmed in Dart);
    EnrolmentError::PlainHttpNotConfirmed and
    Failure::PlainHttpNotConfirmed; Command::AddressVerdict { typed }
    answered by Reply::AddressVerdict { verdict }, with
    AddressVerdict { Empty, Unusable, Https, Http }
  rejected: a two-value enum for the confirmation
  why: >-
    A bool crosses the bridge as a Dart bool, and one name holds from
    Rust to Dart. Phase already shows a command, a reply and an enum
    sharing one name.
7-verdict-in-every-phase:
  chosen:   Command::AddressVerdict is answered in every phase, as
            ServerInfo is
  rejected: NoAccount only
  why: It reads nothing, and B046 or a later screen may ask in any phase.
8-verdict-in-dart:
  chosen:   the Dart wrapper for the verdict, and FakeCoreClient's
            answer to it, are B227's
  rejected: add them here
  why: B227 is their only reader; a wrapper here would have no caller.
9-D036:
  chosen:   D036's two comments ride with this regeneration
  rejected: leave D036 waiting
  why: D036 says the next task that regenerates the bindings carries it.
10-refusal-sentence:
  chosen:   no sentence for Failure::PlainHttpNotConfirmed in
            refusal_text.dart
  rejected: add one here
  why: >-
    It is the screen's words (B227). The default arm covers it, and
    the screen B227 builds never sees the refusal.
```

Questions with a signal: none. Row 2 is the one the lead most likely
wants to read: it is the line with `B227`, below.

## Where the line with B227 is

```yaml
B226 (this task), what is never sent and what is refused:
  core:     the gate, its EnrolmentError and Failure case, the verdict
            and its command, the client's redirect policy
  bridge:   the regenerated bindings; core_account.dart takes the
            confirmation as a required argument and passes it on
  screen:   connect_screen.dart passes true at its four call sites,
            with one comment saying the screen does not ask yet.
            Nothing a person sees changes
  docs:     core account.md, the native.rs trap, security.md,
            ADR-0044's built field, one sentence in mobile auth.md
B227, what the person sees and says:
  - the warning, the checkbox, the (i), the box unticking when the
    address changes
  - the four trues replaced by the checkbox's state
  - the Dart wrapper for Command::AddressVerdict, FakeCoreClient's
    answer to it, and server_address.dart deleted
  - the sentence for Failure::PlainHttpNotConfirmed
  - the hint text, golden_path_check.py, the operator docs
```

## Analysis

```yaml
commands and their routing:
  messages.rs:283-308   ServerInfo, CreateAccount, Enrol,
                        RestoreKeysAndEnrol, each with base_url: String
  messages.rs:799-      Failure; :953-955 the enrolment cases
  session.rs:159-188    dispatch_now: the four commands are served
                        here, before an open account sees them
  session.rs:200-234    out_of_phase: Start, Phase, ServerInfo and
                        SignOut pass in every phase
  session.rs:314-354    create_account -> create_account_over;
                        join -> Enrolment::enrol;
                        repair_and_join -> Enrolment::restore_keys
  session.rs:828-858    enrolment_refusal: EnrolmentError -> Failure,
                        `other => Failure::Internal` as the last arm
the ladder:
  enrolment.rs:88-93    Enrolment::create_account -> create_account_over
  enrolment.rs:114-129  enrol: trims, mints or reads the device id
                        (a meta write), then the first request
  enrolment.rs:139-174  restore_keys: reads the secret store, then the
                        device id, then the first request
  enrolment.rs:623-641  create_account_over: one POST, no storage
  enrolment.rs:748-815  EnrolmentError
  api.rs:143            the request URL is format!("{base_url}{path}")
the client:
  native.rs:110-118     client_with: connect timeout, TCP user timeout,
                        default redirect policy; fallback Client::new()
  native.rs:97-109      its doc comment argues the fallback runs only
                        where Client::new() panics
  reqwest 0.13.5        ClientBuilder::redirect(Policy) only stores the
                        policy; build() wraps it in tower's
                        FollowRedirect and has no failure for it
                        (async_impl/client.rs:1022-1035, read here)
the shell:
  core_account.dart:38-70   createAccount, enrol, restoreKeysAndEnrol
  connect_screen.dart:138, 149, 165-167, 202   the four places a join
                        or a create is sent
  refusal_text.dart:25-78   refusalSentence, with a default arm
  tool/measure/core_bridge_test.dart:66-67, 167-168, 248-249, 353-354
  test/core/core_secrets_test.dart:27-35   builds Command.enrol and
                        Command.restoreKeysAndEnrol
the Rust callers that change:
  tests/enrolment.rs, account_keys.rs, application_account.rs,
  attachments.rs, session.rs, golden_path.rs, live_support/mod.rs,
  live_account.rs, live_session.rs; bindings/flutter/examples/
  second_device.rs
```

## Implementation Strategy

1. **The verdict.** A new module in `keepclone-core`,
   `src/server_address.rs`, holds `verdict_on(typed: &str) ->
   AddressVerdict`. Empty when the text is empty after trimming.
   Unusable when `url::Url::parse` refuses it, when the scheme is
   neither `http` nor `https`, or when there is no host. Otherwise
   `Https` or `Http`, read from the parsed scheme. `AddressVerdict` is
   plain serde data in the vocabulary, so the bindings mirror it.
2. **The gate.** One private function in `enrolment.rs` answers
   `PlainHttpNotConfirmed` unless the confirmation is given or the
   verdict is `Https`. It is the first thing `enrol`, `restore_keys`
   and `create_account_over` do: before the device id is read or
   minted, before the secret store is read, before any request.
3. **The vocabulary.** `plain_http_confirmed: bool` on `CreateAccount`,
   `Enrol` and `RestoreKeysAndEnrol`; `Command::AddressVerdict` and
   `Reply::AddressVerdict`; `Failure::PlainHttpNotConfirmed`, mapped by
   its own arm in `enrolment_refusal`, never through `Internal`. The
   session serves the verdict in `dispatch_now` and lets it through
   `out_of_phase` in every phase. Doc comments say what each refuses
   and why; they reach the generated Dart.
4. **The client.** `client_with` sets `Policy::none()`. Its doc
   comment says why, and that the fallback still never returns, so it
   never returns a client that follows a redirect.
5. **The bridge.** Regenerate (`doc/toolbox.md`). `core_account.dart`'s
   three methods take `required bool plainHttpConfirmed` and put it on
   the command. `connect_screen.dart` passes `true` at its four call
   sites, with one comment above the first saying the screen does not
   ask yet and `B227` adds the question.
6. **Docs**, in the same change: see Files to Modify.

Shapes rejected on the way, beside the veto table:

- A check in `api::call`, under every request. It would gate the
  account's own calls too, and the confirmation is per command, not
  per request; the saved address is covered once confirmed
  (ADR-0044, "The rule").
- A resolver or `Http` port change: that is RFC014's option c, which
  the maintainer did not choose.
- Storing the confirmation: ADR-0044 says the saved scheme is enough.

## Files to Modify

```yaml
core/Cargo.toml:                   url in [workspace.dependencies]
core/crates/keepclone-core/Cargo.toml:  url, with one comment saying
                                   what it buys
core/crates/keepclone-core/src/server_address.rs:  new; the verdict
core/crates/keepclone-core/src/lib.rs:  the module and its re-export
core/crates/keepclone-core/src/enrolment.rs:  the gate, the argument
                                   on three functions, the error case
core/crates/keepclone-core/src/application/messages.rs:  the fields,
                                   the command, the reply, the failure;
                                   D036's two comments (:1282, :1843)
core/crates/keepclone-core/src/application/session.rs:  routing, the
                                   fields passed on, the failure arm
core/crates/keepclone-sync/src/http/native.rs:  the redirect policy
                                   and its comment
core/crates/keepclone-sync/tests/request_bounds.rs, or a new test file
                                   beside it: the redirect test
core/crates/keepclone-core/tests/*.rs:  the new argument; the new tests
core/bindings/flutter/examples/second_device.rs:  the new field
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/**: regenerated, never by hand
mobile/lib/core/core_account.dart: the required argument
mobile/lib/auth/connect_screen.dart:  true at four call sites
mobile/test/core/core_secrets_test.dart:  the new field
mobile/test/core/ (a test of core_account.dart): the argument crosses
mobile/tool/measure/core_bridge_test.dart:  passes true (an http stack)
core/doc/architecture/account.md:  a section on the confirmation and
                                   the verdict; the phases list gains
                                   the verdict; the SD's call gains the
                                   argument
core/doc/architecture/sync.md:     the trap on native.rs, beside
                                   "`rustls-no-provider` panics ..."
core/doc/slices/application/application.md:  a row for
                                   server_address.rs
doc/security.md:                   "Neither is built yet" and "Still to
                                   build": the core's half is built,
                                   the screen's is B227
doc/adr/0044-...md:                built: partial; built_note names
                                   B227's part. The prose is not edited
doc/adr/README.md:                 the 0044 row, as `cairn adr list`
                                   prints it
mobile/doc/architecture/auth.md:   one sentence under "The cleartext
                                   caution": the join passes the
                                   confirmation, and the screen does
                                   not ask yet
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Note the browser build's `.wasm` size before any change.
3. Add `url`; write `server_address.rs` and its table test.
4. Add the gate and the argument in `enrolment.rs`; the error case.
5. Change `messages.rs` and `session.rs`; carry `D036`'s comments.
6. Update every Rust caller; write the gate's tests.
7. Set the redirect policy; write the redirect test.
8. Run the three cargo lines; then the live tests on a stack of your
   own (`backend/README.md`), removed afterwards.
9. Regenerate the bindings; update the Dart callers and tests; the
   four `true`s.
10. Run the Flutter lines, the binding package's test and the
    browser build; note the `.wasm` size after.
11. Write the docs.
12. Name `D036` in the commit body without a keyword; `Closes B226`
    in the footer.

## What the tests must prove

The executor picks the mutation that shows each one can fail.

```yaml
the gate, through the session's commands (the contract a shell sees):
  - for each of CreateAccount, Enrol, RestoreKeysAndEnrol:
    - an http:// address without the confirmation answers
      Failure::PlainHttpNotConfirmed, the fake server saw no request,
      and the device is as before: no device id minted, nothing
      written to the secret store, the phase unchanged
    - the same address with the confirmation proceeds as an https://
      one does
    - an https:// address without the confirmation proceeds
  - text that is not a usable address, without the confirmation, is
    refused the same way and sends nothing (fail closed)
  - an http:// address in capitals is refused without the confirmation
the verdict:
  - each of the four answers, in one table
  - the scheme is read without regard to case, and surrounding
    whitespace is ignored
  - text reqwest would send over http reads as http (`http:host`)
  - a scheme other than http or https, and a missing host, read as
    unusable
  - Command::AddressVerdict is answered in NoAccount, Enrolled and Open
the client:
  - an answer of 307 that points at a second listener comes back as the
    307 itself, and the second listener sees no connection. Shown with
    http:// on both ends because the harness has no TLS; a client that
    follows no redirect follows none from https:// to http:// either
the bridge:
  - core_account.dart's three methods put plainHttpConfirmed on the
    command unchanged, true and false alike
nothing stored:
  - shown by reading, in the result: no meta row and no secret-store
    entry is written for the confirmation
```

## Boundaries

- **`ServerInfo` is unchanged.** It sends no credential, and Test
  connection must keep working on an `http://` address before anything
  is confirmed.
- **No gate on `Open`, a pass, `RestoreKeys` or any account command.**
  The confirmation covers the saved address afterwards (ADR-0044, "The
  rule").
- **Nothing stores the confirmation**: no `meta` row, no secret-store
  entry, no field in `ServerConfig`.
- **The `Http` port is unchanged**: no new `Unreachable` variant, no
  resolver, no second client. That is option c, not chosen.
- **The screen does not change for a person.** No warning, checkbox,
  hint text or caution change; `server_address.dart`, its test,
  `refusal_text.dart`, `golden_path_check.py` and the operator docs
  are `B227`'s.
- **No browser adapter.** The browser's `fetch` follows redirects by
  default; that is `F099`'s to settle, and the trap's prose may say so
  in one sentence.
- **The backend and the wire contract are unchanged**; ADR-0001 is
  untouched.
- **ADR-0044's prose is not edited**, only `built` and `built_note`;
  ADR-0042 is not edited (`doc/adr/00-RULES.md`).
- **`native.rs` changes only in `client_with` and its comment.** `B215`
  and `B217`, in the backlog, aim at the same file.
- **reqwest's version and features are unchanged.** No crate is added
  to `Cargo.lock`; only `keepclone-core`'s entry there gains `url`.
- **Generated files change only by regenerating**, and a second run
  changes nothing.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```yaml
core:
  - cd core && cargo fmt --check
  - cd core && cargo clippy --all-targets -- -D warnings
  - cd core && cargo test
  - cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core
      --test live_sync --test live_convergence --test live_account
      --test live_session --test live_attachments -- --ignored
      (on a stack of your own)
  - cd core && wasm-pack build bindings/wasm --release --target web
  - cd core && cargo clippy --target wasm32-unknown-unknown
      -p keepclone-wasm -- -D warnings
bindings:
  - cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen
      generate (twice; the second changes nothing)
  - cd mobile/packages/keepclone_core && fvm flutter test
mobile:
  - cd mobile && fvm dart format .
  - cd mobile && fvm flutter analyze
  - cd mobile && fvm flutter test
  - cd mobile && fvm flutter test tool/measure (needs the host library
      and a stack)
records:
  - cairn adr check
  - cairn arch check
```

Assumptions about the tree, to check before the first edit:

- `Command::Enrol`, `CreateAccount` and `RestoreKeysAndEnrol` are
  built only in `session.rs`, `tests/session.rs`, `tests/golden_path.rs`,
  `tests/live_session.rs`, `bindings/flutter/examples/second_device.rs`
  and the generated code.
- No test outside the live tests enrols at an `http://` address; the
  others use `https://notes.test`.
- The fake server answers whatever host a request names, so a test
  can use `http://notes.test` with it.
- `FakeServer::requests()` lists every request the fake saw.
- `refusalSentence` keeps its default arm, so a new `Failure` needs no
  Dart change to compile.
- `mobile/test/support/fake_core_client.dart` has no exhaustive switch
  over `Command`.
- No serialised `Command` fixture exists (JSON or Dart).
- `url` is in `Cargo.lock` at 2.5.8 and is not in the browser build's
  graph today.
- The backend answers no request with a redirect.

## Risks

- **A server behind a proxy that redirects** (Caddy moves `http://` to
  `https://` by default) shows at Test connection as "that address did
  not answer as a keepclone server". The words mislead. Name it under
  "Noticed" in the result for `B046` or `B227`; do not add a failure
  case here.
- **The browser build grows** by `url`, `idna` and the `icu_*` crates.
  The sizes before and after go in the result, so row 4 can be judged.
- **A field added to a command is a Dart analyzer error at every call
  site** (`core/doc/architecture/bindings.md`). `tool/measure/` is
  analyzed but not run by `fvm flutter test`.
- **The four `true`s look like the forgotten checkbox ADR-0044 warns
  about.** A reviewer reads row 2 and the comment above them; `B227`
  removes them.
- **A redirect test can pass for the wrong reason**: a second listener
  that is never reached because of a wrong port, or a read that times
  out. Its claim is the 307 coming back as an answer, not only the
  silence.
