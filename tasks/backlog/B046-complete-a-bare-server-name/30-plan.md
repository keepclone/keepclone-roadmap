# Plan: B046

## Open to veto

Prepared under a lead with the maintainer away. Each row is a default
taken here; a veto changes the row and the steps that name it.

| # | Question | Default taken | Why |
|---|---|---|---|
| 1 | How the completed address crosses | `Reply::AddressVerdict` gains `completed_address: Option<String>`; the `AddressVerdict` enum keeps its four data-less cases | The enum stays a Dart `enum`, so B227's switches and tests keep their shape; a new case with data would turn it into a freezed class and touch every match |
| 2 | Which reading the gate on `CreateAccount`, `Enrol`, `RestoreKeysAndEnrol` makes | Unchanged: `verdict_on` reads the text as sent and does not complete. Completion is a separate function the command alone uses | The gate judges what the request is built from (ADR-0044 r3, fail closed). A shell that ignores the completion and sends `notes.test` is refused, not quietly sent somewhere else |
| 3 | When the completed address is shown | Written into the field at the verdict, then `ServerInfo` goes in the same tap; no second tap | `ServerInfo` carries no credential (ADR-0044); the join controls, which do, come only after the person sees the completed address. A second tap would add a step to every bare-name join |
| 4 | What the field holds after the `https://` try fails | The completed `https://…` text stays | It shows what was tried; the person edits one word. Restoring the bare text would hide what was tried |
| 5 | The sentence that suggests `http://` | Appended to the `Offline` sentence: "If your server uses http://, put http:// in place of https://." | RFC014's review wording was "type http:// in front", which fits a field holding the bare name; under row 4 it holds `https://…` |
| 6 | Which refusals get that sentence | `Failure.offline` only, and only when this Test connection completed the address | Every transport failure, a TLS handshake against plain `http://` included, is `Offline`. `NotAKeepcloneServer`, `ServerUnavailable` and `UpgradeRequired` mean something answered over `https://` |
| 7 | The words for empty or unusable text | "Enter your server's address, such as notes.example.com." replaces "Enter a full address, including http:// or https://." | The old words demand a scheme the app now adds |
| 8 | A bare name holding `//` (`http//notes.test`) | Not completed; Unusable | `https://http//notes.test` would be a host named `http`; a doubled slash in a bare name is a mistyped scheme, not a path |
| 9 | A trailing slash on `ServerInfo` and `CreateAccount` | Folded in: both trim the base URL as `Enrol` already does | They join `/api/…` onto the untrimmed text, so `https://x/` asks `https://x//api/…`; the criterion "a trailing slash is handled the same way" needs it, and a typed `https://x/` has the same fault today |
| 10 | A button "Try http://" | None; a sentence only | RFC014 and the criteria ask for a message; a button that rewrites the field is a second way of changing the address to test |

## Messages and bindings

