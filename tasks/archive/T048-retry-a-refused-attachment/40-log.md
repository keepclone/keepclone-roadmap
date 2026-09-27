# T048 — log

Branch `feat/T048-retry-a-refused-attachment`, cut from `4f4693cf`
(the lead's `main` at hand-off; the branch keeps the task directory's
slug although the task was re-scoped).

## Baseline, before the first edit

```yaml
core cargo test --no-fail-fast:  1417 passed, 0 failed, 53 ignored
grep retry_refused / clear_too_large_marks in core:  10
grep MAX_PLAINTEXT_BYTES in core:                     8
grep max_blob_bytes in wire-contract.md + api.md:     0
git diff --name-only main -- mobile frontend doc/adr messages.rs: 0
backend ./gradlew test: 207 run, 2 failed
```

The backend baseline is not a clean one: Gradle compiled the test
sources after the two new tests were written and the main sources
before the controller's field was, so its two failures are
`server info publishes the configured ceiling in bytes` and
`server info publishes the default blob ceiling in bytes` — the new
tests, failing against main's controller. The other 205 passed.

## The unreachable read ends `Completed`, and the test said otherwise

The first draft of `an_unreachable_cap_read_keeps_the_number_said_before`
asserted the offline pass ended `Unreachable`. With nothing owed and no
pull, the pass makes no call but the read, and the plan says the read
sets no offline and moves no status: `Completed` is the designed answer.
The assertion now says so ("the read sets no offline"). The same fact is
on `core/doc/architecture/application-api.md` beside "Either, and not
the newer", which claimed a transfer with nothing to send asks nothing.

## Tests that hold a call met the read as the first call

`application_transfer.rs` holds "the transfer's first call" and means
the upload (or the download, or the storage read at index 1). With the
read first, eight of them held the read instead. They now arrange a
shell whose session has read the cap (`a_shell_that_has_read_the_cap`:
one transfer pass before the picture), so every held index keeps its
meaning; a new test holds the read itself
(`a_keystroke_is_answered_while_the_cap_read_is_out`). The passing
`a_keystroke_is_answered_while_an_upload_is_out` was one of them: it
passed while holding the read, so its claim had gone hollow without a
failure. `application_sync.rs`'s "a pass with nothing to move ends in
its first step" now runs one transfer first, and `session.rs`'s
signed-out transfer answers every call rather than one — the read's
401 signs nothing out, the upload's does.

## Beyond the plan's file list

- `backend/tool/smoke_test.py` gains a check that `/server/info` names
  `max_blob_bytes`: `backend/CLAUDE.md` asks for one per new guarantee.
- The fake server gained `stop_publishing_max_blob_bytes`,
  `answer_server_info_with` and `server_info_reads`, for the claims the
  plan lists (a server naming none; a 5xx, 401 and 426 on the read).
- The engine's read lives in a module of its own, `limits.rs`, rather
  than in `transfer.rs`; `core/doc/slices/sync/sync.md` lists it.

## The gate's `git diff … main` line and a moving `main`

`main` moved to `5bd312a6` during the work (B085 and an editor fix), so
`git diff --name-only main -- mobile frontend doc/adr messages.rs`
lists five `mobile/` files this branch never touched. Judged against
the base instead: `git diff --name-only 4f4693cf -- …` is 0.

## The device walk

Not run: the emulator is in use elsewhere and a release APK build would
contend for the shared target. Owed to the next device batch, with its
commands in `50-result.md`.

## Tip

The branch's tip is `a4869d0ab1d929b1ec7f6994e161dd72d29b719b`
(three commits on `4f4693cf`; the last carries `Closes T048`). Status
left `in-progress` for the lead's `roady task review`.

## Review round 1 (on a4869d0a)

A fresh reviewer, detached at `a4869d0a` in its own worktree. Gates
re-run at the tip: core `cargo test --no-fail-fast` 1431 / 0 / 53,
`cargo fmt --check` and `cargo clippy --all-targets -- -D warnings`
clean, backend `./gradlew test` 207 run and green, `cairn arch check`
clean. The binding regeneration was not re-run: nothing under
`core/bindings`, `mobile/` or `messages.rs` moved, and `lib.rs` lost
only constants nothing outside the crate names.

### The SD walked

