# Log — D016

- 2026-10-10 preparer: device B needs no sync of its own before opening
  the note. The F112 review read it as missing one, but `Command::Open`
  already runs the bootstrap pull (`application/session.rs` `open`). The
  sync that is missing is the first device's: without it the pull
  brings nothing and `OpenNote` is refused `NoSuchNote`.
- 2026-10-10 preparer: none of D021, D034, D037, `golden_path_check.py`
  or the live tests runs a second device against the app, so nothing in
  the task's scope was already done.
- 2026-10-10 executor: the plan's assumptions held on 17dc452d.
  `second_device.rs` sent Enrol, Open, OpenNote, Edit, SyncPass;
  `measure.dart`'s `runSecondDevice` is the only caller and passes
  `KEEPCLONE_NOTE_ID`; `OpenView`/`ViewCount`/`ViewWindow` answer `Card`s
  with `id` and `title`; the key dialog shows Server, API key and
  Recovery code, and the code worked as `KEEPCLONE_SECRET`. Only the
  row's lines moved: 900-930 rather than 866-896.
- 2026-10-10 executor: the risk "the view is empty right after the
  bootstrap" did not happen: the Notes view listed every synced note.
  Open answers `Opened` even when its first pull did not complete, so
  the title path stops on a non-completed pull with its own sentence
  rather than calling the title wrong.
- 2026-10-10 executor: the first device run's stop sentences read
  `(1 notes there)` and showed escaped double quotes, because `main`
  prints the error with `{:?}`. Reworded to `(the list holds 1)` and
  single quotes; the id path's sentences are unchanged.
- 2026-10-10 executor: the key's characters `0`/`O` and `l`/`1` are
  ambiguous in the dialog's font on a screenshot. `uiautomator dump`
  gives the dialog's text exactly, so the row says so.
- 2026-10-10 executor: every run enrols before the lookup, so a run
  that stops at the title joins a device too (six "Unnamed device"
  rows after six runs). The row says so.

## Review round 1

- 2026-10-10 reviewer: exit accept. Read at b6d3af49 against its base
  17dc452d. Every criterion is shown; the findings below are nits.
- Gates, run by the reviewer: `cargo fmt --check` clean;
  `cargo clippy --all-targets -- -D warnings` clean;
  `cargo test --no-fail-fast` 1793 passed, 0 failed, 60 ignored;
  `cairn arch check` "no findings"; `fvm flutter test tool/measure`
  with the release library against the reviewer's own stack
  (`keepclone-d016r`, `:8117`): `+5: All tests passed!` and
  `device B typed and pushed: Record { outcome: Completed }`.
- Row walk, on emulator-5554, from the app's screens only. The app was
  signed out through Account > Sign out (the harness refused
  `pm clear`), joined at `http://10.0.2.2:8117` with "Create a new
  account instead". Note "Tomatoes", body `red`; the Sync screen read
  "Everything is synced"; the key dialog's three lines read with
  `uiautomator dump`; the note left open; the program run with
  `KEEPCLONE_NOTE_TITLE='Tomatoes' KEEPCLONE_TEXT=hello` and a literal
  database path. It printed the row's line, and the open editor showed
  `hellored`. Every step held as written.
- Stops, each sentence seen: `no note in the Notes list is titled
  'Potatoes' (the list holds 1); …`; `2 notes in the Notes list are
  titled 'Tomatoes'; …`; `KEEPCLONE_NOTE_ID and KEEPCLONE_NOTE_TITLE
  are both set; set one of them`.
- Own probe: with the second "Tomatoes" archived and synced, a title
  run typed into the live one (the list then read `Xhellored`).
  Archived and trashed notes are left out in code, not only in prose:
  `ViewFilter::Notes` admits `live && !standing.archived`, where `live`
  is "not trashed" (`application/views.rs` `admits`).
- The id path sends the same commands in the same order (Enrol, Open,
  OpenNote, Edit, SyncPass); only their command ids moved (7, 8, 9 for
  the last three), which nothing reads. The measurement passes.