**Yes, both change.** `Reply::AddressVerdict` in
`core/crates/keepclone-core/src/application/messages.rs` gains a field,
so the Flutter binding is regenerated (`frb_generated.rs`,
`mobile/packages/keepclone_core/lib/src/rust/**`). `api.rs` and the
third-party stub for `AddressVerdict` do not change. Schedule it in a
build slot, one at a time (`core/doc/architecture/bindings.md`, "`api.rs`
and the two generated halves are a serial merge point").

## Analysis

```yaml
core/crates/keepclone-core/src/server_address.rs:
  verdict_on(typed): trim, Url::parse, host required, scheme https or
    http. Bare text fails: 'notes.test' and '192.168.1.10:8080' do not
    parse (no scheme); 'nas.lan:8080' and 'localhost:8080' parse with
    the scheme 'nas.lan' / 'localhost' and no host. Both are Unusable
  may_carry_a_credential(base_url, confirmed): the gate, over verdict_on
  verdict_on is pub at the crate root (lib.rs:124) for plain_http.rs
core/crates/keepclone-core/src/application/session.rs:171-176:
  Command::AddressVerdict -> Reply::AddressVerdict { verdict_on(typed) },
  in every phase, nothing sent
core/crates/keepclone-core/src/application/messages.rs:
  Command::AddressVerdict (~322-334), Reply::AddressVerdict (~836-839),
  enum AddressVerdict (~2126-2148). Doc comments cross into Dart (D040)
core/crates/keepclone-core/src/enrolment.rs:
  server_info_over (~619) and create_account_over (~643) pass base_url
  to api::call untrimmed; Enrolment::enrol and restore_keys trim it
  (~133, ~163, fn trimmed ~778). api::build is format!("{base}{path}")
core/crates/keepclone-sync/src/http/native.rs:55-70:
  any send error before headers is Unreachable::BeforeHeaders, which
  enrolment maps to Failure::Offline. So https:// against a plain-http
  listener is Offline, by reading; no test shows it
mobile/lib/core/core_account.dart:32-38:
  addressVerdict(typed) -> Future<AddressVerdict>
mobile/lib/auth/connect_screen.dart:
  _testConnection (115-137) reads _address.text.trim(), asks the
  verdict, stops on empty/unusable with _typeAnAddress (478), then
  ServerInfo(address). Every join reads _address.text.trim() again.
  The field is disabled while _busy. Setting the controller's text
  does not fire onChanged, so _addressChanged does not clear the verdict
mobile/test/support/fake_core_client.dart:193-215:
  _verdictOn answers by the scheme alone
mobile/test/auth/connect_screen_test.dart:61-90:
  uses 'notes.example.com' as the unusable example; it becomes the
  bare-name case
mobile/tool/measure/core_bridge_test.dart:68-71: the real core's verdict
docs naming the verdict or the sentence:
  core/doc/architecture/account.md:164-178
  mobile/doc/architecture/auth.md:240-258 ("Where the verdict comes from")
  doc/architecture/deployment.md:30-41 ("What the app accepts")
```

## Implementation Strategy

Core: a pure function beside `verdict_on`, `completion_of(typed) ->
Option<String>`, answers `https://` + the trimmed text when the text has
no scheme of its own, holds no `//`, and the result reads `Https` by
`verdict_on`. "Has a scheme of its own" is what `Url::parse` reads as
one, except `<name>:<port>` where everything after the colon up to the
first `/`, `?` or `#` is digits — that is a host and port. The command
answers `verdict_on(completed or typed)` and the completion. `verdict_on`
and the gate stay as they are (row 2).

Shell: `addressVerdict` returns a record `({AddressVerdict verdict,
String? completedAddress})`. `_testConnection` writes a completed
address into the field before it sends `ServerInfo`, sends `ServerInfo`
with what the field now holds, and remembers that it completed. On
`Failure.offline` after a completion the sentence gets row 5's addition.
Nothing else in the screen changes: an edit to `http://` is an edit, so
B227's untick, verdict and box apply.

Rejected:
- a fifth verdict case `Completed { address }`: row 1.
- `verdict_on` completing, so the gate passes a bare name: row 2.
- completing in Dart: a scheme rule in a shell (P001, ADR-0044 r3).
- trying `http://` automatically after `https://` fails: the person
  never typed `http://`, and ADR-0044 asks them to choose it.

## Files to Modify

```yaml
core/crates/keepclone-core/src/server_address.rs:
  completion_of, documented: what it completes and what it refuses
core/crates/keepclone-core/src/application/messages.rs:
  Reply::AddressVerdict.completed_address and its doc comment;
  Command::AddressVerdict's comment says the verdict is about the
  completed address when there is one
core/crates/keepclone-core/src/application/session.rs:
  the AddressVerdict arm answers both
core/crates/keepclone-core/src/lib.rs: completion_of beside verdict_on,
  if the table test reads it from outside
core/crates/keepclone-core/src/enrolment.rs:
  server_info_over and create_account_over trim the base URL (row 9)
core/crates/keepclone-core/tests/plain_http.rs:
  the completion table; the command's answer; the gate on a bare name
core/crates/keepclone-sync/tests/: https:// to a plain-http listener
  is Unreachable (in redirects.rs's harness or a file beside it)
regenerated: core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/**
mobile/lib/core/core_account.dart: addressVerdict returns the record
mobile/lib/auth/connect_screen.dart: _testConnection, _typeAnAddress,
  the Offline addition
mobile/test/support/fake_core_client.dart: the fake completes a bare
  name by the simplest rule (no "://" -> https:// + text), and answers
  completed_address
mobile/test/core/core_client_test.dart: the wrapper's record
mobile/test/auth/connect_screen_test.dart: the bare-name group; the
  unusable example becomes genuinely unusable
mobile/tool/measure/core_bridge_test.dart: the real core completes
docs:
  core/doc/architecture/account.md (the verdict section)
  mobile/doc/architecture/auth.md ("Where the verdict comes from")
  doc/architecture/deployment.md ("What the app accepts": a bare name)
```

## Task Checklist

1. Check the Definition of done's assumptions against the tree.
2. Core: `completion_of`, the command's answer, the field on the reply,
   the trim in `server_info_over` and `create_account_over`. Claims the
   tests must prove:
   - `notes.example.com`, `notes.example.com:8443`,
     `notes.example.com/keep`, `notes.example.com/`, `nas.lan:8080`,
     `localhost`, `localhost:8080`, `192.168.1.10:8080` and
     `[fd00::1]:8080`, each with surrounding whitespace too, answer
     `Https` and `https://` + the trimmed text.
   - text with a scheme (`https://…`, `http://…`, `http:notes.test`,
     `ftp://…`, `mailto:…`, `file:///…`, `http:`) answers as it does
     today, with no completed address.
   - `notes example.com`, `http//notes.test`, `notes.test:abc` and
     empty text answer `Unusable` or `Empty`, with no completed address.
   - `verdict_on` still reads a bare name as `Unusable`, and
     `CreateAccount`, `Enrol` and `RestoreKeysAndEnrol` with a bare
     base URL and no confirmation are refused with nothing sent.
   - `ServerInfo` and `CreateAccount` to `https://notes.test/` request
     the same URL as to `https://notes.test`.
   - the native client asked for `https://` from a listener that
     answers plain HTTP comes back `Unreachable`, not with a response.
3. Regenerate the binding; run the collision check.
4. Shell: the wrapper, the fake, the screen. Claims the tests must
   prove:
   - a bare name: the field holds the completed address when
     `ServerInfo` is sent, and `ServerInfo` carries it; later join
     commands carry it too.
   - the completed address is in the field while `ServerInfo` is still
     unanswered (the held fake).
   - `Offline` after a completion shows the `http://` sentence;
     `Offline` for a typed `https://` address does not; a refusal
     other than `Offline` after a completion does not.
   - putting `http://` in place of `https://` and testing again shows
     the warning and the box, Connect waits for the tick, and the
     joining command carries the `http://` address and the tick.
   - genuinely unusable text shows row 7's words and sends no
     `ServerInfo`.
5. The real core in `tool/measure`: a bare name answers `https` and the
   completed address.
6. Docs: the three pages under Files to Modify. Format, analyze, test.
7. Device step (Definition of done).

## Boundaries

- **Do not make the gate complete.** `may_carry_a_credential` and
  `confirmed_where_needed` read `base_url` through `verdict_on` as
  today; a bare base URL without the confirmation stays refused
  (ADR-0044 r3, fail closed).
- **Do not change the four `AddressVerdict` cases** or their meaning,
  and do not touch the third-party stub in
  `core/bindings/flutter/src/third_party/`.
- **No scheme reading in Dart under `lib/`.** The screen writes what the
  core answered; the only scheme reading stays in `FakeCoreClient`.
- **Do not try `http://` on the person's behalf**, and do not fill the
  field with an `http://` address: the person types it, and B227's
  warning, untick on edit and box apply unchanged.
- **Do not touch B227's warning, box, (i) dialog or their words**, nor
  `_mayCarryACredential`, nor the hint `https://notes.example.com`.
- **The field stays disabled while the verdict and `ServerInfo` are
  asked** (`enabled: !_busy`); the completion is written while it is.
- **Do not edit ADR-0044 or ADR-0042.** ADR-0044 r5's stale "today" is
  the maintainer's (B226's review).