```text
SD  a transfer pass's first step, with the read

 shell/app            engine (transfer_start)                    server
 TransferPass ─▶ transfer=None, moved cleared
                 stopped()? ── SignedOut / UpgradeRequired ─▶ Ended(0, stop)
                   (no read: a stopped device asks nothing)
                 free + walk (one transaction), owed uploads read
                 limits_read? no ─▶ park Out::Limits
                                     GET /server/info, no headers,
                                     Carries::Nothing ───────────────▶
   cancel (background/leave) ─▶ transfer=None; limits_read stays
                                 false; late answer: ticket mismatch,
                                 writes nothing; next pass asks again
                 ◀── 200 JSON {max_blob_bytes: n} ── meta=n, read=true
                 ◀── 200 JSON, no field ──────────── meta=10 MiB, read=true
                 ◀── non-200 / unreachable / not JSON ─ nothing, unread
                 (never through stop_or_response: no record_state,
                  no Ended(Unreachable))
                 next_call: uploads (planned before the read), then
                 downloads, else Ended(Completed)
 app: record_transfer(Completed) in the transfer's slot
```

- **A failed read with nothing owed ends `Completed`.** Honest for the
  status a person sees: `is_offline` is either slot, so an unreachable
  record pass still shows offline, and before this change the same pass
  asked nothing and ended `Completed` too. Nothing is hidden that was
  shown before; the read's evidence of unreachability is dropped by
  design (the trap says so).
- **An old server after a newer one**: a 200 naming no field overwrites
  a kept larger number with 10 MiB. Right: the server that said the
  larger number is not the one answering, and 10 MiB is the conservative
  reading ADR-0029 already applies to a missing version. Worst case a
  picture that server would take is refused on the device, never lost.
- The meta row's parse failure reads 10 MiB; a move to another account
  drops it (`clear_account_data` rebuilds every table; pinned by
  `enrolment.rs`).
- **The refusal**: one seal path (`attach_picture` → `describe_picture`,
  size first); the picker, paste and camera all reach it through the one
  `AttachPicture` operation. A server number below the envelope gives a
  0 limit and "That picture is too large to attach." for every picture:
  true of that server (V7).
- **V6**: a picture sealed before the first read (10 MiB assumed) is
  already in the plan's uploads when the read lands, goes out and is
  marked 413 for good (`keepclone-sync` `a_picture_refused_too_large_
  is_never_sent_again` attaches before the first pass at a cap of 8).
- **The read's 401/426** record nothing: `limits_answered` touches only
  `meta` and `limits_read`. No offline, no stall, no account state.
- The removed retry took nothing else: `blobs::pending`'s SQL,
  `mark_too_large`, `BlobExchange::TooLarge`, `Delivery::TooLarge`,
  `notes_with_pictures_too_large`, `AttachmentService` and the 413 body
  are untouched in the diff; only comments moved.

### Mutations

| # | mutation | caught by |
| - | --- | --- |
| 1 | never read (`owes_limits_read` false) | 10 tests: sync `a_transfer_pass_reads_…`, `an_open_session_…`, `the_cap_read_carries_no_token`, …; core `a_picture_over_the_servers_cap_…`, `the_servers_cap_holds_after_a_reopen…`, `a_keystroke_is_answered_while_the_cap_read_is_out`, enrolment's move test |
| 2 | read on every pass | `an_open_session_reads_the_servers_cap_once`, `a_cap_read_the_server_fails…`, 8 of the re-based `application_transfer.rs` tests, `application_sync.rs` |
| 3 | a failed read taken as 10 MiB | `a_cap_read_the_server_fails…`, `an_unreachable_cap_read…` |
| 4 | a 200 without the field keeps the old number | sync `a_server_that_names_no_cap_is_read_as_the_default` |
| 5 | the read after the uploads | sync `a_transfer_pass_reads_the_servers_cap_before_its_first_upload` only |
| 6 | no envelope subtraction | core `before_the_server_has_said_…`, `a_picture_over_the_servers_cap_…`, `the_servers_cap_holds_after_a_reopen…` |
| 7 | a failed read marks the read done | `a_cap_read_the_server_fails…`, `an_unreachable_cap_read…` |
| 8 | the read's 401 records `SignedOut` | `a_401_or_a_426_on_the_cap_read_signs_nothing_out_and_stops_nothing` |
| 9 | `max_blob_bytes` survives a move to another account | enrolment `a_move_to_another_account_forgets_the_first_servers_blob_ceiling` |
| 10 | backend publishes 10485760 whatever is configured | `AttachmentApiTest` `server info publishes the configured ceiling in bytes` |

