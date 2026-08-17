# Execution Log

## 2026-08-02 — agent — moved ready → in-progress

Read the task files, `roadmap/schema.yml`, `roadmap/instructions.md`, the
root and component `CLAUDE.md` files, and each site named in the evidence:
`auth_service.dart`, `keyring_store.dart`, `app.dart:71-99`,
`document_repository.dart:6-13`, `app_database.dart:25-27` and
`SyncService.kt:120-190`. Also `doc/encryption.md:218-231`,
`frontend/doc/architecture.md` and ADR-0008/ADR-0020.

`depends_on` is empty, so nothing blocks execution.

Four findings, each verified against the code rather than the row:

1. **`keyring_store.dart:12-14`** — "an app that cannot read its keys can
   still sync — it collects ciphertext it is not yet able to render". False
   today. `app.dart:82-85` routes `keyring == null` to `LoginScreen`, and
   the sync stack is only constructed inside `_SignedInApp`, whose codec
   needs the keyring. `doc/encryption.md:224-231` says the locked-but-syncing
   behaviour is **not built** and names the cursor as the reason.
2. **`auth_service.dart:20`** — "a device that has a token but no keys can
   sync and render nothing". Same claim, same contradiction.
3. **`auth_service.dart:67-68`** — "Null with a live session is a real
   state, not a broken one: the record log still syncs". Not in the
   evidence list, but it is the same false claim on the getter the row does
   name (`auth_service.dart:65-80`), so it is in scope.
4. **`document_repository.dart:6-8` and `app_database.dart:25-26`** — both
   quote `architecture.md`. Both sentences live only in
   `doc/history/architecture-v1.md` (lines 369 and 92), the superseded v1
   brief. The funnel claim has a true home in the current doc
   (`frontend/doc/architecture.md`, "One funnel" under *EditorSession*); the
   database-is-what-the-UI-reads claim has none — greps for "local
   database", "source of truth" and "the UI reads" across `doc/` and
   `frontend/doc/` return nothing.
5. **`SyncService.kt:145-151`** — the KDoc for `purgeSnapshots` sits above
   `fetchRecords`, which has its own KDoc directly beneath it. Its claim
   ("never a record's newest one") is enforced by
   `ChangeLogStore.purgeSnapshots:238-240`, so the block is accurate — only
   its position is wrong.

Next: rewrite 1-3, re-anchor 4, move 5.

## 2026-08-02 — agent — one more site, found by grep

`grep -rn 'architecture.md: "'` over `frontend/lib` and
`backend/src/main` turns up a third quotation the row does not name:
`mock_sync_transport.dart:6-8` quotes "the mock transport should receive
outgoing changes, log what would be sent to the server, simulate server
communication boundaries", which is `doc/history/architecture-v1.md:291`
again. Acceptance criterion 2 is written about quoted `architecture.md`
sentences generally, not about two files, so it is in scope and is fixed the
same way.

## 2026-08-02 — agent — applied the edits

