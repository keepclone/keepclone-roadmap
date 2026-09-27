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
