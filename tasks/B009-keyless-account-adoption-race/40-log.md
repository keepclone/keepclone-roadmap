# Log

## The plan held; three things it did not name

**`login_screen_test.dart`'s fake server had to learn the two verbs.** The
plan's boundary keeps `login_screen.dart` itself untouched, and it is; but the
widget test builds its own `MockClient` that answered `PUT` for the upload and
`GET` for everything else, so every enrolment through the screen failed once
the client started sending `POST`. The fake now refuses a second adoption the
way the server does.

**The worktree's generated code was stale**, from before the multi-select
commit on `main`: `fvm flutter analyze` opened with 54 errors about `colour`
and `titleFolded` that had nothing to do with this task. `fvm dart run
build_runner build --delete-conflicting-outputs` cleared all of them.

**The live-backend tests ran against somebody else's server.** `fvm flutter
test` failed 11 times in `test/integration/live_backend_sync_test.dart` with
`401` on `POST /account/key-material`: a stack from the `main` checkout has
been up on `:8080` for hours, and it does not map that verb. Rather than
rebuild a container this task does not own, the gate ran against a parallel
stack — `BACKEND_PORT=8081 docker compose -p keepclone-b009 up --build -d`,
its own volume, the maintainer's `:8080` untouched — and both the smoke test
(`--base-url`) and the suite (`--dart-define=KEEPCLONE_SERVER_URL`) were
pointed at it. All 11 pass there. The stack was torn down afterwards.

## What was decided while writing it

**A wrong typed secret on the race path keeps the vault's own message** ("that
passphrase or recovery code does not open this account") rather than the race
message. The plan's pseudocode says so, and it is the honest answer: the code
the user typed does not open this account's material, whoever wrote it. Only
the *no secret* case names the race, because there the user needs to be told
that a secret is required and whose.

**No edge was added to ADR-0029.** The revision on ADR-0020 says in prose that
this departs from §1 and why, which is what `00-RULES.md` requires of a
relationship; a `depends_on` would claim reasoning neither record argues.