**The hollow test is not fixed, only re-arranged.** Under mutation 2
(the read in front of every pass) `a_keystroke_is_answered_while_an_
upload_is_out`, `…_while_a_download_is_out` and `…_while_the_storage_
read_after_a_507_is_out` all still pass: `held_against_unheld` holds
the `held`th call without asserting what it is, so each holds the read
(or, for index 1, the upload) and the pass still converges. At the tip
they hold the right call only because `a_shell_that_has_read_the_cap`
arranges it; nothing fails when that arrangement stops being true, which
is exactly how the first one went hollow.

### Defects

1. `core/crates/keepclone-sync/src/limits.rs:78-82` (`usable`) and
   `wire.rs` `ServerLimits`: any JSON object in a 200 is "the server's".
   `{}` (or any JSON a proxy, captive portal or another service answers
   with 200) deserialises with `max_blob_bytes: None`, is read as
   10 MiB, overwrites a kept smaller number and marks the read done for
   the session. A picture between the two is then sealed, sent and
   refused 413 for good — the loss this task exists to prevent. The
   function's own doc ("every answer that is not a 200 whose body reads
   as the server's own") and the trap's "a body that is not the
   server's JSON: nothing written" both claim otherwise. Enrolment
   already has the test for "the server's own": `service ==
   "keepclone"` (`enrolment.rs:564`). Fix: `ServerLimits` carries
   `service` and `usable` answers `None` unless it is `keepclone`; a
   test answering the read with a 200 `{}` keeps the number said before
   and asks again.
2. `core/crates/keepclone-core/tests/application_transfer.rs:180-207`
   (`held_against_unheld` / `a_pass_holding`): the held call is not
   identified (above). Fix: assert what the held call was — e.g. the
   fake's last request after the held call is `PUT /attachment/blobs/…`,
   `GET /attachment/blobs/…`, `GET /account/storage` — so a new first
   call fails these tests instead of hollowing them.

### Doc nits

- `core/doc/architecture/application-api.md:360`: one 100-column line
  ("very next answer, and stays: nothing clears it. There is no …");
  the paragraph was not reflowed.
- `core/crates/keepclone-core/src/application/sync.rs:99-102`: "a
  transfer with nothing to send asks the server nothing and completes"
  — the page it mirrors was updated to name the once-a-session read;
  the comment was not.
- `core/crates/keepclone-core/tests/attachments.rs:379`:
  `account_on_file`'s doc comment ("An account over a database file, so
  a second connection can reach the rows under it") now sits on the new
  `keyring_json()`; `account_on_file` at 403 has none.
- `a_keystroke_is_answered_while_the_cap_read_is_out` says "the upload
  went after it" but checks only that the blob is stored; mutation 5
  (read after the uploads) passes it. Checking the order of
  `server.requests()` would make the sentence the assertion.

The wire pages, `backend/README.md`, compose, the server slice's page
and registry, and the trap (heading as a claim, `binds:` block, prose;
`cairn arch check` clean) are true and carry no narration. Rust and
Kotlin lines are within 80 columns.

### Verdict

`accept after fixes`, smallest first:

1. The three doc nits (reflow, `sync.rs` comment, the moved test doc
   comment) and the order check in `…_while_the_cap_read_is_out`.
2. Defect 2: the held call asserted in `held_against_unheld`.
3. Defect 1: `service == "keepclone"` required of the read's 200, with
   its test.

### Findings to file

- `AttachmentService.readCapped` computes `(maxBlobBytes + 1).toInt()`:
  a configured `max-blob-size` of 2 GiB or more overflows. Now that the
  number is an operator's lever with a README section, it is reachable.
- `server.tomcat.max-swallow-size` is fixed at 11MB and documented as
  having to clear `max-blob-size`; a raised cap outgrows it and turns
  the 413 into a reset (`application.yml:22-31`). `backend/README.md`'s
  "Bounding one blob" names the proxy but not this.

## Round 2 (on eb6f78e3)

