# Log: B046

Executed under a lead, with the maintainer away. The lead took over the
status changes, `roady task review` and the store's commit; the commit
in the worked repository is the executor's, by the lead's permission.

## Assumptions about the tree, checked at f35f1335

The plan was written at 0119513b; f35f1335 adds B161, which touches no
file of this task.

| Assumption | Held? | What showed it |
|---|---|---|
| `verdict_on` is the only reading of typed text; `Command::AddressVerdict` its only caller besides the gate | yes | `grep verdict_on core/crates`: `session.rs`, `server_address.rs` (`may_carry_a_credential`), `lib.rs` re-export, `tests/plain_http.rs` |
| `Reply::AddressVerdict` built only in `session.rs`; read in Dart only by the four files named | yes | grep over `core/crates` and `mobile/{lib,test,tool}`; `connect_screen.dart` reads the wrapper's answer, not the reply |
| `server_info_over` and `create_account_over` join onto the untrimmed base URL; `enrol` and `restore_keys` trim | yes | `enrolment.rs`: `trimmed(base_url)` at the top of `enrol` and `restore_keys` only |
| Any transport error before headers is `Unreachable::BeforeHeaders`, mapped to `Failure::Offline` | yes, and wider | `native.rs` `exchange`: `.ok_or(Unreachable::BeforeHeaders)`. `api::classify` maps *every* `Err` to `Wire::Unreachable` with no arm per variant, so B162's `NotConnected` ends as `Offline` with no change here |
| `TextEditingController.text = …` does not call `onChanged` | yes | Flutter calls `onChanged` from user edits only; the widget test that holds `ServerInfo` shows the verdict survives the write |
| No doc other than the three named says a bare name is refused | yes | grep for "full address", "including http", "unusable" over `doc/`, `core/doc/`, `mobile/doc/`: only `core/doc/architecture/account.md` and `mobile/doc/architecture/auth.md` |

## Where the plan changed

- **The `https://`-to-plain-`http://` test lives in the core, not in
  `keepclone-sync`.** The plan put it beside `redirects.rs` and asked
  only that the native client come back `Unreachable`. It is
  `plain_http.rs::https_to_a_plain_http_server_is_offline` instead:
  `Session::new` over the real `NativeHttp`, a `std::net` listener that
  answers a 400 in plain text, and `ServerInfo` answering
  `Failure::Offline`. That covers the adapter and enrolment's mapping in
  one test, which is the claim the screen's sentence rests on, and what
  the lead asked to re-check after B162.
- **`completion_of` drops tabs and line breaks before it reads a
  scheme**, as `url` does. Without it, `ht\ttp:8080` (which `url` sends
  as `http://8080/`, verdict `Http`) completed to
  `https://ht\ttp:8080`, read by `url` as `https://http:8080`. A row of
  the table holds it.
- **`http` and `https` are always a scheme**, also outside the plan's
  wording: `http:8080` is what `url` sends as `http://8080/`, and the
  `<name>:<digits>` rule alone would have completed it to a host named
  `http`.
- **The screen-test fake completes any text with no `://`**, so the
  "genuinely unusable" example is `ftp://notes.example.com`, not
  `notes example.com`; the core's table owns the finer rule.
- A trap went into `core/doc/architecture/account.md`: "`url` reads
  `nas.lan:8080` as a scheme, not a host and port", bound to
  `server_address.rs`.

## Rebase onto B162 (ce7a63db)

The first commit was 69fb365b on f35f1335. `git rebase ce7a63db` applied
it with no conflict; the tip is 0f8f4e76. B162 makes the native adapter
answer `Unreachable::NotConnected` for a connect error, a failed TLS
handshake included. `api::classify` still maps every `Err` to
`Wire::Unreachable`, so enrolment needed no change. Shown, not read:
with `classify` temporarily answering `ServerUnavailable { status: 599 }`
for `NotConnected` alone, `https_to_a_plain_http_server_is_offline`
failed with `left: Refused { failure: ServerUnavailable { status: 599 } }`,
so the test goes through `NotConnected` after the rebase. The whole
Definition of done ran again on 0f8f4e76, and the device step ran on a
build from it.
- 2026-10-13 review round 1 at 0f8f4e76: exit accept, 0 findings, 2 nits (a test name saying "as before"; a tab inside the text kept in the completed address shown in the field), no RFC; the reviewer ran its own probes (8 mutations, all red where expected). The lead folds both nits in as a round 2 and asks the same reviewer for a diff re-check.

## Review round 2

- Nit 1: `text_with_a_scheme_of_its_own_is_read_as_before_and_not_completed`
  is now `text_with_a_scheme_of_its_own_is_not_completed`.
- Nit 2: `completion_of` builds the address from the text as `url` reads
  it (tabs and line breaks dropped), not from the trimmed text. New test
  `a_tab_or_line_break_inside_a_name_is_left_out_of_its_completion`,
  red before the fix: `left: … Some("https://notes.exa\tmple.com")`,
  `right: … Some("https://notes.example.com")`. The doc line in
  `core/doc/architecture/account.md` that said "the trimmed text" now
  says so too. No message changed, so no regeneration. Folded into the
  one commit; tip c5a6880a.
- 2026-10-13 review round 2 at c5a6880a: exit accept, 0 findings, no RFC; the reviewer ran the new test's mutation and the gates itself (1889 passed, 0 failed, 60 ignored; flutter 2282).