- Nit 1: `doc/toolbox.md:955` is 99 characters, an unwrapped line.
- Nit 2: the row's `KEEPCLONE_TEXT=hello` lands glued to the body
  (`hellored`); the result's `hello milk` came from `'hello '`, not
  the row as written. Step 7 stays true.
- Nit 3: "Every run joins one more device" holds for every run that
  reaches the server. A run stopped because both or neither variable
  is set enrols nothing: five runs here left four "Unnamed device"
  rows.
- Nit 4: `$(mktemp -u)` in step 6 cannot be run by an agent under the
  harness guard; a literal path to a file that does not exist works.
- Nit 5: T097's context still names `second_device.rs:1-73` and
  `enrol_and_type` as one block of steps; that shape moved here.
- Reviewer's emulator state: the same release APK of b6d3af49's tree,
  signed in to an account on `keepclone-d016r`, now taken down with
  `down -v`. Notes: "Tomatoes" (`Xhellored`) and an archived
  "Tomatoes". Wi-Fi on, `adb reverse tcp:8080 tcp:8080` in place.
- 2026-10-10 lead: review round 1 at b6d3af49, exit accept, 5 nits (an unwrapped line at toolbox.md:955; KEEPCLONE_TEXT=hello lands stuck to the body; "every run joins one more device" too broad; $(mktemp -u) cannot be run under the agents' guard, a person can; T097's context names the old shape). The reviewer followed the row from the app's screens on its own stack, saw the three stops and ran the gates in slot agent3. The first three nits and the fifth go to one executor round before the accept; main moved to a97739c6, so the branch rebases.
- 2026-10-10 executor, answering review round 1:
  - Nit 1: line 955 wrapped. It was a line my Edit joined.
  - Nit 2: step 6 now sets `KEEPCLONE_TEXT='hello '`, and step 7 says
    the body `milk` reads `hello milk` and that without the quoted
    space it reads `hellomilk`.
  - Nit 3: the row now says that a run with both or neither of the
    note variables set stops before it reaches the server, and that
    every other run joins a device, one stopped at the title too.
  - Nit 4 (`$(mktemp -u)`): left as it is, on the lead's word. It is
    the agents' guard, not the row.
  - Nit 5: T097's `10-description.md` Context and Evidence now cite
    the tip, 675bb40e: `second_device.rs` 1-29, 50-74
    (`enrol_and_type`), 122-204 (the title lookup), 77-98
    (`type_into`), 210-229 (`synced`); `doc/toolbox.md` 857-978. Its
    "test_over_the_steps" shape names `titled` and `type_into`. The
    lead commits it.
  - Folded into the one commit and rebased onto a97739c6 with no
    conflict. No device run: the row's words changed, not its steps.
- 2026-10-10 reviewer, review round 2: exit accept, at 675bb40e.
  `git diff b6d3af49 675bb40e` on the row, the slice page and the
  program shows nits 1 to 3 closed: line 955 wrapped, no prose line in
  the row over 80; step 6 passes `'hello '` and step 7 says
  `hello milk`; the row says a run with both or neither variable stops
  before the server, which holds since `which_note` runs before Enrol.
  The program and the slice page did not change. Nit 5: T097 cites
  `second_device.rs` at 675bb40e. `cargo fmt --check` clean. Nit 4
  stays, as the lead decided.
- 2026-10-10 lead: review round 2 at 675bb40e, exit accept, 0 findings. No RFC. Main moved to 4e846639 (B052, shell only): rebase onto that hash and the suites again, no new review.
- 2026-10-10 executor: rebased onto 4e846639 with no conflict; tip
  25aa3341. `cargo fmt --check` clean, `cargo clippy --all-targets --
  -D warnings` clean, `cargo test --no-fail-fast` 1816 passed, 0
  failed, 60 ignored (101 suites), `cairn arch check` no findings. The
  line numbers T097 cites are unchanged, since 4e846639 touched no file
  of this commit.
- 2026-10-10 lead: rebased onto 4e846639, no conflict, suites run again at 25aa3341; accepted. The emulator holds the release build of b6d3af49's tree, signed in to an account on a stack that is gone (keepclone-d016r), notes "Tomatoes" twice (one archived), Wi-Fi on, adb reverse in place.
