# B234 result

Tip: `2f8b017d` on `fix/B234-picture-refused-by-a-proxy-sent-again`,
cut from `28dcc0ac`. Signal: S1, the lead's.

Steps the lead's brief took over: the branch base (28dcc0ac, not
main), both status changes (`roady task start` / `review` not run
here), and the commit (made under the lead's permission).

## Commit

```text
fix(sync): send a picture a proxy refused again, once it lets it through

Every blob 413 marked its picture too large for good, whatever the body.
A reverse proxy whose limit is below the server's cap answers 413 with
its own page, so a camera photo the server would take never left the
phone, even after the proxy was fixed.

Only a 413 naming blob_too_large marks a picture now. Any other is read
as a status no blob answer reads: the picture stays owed, the pass goes
on to the next upload, and every pass sends it again. The backend test
holds the read-path 413's body, which is now a contract.

Closes B234
```

## Summary

`blob_answer` (`http.rs`) reads a 413's body, through the parse the
record calls already used (`error_code`, split out of `Refusal::code`).
Only `{"error": "blob_too_large"}` is `TooLarge`. Any other 413 falls to
the existing `Refused` catch-all. No other arm moved, no control flow in
`transfer.rs` changed, no message, binding or shell change. The fake
server gained a proxy with a body limit in front of blob uploads.

Where to look: `http.rs` (the guard), `fake_server.rs` (`Proxy`), the
new tests, and the trap in `core/doc/architecture/attachments.md`.

## Acceptance Criteria

```yaml
AC1 413 without the code leaves the picture owed; a later 201 confirms:
  sync tests/attachments.rs:
    a_413_the_server_did_not_send_leaves_the_picture_owed_and_unmarked
      (HTML page, empty body, JSON naming another code: not refused,
      named rejected, not in too_large, Pending, sent again next pass)
    a_picture_a_proxy_refused_goes_up_once_the_proxy_lets_it_through
      (proxy removed: uploaded, account holds it, Confirmed)
  core tests/application_sync.rs:
    a_picture_a_proxy_refused_reads_owed_and_goes_up_once_it_lets_it_through
      (Owed, not in notes_with_pictures_too_large, a failed attempt not
      offline; then Delivered, account holds it, no failed attempt)
  can fail: all three fail on 28dcc0ac (refused not empty; uploaded
    empty; delivery TooLarge, not Owed)
AC2 the server's 413 still marks for good:
  unchanged tests a_picture_refused_too_large_is_never_sent_again,
  the_outcome_names_the_address_a_413_refused_and_the_one_it_stored,
  ending_the_waits_sends_no_picture_refused_as_too_large and the facade's
  too-large tests pass. can fail: with the guard inverted all three sync
  tests fail
AC3 docs say which 413 marks a picture:
  core/doc/architecture/attachments.md: the pending: line, too_large:
    case, "What each answer to an upload does" (the 413 split in two
    rows, the 400 row), transfer_pass(), and the trap "A 413 marks a
    picture only when the server says so" (binds http.rs, transfer.rs;
    `cairn context http.rs` lists it)
  doc/architecture/wire-contract.md: the blob cap paragraph and the
    account-full paragraph
  backend/README.md "Bounding one blob": the proxy's 413 keeps the
    picture and sends it again; later pictures go on (413) or wait
    (dropped connection); raising the limit is all it takes; let the
    server's 413 through unchanged (nginx `proxy_intercept_errors`).
    Still says to keep the proxy's limit above the cap; names only nginx
  also: core/doc/architecture/application-api.md (delivery, the status
    table, the "Either, and not the newer" paragraph),
    backend/doc/architecture/api.md (the body is a contract)
  can fail: on 28dcc0ac each of these said a proxy's 413 marks the
    picture (README: "the phone marks the picture too large ... for good")
AC4 [S1] a later picture under the proxy's limit goes up in the same pass:
  a_picture_under_the_proxys_limit_goes_up_in_the_pass_one_was_refused
    (PUT order large then small; uploaded [small], rejected [large],
    refused empty, ended Completed)
  can fail: fails on 28dcc0ac, and fails under S2 (a codeless 413 as
    Ended(ServerUnavailable)): the small picture is never sent
V5 backend: the read-path 413 names blob_too_large:
  AttachmentApiTest "an upload that lies about its length is refused all
  the same" asserts the body. can fail: with readCapped throwing a bare
  413 (ResponseStatusException), it fails at that assertion only
```

## Changes

```yaml
core/crates/keepclone-sync/src/http.rs:
  error_code() shared by Refusal::code and names_too_large(); the 413
  arm guarded by it; module doc, TooLarge and Refused docs
core/crates/keepclone-sync/src/transfer.rs: comments only
core/crates/keepclone-sync/src/blobs.rs: mark_too_large's doc
core/crates/keepclone-sync/src/wire.rs: BLOB_TOO_LARGE's doc
core/crates/keepclone-core/src/application/sync.rs: record_transfer doc
core/crates/keepclone-core/src/account/attachments.rs: too_large doc
core/crates/keepclone-sync/tests/support/fake_server.rs:
  Proxy { body_limit, page }, Proxy::answering_html,
  put_a_proxy_in_front; blob uploads only
core/crates/keepclone-sync/tests/attachments.rs: three tests
core/crates/keepclone-core/tests/application_sync.rs: one test
backend/src/test/.../AttachmentApiTest.kt: one assertion (V5)
docs: as AC3
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1974 passed, 0 failed, 63 ignored
cargo build -p keepclone-flutter:          builds, no regeneration
cargo build --target wasm32-unknown-unknown -p keepclone-wasm: builds
./gradlew test:                            BUILD SUCCESSFUL, 223 tests, 0 failed
cairn arch check / cairn adr check:        no findings
not run: live tests and any device or proxy stack (V6, the brief)
```

## Documentation

Updated as AC3. Left alone: `backend/.../ServerDtos.kt:31` ("the
upload's 413 is permanent") is a main-code doc comment, true of the
server's own 413; `doc/architecture/deployment.md` points to the README
and stays true; `messages.rs`'s `Delivery` docs stay true; no ADR edit.

## Follow-up

- Accepted cost of S1 (V2): the whole picture goes again on every pass
  while the proxy stays low, and the pass log says "the server refused
  1 picture upload" though it was the proxy.
- F155 (background upload) must carry the 413's body or code across its
  port, or the shell's 413 loses what this reads (plan, Risks).
- The record path's proxy 413 is B236.