Tip `eb6f78e37779ec740c83247eb3ed06a5fe7c6227`, rebased onto
`5bd312a6` (`git rebase 5bd312a6`, no conflicts, `application-api.md`
included). Three commits, the fixes folded into the code and doc
commits; `Closes T048` on the last only.

- **The `{}` 200 alone could not test the service check.** With
  `service` a required field of `ServerLimits`, `{}` already fails to
  parse, so the check could be removed and the `{}` case still pass —
  tried: it did. The test answers the read with two foreign bodies,
  `{}` and `{"service": "portal", "max_blob_bytes": 10}`; with the
  check disabled the second fails (kept 10, not 4096).
- **The held call is identified by the fake's last request once the
  held call was polled.** A call reaches the fake only when polled, so
  after `block_on` of the held call the last request is the one it
  sent. With "read on every pass" forced, all three held-call tests
  (and eight others in the file) now fail.
- `SERVICE` is one constant in `keepclone_sync::wire`; enrolment's check
  uses it too.
- `./gradlew test` answered from Gradle's cache after the rebase (the
  backend's inputs had not moved); it was run again with `--rerun` so
  the count is a real run.

## Review round 2 (on eb6f78e3)

The same reviewer, detached at `eb6f78e3`. Read: the round-2 notes above
and `git diff a4869d0a..eb6f78e3 -- core backend doc` (`notes.rs`,
`tests/application.rs` and the other `application-api.md` hunks are the
rebase's, F126/B085).

### Gate, re-run

```yaml
cargo fmt --check:                               clean
cargo clippy --all-targets -- -D warnings:       clean
cargo test --no-fail-fast:                       1440 passed, 0 failed, 53 ignored
flutter_rust_bridge_codegen generate, then
  git status --porcelain core/bindings/flutter mobile/packages:  0 lines
./gradlew test --rerun:                          BUILD SUCCESSFUL
new Rust lines over 80 columns:                  0
```

### Mutations, each reverted

| mutation | result |
| --- | --- |
| 2: read on every pass | all three held-call tests fail on the new assertion ("held Some((Get, "/server/info")), not Put /attachment/blobs/", the 507 one holds the PUT, not `/account/storage`), plus eight others in `application_transfer.rs` |
| defect 1: the `service` check off | `a_200_that_is_not_the_servers_answer_keeps_the_number_said_before` fails on the portal body: kept 10, not 4096 |
| 5: the read after the uploads | `a_keystroke_is_answered_while_the_cap_read_is_out` fails on the held-call assertion; with that line removed, the order assertion alone fails too (`[PUT …, GET /server/info]`) |

**The portal body pins the claim.** With `service` a required field,
`{}` fails to parse whatever the check says, so it tests the parse and
not the check: the executor is right about that. `{"service": "portal",
"max_blob_bytes": 10}` parses, names a number different from both the
kept 4096 and the default, and is taken only if the check goes. Kept
4096 and a second read on the next pass are both asserted, so the read
is still owed, not merely left unwritten. Keeping `{}` as well is
harmless: it pins the parse half.

### Doc against code

- `usable`'s doc comment and `wire::SERVICE` / `ServerLimits` say what
  the code does. Enrolment uses the same constant.
- The trap's "a failure" row is true, but its new sentence is hard to
  read ("so a proxy's or a captive portal's `{}` is no server naming no
  number"), and the case it names, `{}`, is the parse and not the
  `service` check. Something like "a body whose `service` is not
  `keepclone`, which is what a proxy's or a captive portal's page is"
  would be clearer. A nit, not a blocker.
- `application/sync.rs`'s `is_offline` comment, the reflowed
  `application-api.md` paragraph (69-72 columns) and
  `account_on_file`'s doc comment are fixed.

### Outside T048

- `keystroke_over_a_session.rs:456`
  `a_tick_costs_the_same_late_in_a_session` failed once ("costs 2.05
  times the first") in the mutation run with the `service` check off, a
  mutation that cannot reach it. It passed in the gate run. It is a
  timing ratio, so this looks like load. Worth a line on whoever owns
  that measure if it recurs.

### Verdict

`accept`. Both round-1 defects are fixed and each fix is pinned by a
test that fails without it. The one trap-wording nit can go in with the
next edit of that page.

Accepted by the lead after smoothing the trap's "a failure" sentence (a proxy's answer is never taken for a server naming no number), amended into the doc commit; the tip at accept is the sha `roady task accept` records.