- **`frontend/` is frozen**: its login screen keeps its old refusal.
- **`tool/golden_path_check.py` is unchanged**: it types a full URL.
- **No log line carries the address** (mobile CLAUDE.md, Logging).
- **No other message changes ride along** with this regeneration.

## Definition of done

Product checks, each run by the executor:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && wasm-pack build bindings/wasm --release --target web
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cd mobile && fvm flutter test tool/measure    # release library and a stack of your own, per its toolbox row
```

The regeneration line runs twice, with the toolbox's md5sum line
between, so a second run is shown to change nothing.

Device step, in a slot with the library packed (`cargo ndk` row), on
the emulator against a stack of your own on plain `http://`:

```text
type 10.0.2.2:<port> (no scheme), Test connection
see https://10.0.2.2:<port> in the field, then the Offline sentence
  with the http:// suggestion
put http:// in place of https://, Test connection
see the warning and the box; Connect disabled until ticked; join
```

Assumptions about the tree at 0119513b:

- `verdict_on` is the only reading of typed text in the core, and
  `Command::AddressVerdict` its only caller besides the gate.
- `Reply::AddressVerdict` is built only in `session.rs`, and read in
  Dart only by `core_account.dart`, `fake_core_client.dart`,
  `core_client_test.dart` and `tool/measure/core_bridge_test.dart`.
- `server_info_over` and `create_account_over` join the path onto the
  untrimmed base URL; `enrol` and `restore_keys` trim it.
- Any transport error in `native.rs`'s `exchange` before headers is
  `Unreachable::BeforeHeaders`, and enrolment maps it to
  `Failure::Offline`.
- `TextEditingController.text = …` does not call the field's
  `onChanged`, so writing the completion does not clear the verdict.
- No doc under `doc/`, `core/doc/` or `mobile/doc/` other than the
  three named says a bare name is refused.

## Risks

- A self-signed `https://` server whose CA the phone lacks fails the
  handshake as `Offline` too, and gets the `http://` suggestion. The
  sentence is conditional ("If your server uses http://"); what shows
  it is the device step against an `https://` stack, which this task
  does not run.
- A bare name whose `https://` answers something else (a router page on
  443) gets "not a keepclone server" and no suggestion (row 6). What
  shows it: a person on a NAS with keepclone on `:8080` who typed no
  port.
- `url` reads `nas.lan:8080` as the scheme `nas.lan`, so telling a
  host and port from a scheme is a rule of this task's own, not the
  parser's. A wrong rule completes `mailto:…` or refuses `nas.lan:8080`;
  what shows it is a row of step 2's table.
