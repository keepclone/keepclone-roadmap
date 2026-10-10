# Result: B226

## Commit

On `fix/B226-send-no-key-to-an-unconfirmed-http-server`, committed by
the executor under the lead's permission:

```text
fix(auth): send no key to an http:// server unless the person said yes

The core sent the API key to any http:// address, and its client
followed a redirect from https:// to http://, replaying a 307's body,
which at enrolment holds the key. CreateAccount, Enrol and
RestoreKeysAndEnrol now take plain_http_confirmed and, without it,
refuse an address that is not https:// before anything is read, written
or sent. The client follows no redirect. AddressVerdict answers how the
core reads typed text, in every phase, for the screen that will ask.
Until B227 adds the question, the connect screen passes yes.

The regeneration carries D036's comments on the picture lists.

Closes B226
```

Steps the lead's brief took over: `roady task start` and
`roady task review` (the lead runs them), and the commit (made here,
on the task branch, with the lead's permission). Base: `86f316a7`.

## Summary

The core holds ADR-0044's rule now. The three commands that send or
receive a credential carry `plain_http_confirmed`; without it, an
address the core does not read as `https://` is refused with
`Failure::PlainHttpNotConfirmed` before the device id is minted, the
secret store is read or a request leaves. It fails closed: text that
is not a usable address is refused too. `Command::AddressVerdict`
answers how the core reads typed text (empty, unusable, https, http),
in every phase, with the parser reqwest sends with (`url`, now a direct
dependency of `keepclone-core`). The native client follows no redirect.
The bindings are regenerated; `core_account.dart` takes the
confirmation as a required argument, and the connect screen passes
`true` at its four places until B227 asks. Where to look first:
`enrolment.rs` (`confirmed_where_needed`), `server_address.rs`,
`native.rs` (`client_with`).

## Acceptance Criteria

```yaml
three commands take plain_http_confirmed; refused without it, proceed
  with it, https needs none; nothing sent, nothing changed:
  evidence: core/crates/keepclone-core/tests/plain_http.rs, 13 tests,
    all pass. Per command, three tests through Session::dispatch:
    http without -> Refused { PlainHttpNotConfirmed }, FakeServer saw
    no request, phase unchanged; Enrol also no device id row and an
    empty secret store; RestoreKeysAndEnrol also both secret-store
    entries and the device id unchanged and the server's material still
    absent, with the store refusing every read (a gate after the read
    would answer the store's failure). http with -> AccountCreated or
    Enrolled; https without -> the same. Plus unusable text and
    HTTP://NOTES.TEST refused, nothing sent.
  can fail (mutations, each reverted):
    gate refuses only Http       -> 1 fails (fail-closed test)
    gate lets everything through -> 5 fail
    gate after device_id / after the secret-store read
                                 -> 2 fail ("left: Some(<device id>)",
                                    "left: SecureStoreUnavailable")
  Failure::PlainHttpNotConfirmed has its own arm in enrolment_refusal,
  not the Internal fallback (session.rs).
the client follows no redirect, client_with and its fallback alike:
  evidence: core/crates/keepclone-sync/tests/redirects.rs, 1 test,
    passes: a POST answered 307 to a second listener comes back as 307;
    the second listener accepts no connection; a direct request then
    reaches it (200, one connection), so the silence is the client's.
  can fail: with .redirect(Policy::none()) removed it fails,
    "left: 200, right: 307".
  fallback: reqwest::Client::new() keeps the default policy and cannot
    be given another. ClientBuilder::redirect only stores the policy,
    so the builder fails only where Client::new() panics; the fallback
    never returns a client. Said in client_with's doc comment and in
    the trap. Read, not run.
the verdict in every phase, with a table test:
  evidence: plain_http.rs
    the_verdict_reads_a_typed_address_as_the_request_would_be_sent:
    21 rows over verdict_on, all four answers, case, surrounding
    whitespace, a tab inside the scheme, http:host as http, ftp, file,
    mailto, no host, a space in the host.
    the_verdict_is_answered_in_every_phase: Command::AddressVerdict
    answers Reply::AddressVerdict { Http } in NoAccount, Enrolled and
    Open, and sends no request.
  can fail: AddressVerdict taken out of out_of_phase's list -> fails
    ("left: Refused { failure: NoAccount }").
the core stores no confirmation:
  evidence: by reading. plain_http_confirmed reaches only
    confirmed_where_needed -> may_carry_a_credential in enrolment.rs
    and server_address.rs; no meta key, no secret-store entry, no
    ServerConfig field was added (grep over keepclone-core/src).
bindings regenerated; core_account.dart takes the confirmation;
  the screen passes yes; analyze and test clean:
  evidence: flutter_rust_bridge_codegen generate run three times; the
    hashes of frb_generated.rs and lib/src/rust/ match across the last
    two (the toolbox's md5sum line); the collision line prints nothing.
    core_account.dart's three methods take `required bool
    plainHttpConfirmed`; mobile/test/core/core_client_test.dart, group
    "the three ways onto an account carry the confirmation unchanged",
    2 tests (true, false) check the commands sent. connect_screen.dart
    passes true at its four places (five calls). fvm flutter analyze:
    No issues found. fvm flutter test: All tests passed, +2246.
  can fail: a wrapper that dropped or fixed the value fails one of the
    two tests; without the field the file does not compile.
the live tests pass the confirmation and still pass:
  evidence: live_support, live_account, live_session pass true;
    KEEPCLONE_SERVER_URL=http://localhost:8226 on the stack
    keepclone-b226 (with the maintenance override sync.md names):
    live_account 6, live_attachments 4, live_convergence 20,
    live_session 2, live_sync 5 passed, 0 failed.
the trap on native.rs:
  evidence: core/doc/architecture/sync.md, "reqwest follows a redirect
    from https:// to http:// unless told not to", trap binds
    native.rs. cairn arch check: no findings.
account.md, security.md, ADR-0044's built:
  evidence: account.md gains "A credential goes to an address that is
    not https:// only once confirmed" (the three commands, the order of
    the gate, fail closed, the verdict's four answers, nothing kept);
    the SD's call and the phases list gain the argument and the
    verdict. security.md: the core's half is built, the screen does not
    ask yet, B227. ADR-0044: built partial, built_note names B227's
    part; the prose is untouched; README row to match. cairn adr check:
    no findings.
D036's two comments ride with this regeneration:
  evidence: Card.attachments and Note.attachments in messages.rs now
    say the list is what is drawn and leaves out a deleted picture
    this device holds no bytes for, naming attachments.md; the
    generated messages.dart carries both. D036 is named in the commit
    body without a keyword.
cargo fmt, clippy, test and the browser build clean:
  evidence: cargo fmt --check exit 0; cargo clippy --all-targets -- -D
    warnings exit 0; cargo test --no-fail-fast 1862 passed, 0 failed,
    60 ignored; wasm-pack build bindings/wasm --release --target web
    done; cargo clippy --target wasm32-unknown-unknown -p
    keepclone-wasm -- -D warnings exit 0.
```

## Changes

```yaml
core/Cargo.toml, crates/keepclone-core/Cargo.toml, Cargo.lock:
  url 2.5 as a direct dependency of keepclone-core, with what it buys;
  the lock gains one line in keepclone-core's entry, no new crate
crates/keepclone-core/src/server_address.rs (new):
  verdict_on, and may_carry_a_credential, the rule it decides
crates/keepclone-core/src/enrolment.rs:
  the argument on create_account, enrol, restore_keys and
  create_account_over; confirmed_where_needed first in each;
  EnrolmentError::PlainHttpNotConfirmed
crates/keepclone-core/src/application/messages.rs:
  the field on three commands; Command::AddressVerdict,
  Reply::AddressVerdict, enum AddressVerdict;
  Failure::PlainHttpNotConfirmed; ServerInfo's comment; D036's two
crates/keepclone-core/src/application/session.rs:
  the verdict served in every phase; the field passed on; its own arm
crates/keepclone-core/src/application.rs, lib.rs:
  AddressVerdict re-exported; the module; verdict_on at the root
crates/keepclone-sync/src/http/native.rs:
  client_with sets Policy::none(); its doc comment says why
tests: plain_http.rs and keepclone-sync/tests/redirects.rs (new); the
  argument at every Rust call site (false for https://notes.test, true
  for the live tests and second_device.rs)
core/bindings/flutter/src/third_party/.../messages.rs: the enum's stub
regenerated: frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/**
mobile/lib/core/core_account.dart: required plainHttpConfirmed on three
mobile/lib/auth/connect_screen.dart: true at four places, one comment;
  imports the bindings with `hide AddressVerdict`
mobile tests: core_client_test.dart (the crossing), core_secrets_test.dart,
  packages/keepclone_core/test/secrets_test.dart, tool/measure/
  core_bridge_test.dart (true: an http stack)
docs: core account.md, application-api.md, sync.md (the trap),
  slices/application/application.md; doc/security.md; ADR-0044's built
  and built_note; doc/adr/README.md's row; mobile auth.md
```

## Tests

```yaml
cd core && cargo fmt --check:                         exit 0
cd core && cargo clippy --all-targets -- -D warnings: exit 0
cd core && cargo test --no-fail-fast:                 1862 passed, 0 failed, 60 ignored
live tests on keepclone-b226 (port 8226):             37 passed, 0 failed
  first run failed one test, a_rejoin_after_a_collected_purge..., "no
  tombstone collected in 60 s": the stack was started without the
  maintenance override sync.md asks for. Restarted with it, all pass.
cd core && wasm-pack build bindings/wasm --release --target web: done
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings: exit 0
codegen twice, hashes equal; collision line prints nothing
cd mobile/packages/keepclone_core && fvm flutter test: +20, all passed
cd mobile && fvm dart format .:                        1 file changed, then clean
cd mobile && fvm flutter analyze:                      No issues found
cd mobile && fvm flutter test:                         +2246, all passed
cd mobile && KEEPCLONE_SERVER_URL=http://localhost:8226
  KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so
  fvm flutter test tool/measure:                       +5, all passed
cairn adr check / cairn arch check:                    no findings
device: none; the plan names no device check, and nothing on the
  screen changes
```

The browser build's `.wasm` (row 4):

```yaml
before (86f316a7): 1,781,514 bytes
after:             1,781,531 bytes (+17)
why so little: the browser binding calls no enrolment yet, so the
  linker drops url and idna; `cargo tree --target wasm32-unknown-unknown
  -p keepclone-wasm -i url` now lists url under keepclone-core. The
  cost arrives when F099 builds a lifecycle on Enrolment.
```

## Documentation

Updated: as listed under Changes. Left alone on purpose: ADR-0044's
prose and ADR-0042 (00-RULES); `server_address.dart`, its test,
`refusal_text.dart`, `golden_path_check.py` and the operator docs
(B227's).

## Follow-up

- Noticed: `server_address.dart`'s header says "The core has no verdict
  for it — no command answers one". The core's verdict has no notion
  of local, so it stays roughly true; B227 deletes the file.
- Noticed (the plan's Risk, for B046 or B227): a server behind a proxy
  that redirects (Caddy moves `http://` to `https://` by default) now
  shows at Test connection as "that address did not answer as a
  keepclone server", which misleads.

## Noticed by the review

- `mobile/doc/architecture/auth.md` has one unwrapped paragraph with a 101-character line.
- ADR-0044 evidence item r5 still says the client follows redirects "today"; the client now follows none. An ADR changes only on the maintainer's word: for the maintainer to read.
- Only the live tests show that a confirmed http:// account can still open, sync and run account commands; `cargo test` has no such test.

Branch `fix/B226-send-no-key-to-an-unconfirmed-http-server`, tip `52a4a96a`, cut from main `86f316a7`.