- `keyring_store.dart` — the separation now says what it buys today (a
  revocation drops the session and keeps the keyring, so unsynced notes stay
  readable, per ADR-0008's 2026-08-02 revision) and points at
  `doc/encryption.md` for why locked-but-syncing is deferred, instead of
  claiming it works.
- `auth_service.dart` — class doc and the `keyring` getter now describe the
  gate that exists: a session without a keyring is sent back to enrolment
  (`app.dart`), and the way back in is the recovery kit. The getter's "real
  state, not a broken one" framing went with it, because the app does treat
  it as not-enrolled.
- `document_repository.dart` — re-anchored to
  `frontend/doc/architecture.md`'s "One funnel", which is where the current
  doc says this.
- `app_database.dart` — quotation marks dropped and the citation removed;
  the sentence stands as the code's own claim, per the prompt's second
  option. There is no sentence in the current docs to point at.
- `mock_sync_transport.dart` — same treatment, for the same reason.
- `SyncService.kt` — the orphaned block moved down onto `purgeSnapshots`.

Also touched `auth_service.restore()`, whose "its absence is not fatal,
which is the whole point of keeping the two apart" reads as license for the
keyring-less session the gate actually refuses. It now says the two are read
separately because they are stored separately, and leaves the decision to
`app.dart`.

Deliberately **not** changed: ADR-0020:133-135 and ADR-0008:19-21 make the
same locked-but-syncing claim in prose ("a locked app still syncs"). They
are ADRs, and `CLAUDE.md` requires talking a change through before editing
one, plus naming every ADR whose reasoning it touches. Recorded as follow-up
in `50-result.md` rather than swept in here.

Next: run the analyzer and both test suites.

## 2026-08-02 — agent — validated

`fvm flutter analyze` — "No issues found!". `fvm flutter test` — 238 passed.
`./gradlew test` — BUILD SUCCESSFUL. `bin/roadmap.py status` lists D006 as
`in-progress` (the tool is read-only and has no `validate` command).

`fvm dart format --set-exit-if-changed lib` wants to reflow four files.
Three (`notes_list_screen.dart`, `record_ids.dart`, `sync_codec.dart`) are
untouched by this task — pre-existing drift against the pinned formatter.
The fourth was `keyring_store.dart`, where the formatter reflowed `write()`,
a body this task has no business changing; that reflow was reverted so the
diff stays comments-only. Worth a separate task rather than a silent
reformat here.

Everything changed is a comment, so the suites are a regression check rather
than evidence of the fix; the fix itself is verified by reading, and the
reasoning is in the entries above.

## 2026-08-03 — user — the ADR follow-up is in scope, as a rewording

The user settled the item this task had deferred: the locked-but-syncing
behaviour *is* intended to ship, so ADR-0020 and ADR-0008 are right about the
design and wrong only in reading as a status report. An ADR decides the
design; what is built is tracked on the roadmap. Revisions may point at
status, briefly, but that is not their job.

Applied:

- **ADR-0020:133-135** — "so a locked app still syncs" → "which is what lets
  a locked app go on syncing", followed by the counterfactual that is the
  actual argument (together, the two entries would make a locked app a
  signed-out one).
- **ADR-0020** gained a `## Revisions` section — it had none — with one entry
  recording the rewording and one pointer to where the client stands.
- **ADR-0008:18-21** — the claim sits inside that ADR's own 2026-08-02
  revision, so it was reworded in place. A second entry, same date, saying
  the first was reworded is noise.
- **`doc/security.md`:164** — not an ADR, but the same sentence, and there it
  read as a defence in place today. Reworded and pointed at
  `doc/encryption.md`.

Checked for other dependants before editing, per `CLAUDE.md`'s ADR rule:
`doc/architecture.md:304-308` already describes the gate correctly,
`doc/encryption.md:224-231` is the document that owns the reason, and
ADR-0005 mentions biometrics only as an example of local privacy. No other
ADR's reasoning rests on the sentence.

`50-result.md` rewritten accordingly: the ADR item moves out of Follow-up
into Documentation, and the `fvm dart format` note is dropped at the user's
request — they are handling the formatter drift themselves.

## 2026-08-03 — agent — pointed F031 at the docs this task reworded

At the user's request, and the one edit here that touches another task's
files. F031 (biometric lock, v4, backlog, `depends_on: [B003, D006]`) is the
task that makes locked-but-syncing real. Its description already required
re-fixing the code comments, but named none of the prose, so
`doc/security.md`'s "the client does not use that yet" would have gone stale
the day it ships.

Added one acceptance criterion naming `doc/security.md`, `doc/encryption.md`
and `doc/architecture.md` plus ADR-0020's revision, and four evidence lines
pointing at the exact paragraphs. Nothing else about F031 changed; it stays
`backlog` in v4.

Dates: this session ran across midnight. The entries above are Aug 2, this
one and ADR-0020's new revision entry are Aug 3, and `00-meta.yml`'s
`updated` was moved to match. ADR-0008's revision keeps its 2026-08-02 date,
which is when that revision was made, not when its wording was fixed.
