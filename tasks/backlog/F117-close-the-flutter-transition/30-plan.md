# F117 plan: close the transition

Prepared 2026-09-26 at `d172a3a`. Every `depends_on` (F111, F112, F114,
F115, F116, F118-F121, B041, B070) is done, and so are the other units
F100's map names (F113, F122, B065, F125, F127). The two forks below
are the lead's defaults (2026-09-26), open to the maintainer's veto.

**Order: this task executes only after `F150` and `F151` land** (the
maintainer's order), and the branch starts from, or rebases onto, the
`main` that carries them. Both park a pass at the network, which is
ADR-0038's r8/r9 ground; step 4's `built_note` is written against what
they built, and any record, toolbox row or `check.mjs` line they touched
is taken as they left it before this task's edit is applied.

## Analysis

What still reads `frontend/` as live, and what this task does with it.
Line numbers are at `d172a3a`.

| File | What | F117 |
|---|---|---|
| `docker-compose.yml:63-80` | `web` service, `context: frontend`, `:9090` | service goes; header comment says one image until F099; backend's `KEEPCLONE_WEB_URL` default stays |
| `.env.example:32-49` | `WEB_PORT`, `KEEPCLONE_BACKEND_URL` (read by the web image) | `KEEPCLONE_BACKEND_URL` and its comment go; `WEB_PORT` stays, since the CORS default derives from it |
| `backend/tool/smoke_test.py:1095, 1100-1189` | section 12 checks the Flutter web image | `check_web_client` and its call go; the docstring's `--web-url` says "the origin the API must allow"; section 13 stays |
| `core/bindings/wasm/check/check.mjs:2-5, 28, 59-68, 188` | parses `add_header` from `frontend/nginx.conf` | two constants (COOP, COEP), comment names `deployment.md`; `Cache-Control` is the web image's, not the worker check's |
| `.cairn/cairn.yml:21-27` | `toolchain.pins: [frontend, mobile]` | `[mobile]`; the comment's "first is where a refusal sends" still reads true |
| `.vscode/settings.json`, `launch.json`, `keepclone.code-workspace` | SDK path and six launch configs at `frontend/`; "Flutter 3.32.0" | SDK path `mobile/.fvm/flutter_sdk`; launch configs `cwd: mobile`, Android and pick-device only (no Linux, Chrome runner) |
| `doc/architecture/slices/schema.yml:4, 47-57` | `frontend:` registry block; prose naming `frontend/test` | block goes; prose names `mobile/` |
| `doc/architecture/slices/README.md:3-7, 36-46` | four registries, "frontend is a container with eight" | three registries; the C4 paragraph uses `mobile` |
| `doc/architecture/traps/schema.yml:48, 108` | example binds `frontend/lib/core/theme/**`; root `frontend/doc/` | example uses a `mobile/` path; root **stays** (see Implementation Strategy) |
| `doc/architecture/{account-records,deletion,wire-contract}.md` trap blocks | six trap binds on `frontend/lib/...` | each moves to the `core/` or `mobile/` path the trap is now about, or the bind goes if the trap is Dart-only |
| `doc/architecture/deployment.md` | two images, nginx in `frontend/`, trap on `frontend/nginx.conf`, `ApiClient` | rewritten: one image and `db` until F099; the isolation pair and why (the core's OPFS, ADR-0038 r5); the trap binds `SecurityConfig.kt` and `check.mjs`; the proxy section speaks of the core's `Http`, if the base-path claim holds there |
| `doc/architecture.md:55`, `records.md:24`, `scope-and-limits.md:29`, `sync-loop.md:10, 244`, `wire-contract.md:226-268` | the Dart client as today's client; links to `frontend/doc/` | say what the shell does; links re-point to `mobile/doc/` or `core/doc/`; `sync-loop.md:244`'s forgotten-position rejoin, "specified by the Dart client" alone, is checked against the board and filed if no task holds it |
| `doc/toolbox.md` rows at 55, 68, 85, 96, 117, 344, 1054, 1070, 1107; intro 47; 410, 542; stack rows 872-927, 929 | frontend rows, web image, "`frontend/` and `mobile/`" | rows go; golden-path row is `cd mobile && python3 tool/golden_path_check.py`; compose rows say two services and no `:9090`; smoke row loses "drives both images" |
| `CLAUDE.md:11, 24, 57, 78-81, 103, 132` | tree, commands, hand checks, registries | tree line for `frontend/` is the frozen wording; its commands and registry go; golden path at `mobile/tool/` |
| `README.md:10-13, 43-44, 108-110` | layout without `mobile/`; frontend as the client; guard "outside `frontend/`" | layout lists `mobile/` as the client and `frontend/` frozen; guard says `mobile/` |
| `mobile/CLAUDE.md:21-23`, `mobile/doc/architecture.md:31-32` | "read-only reference", "until it goes" | "frozen reference: not built, not tested"; no "until it goes" |
| `frontend/CLAUDE.md` head | none | one freeze paragraph, nothing else in the tree |
| `core/CLAUDE.md:10-13`, `core/doc/architecture/crypto.md:58-62` | Dart client as crypto reference, vectors regenerated from Dart | the committed vectors are the reference; provenance may be named in words, no link |
| `core/doc/architecture/{attachments,document,bindings,storage}.md`, `core/doc/slices/bindings-wasm/bindings-wasm.md` | links to `frontend/doc/`; "parsed from `frontend/nginx.conf`" | re-point to the successor page, or name the subject in words; `bindings-wasm.md` says the constants |
| `doc/differences-from-keep.md:109` | link to `frontend/doc/.../editor-screen.md` | re-point to `mobile/doc/architecture/editor.md` |
| `doc/prototype.md:76, 87-91, 110-111` | "Android + Linux desktop verified"; web under ADR-0037; `SyncTransport` in Dart | Android, from `mobile/`; web is F099 under ADR-0038; the backend paragraph names the core's engine |
| `doc/areas.yml:79-86` | `client` = "the Flutter client" | "a shell": what is local to a client shell and never observable from the server |
| `backend/README.md:122-125`, `backend/doc/architecture/conventions.md:9`, `backend/settings.gradle.kts:4` | web image rebuilt; "fvm in `frontend/`" | web image sentence goes; `golden_path_check.py` path; "fvm in `mobile/`" |
| 34 records in `doc/adr/` and `P001` | 111 binds and 13 detail entries on `frontend/` | Phase 2 |
| `.githooks/pre-commit`, `.claude/settings.json` | nothing names `frontend/` | unchanged; the hook's `arch check` stops covering `frontend/` because the registry block goes |

Not touched and allowed by the criteria: `mobile/lib` and `mobile/test`
comments naming what `frontend/` shipped, core source comments naming
where a port came from, the design notes, the commit scope `frontend` in
the root `CLAUDE.md` (the eventual removal commit's scope).

**The golden path has no `mobile/` equivalent.** `mobile/tool/` holds
only `measure/`. The Dart check (1359 lines) builds a debug APK itself
(`run-as` needs a debuggable package, which is also why a physical phone
cannot be read with a release build), enrols, then walks create, edit,
format (Heading 1), label, back, restart, sync, delete, trash, and reads
`files/keepclone.sqlite` twice. `mobile/` keeps the application id
`dev.keepclone.keepclone` and the file name `keepclone.sqlite` under the
support directory (`mobile/lib/main.dart:32, 49-54`), so the device side
carries over. What does not: the Dart check read drift's plain columns
(`content_json`, `note_labels`, `trashed_at`); the core keeps a record as
one CRDT `BLOB` in `sync_records.document`, beside `sync_outbox`,
`sync_cursor`, `blobs` and the rest
(`core/crates/keepclone-storage/src/migrations.rs`). The APK needs the
core library packed first (the toolbox's `cargo ndk` row).

**`F100`'s criteria, as they stand at `d172a3a`:** `mobile/pubspec.yaml`
names none of the four packages; `flutter_rust_bridge` is `=2.13.0` in
`core/bindings/flutter/Cargo.toml`, `2.13.0` in the package's
`pubspec.yaml` and `--version 2.13.0` in the codegen row; one file,
`mobile/lib/core/core_bindings.dart`, imports the generated package. The
rest is run in Phase 5.

## Two forks, taken as defaults (open to veto)

### Fork 1: how deep the golden path's database half reads — A

```text
SD  one golden-path step, and the two readings of it

 script            device (debug APK)                    host
   | tap, type ---->| screen                              |
   |<- uiautomator -| what the screen publishes  (half 1) |
   | adb run-as cat keepclone.sqlite ------------------->  |
   |                                     sqlite3 on host   |
   |   A: sync_records rows by type, sync_outbox empty,    |
   |      delivered_version = exported_version, cursor > 0 |
   |   B: A, plus  cargo run --example dump_record <file>  |
   |      -> the note's document as JSON (heading, label)  |
```

| | A: the tables the core publishes | B: A plus a host-side dump through the core |
|---|---|---|
| sees | a note record exists, is delivered, the outbox drains, a labels record exists, the trash is a state the screen shows | everything the Dart check saw: the heading node, the label on the note, the trash stamp |
| costs | nothing outside `mobile/tool/` | a core example, its toolbox row, and a Rust build on every run; core work in a closing unit |
| misses | the document's content, which the screen half shows and `live_convergence` and the document's own tests pin | — |

**Default: A** (the lead, 2026-09-26). The database half checks record
rows by type, the outbox empty, delivered equal to exported, and the
cursor advanced; the content is checked on screen and by the core's
tests. "Checked twice over" keeps a second witness that is not the
screen, and what the file says in SQL — written, delivered, drained — is
what a screen cannot. Alternative: B, which becomes its own core task
only if the maintainer asks, and is never built in this task.

### Fork 2: whether this task absorbs `D013`'s binds half — A

```text
OD  ADR-0039's binds, today and after each option

 today:   core/crates/keepclone-document/**  core/doc/.../document.md
          frontend/lib/notes/domain/**  frontend/.../note_editor/**
          frontend/doc/.../editor.md  editor-screen.md  doc/.../records.md
 A (this task absorbs): the frontend/ entries become
          mobile/lib/notes/editor/**  mobile/doc/architecture/editor.md
 B (this task only drops): the frontend/ entries go; D013 adds the
          mobile/ ones after, in v2.1
```

| | A: move each bind to its successor, `ADR-0032` and `ADR-0039` included | B: drop `frontend/` binds only; `D013` adds `mobile/` ones later |
|---|---|---|
| for | the same line is edited once; `cairn context` from `mobile/` gets the records the day `frontend/` leaves them; it is what "each bind moves to `mobile/` or goes" already says for the other 32 | `D013` stays as written |
| against | `D013` shrinks to `ADR-0032`'s prose (the Sync tile) and needs the lead's `task-update` | two edits of the same binds lists; a v2.1 window in which `cairn context mobile/lib/notes/editor/...` does not name `ADR-0039` |

**Default: A** (the lead, 2026-09-26). Every `frontend/` bind moves to
its `mobile/` or `core/` successor in the same edit, `ADR-0039`'s to
`mobile/lib/notes/editor/**` and `mobile/doc/architecture/editor.md`,
`ADR-0032`'s to the shell's sync surface. `ADR-0032`'s prose — reasoning
about a Sync tile this shell does not have — stays `D013`'s, because it
changes what the record argues and may take a Revisions line; a bind
moving does not. Alternative: B, dropping the `frontend/` binds only and
leaving the `mobile/` ones to `D013` in v2.1.

## Implementation Strategy

Five phases, one branch, reviewed together. Phases 1-3 are text and
config and need no device; Phase 4 needs the stack and a device; Phase 5
is the result.

```text
SC  the order
 1 records and registry ──┐
 2 the runtime surface ───┼─▶ 3 the removal simulation ─▶ 4 golden path
   (compose, smoke,       │      (gate for 1 and 2)          and phone
    toolbox, guard,       │                                    │
    vscode, check.mjs)    │                                    ▼
                          └──────────────────────────▶ 5 F100's criteria,
                                                         result, F100 closure
```

- **Records move by bind, not by reasoning.** For each of the 35
  records, `cairn adr for <frontend path>` names what it governed; the
  executor finds the `mobile/` or `core/` path doing that job now
  (`cairn context` on the candidate helps) and writes it. A record whose
  only binds were `frontend/` takes its successor's path, superseded
  ones included (min_items is 1, and `cairn context` already shows
  superseded records, as `docker-compose.yml` does ADR-0037). `detail:`
  entries re-point to the successor page or go. Accepted records'
  `evidence:` and prose links re-point to the page carrying the same fact
  now; superseded records' prose and evidence stay.
- **The registry leaves the check; the trap roots do not.** Measured on
  a copy: with the `frontend:` block gone and `frontend/doc/` still a
  root, `arch check` is at its baseline; with the root gone too, every
  frozen trap is reported as misplaced; after a `git rm` a missing root is
  silent. So the root stays.
- **The simulation is the gate for Phases 1-2.** `git archive HEAD`
  into a scratch directory, `git init`, `git add -A`, remove
  `frontend/`, run `cairn adr check` and `cairn arch check` there. It is
  the only check that can say the removal is one `git rm`.
- **The golden path is a port, not a rewrite.** Keep the Dart check's
  shape (two halves, controls by published name, one list of names, the
  build step, `--device`, `--server-url`, `--skip-build`); change the
  names to `mobile/`'s, the steps to `mobile/`'s screens, and the
  database half to Fork 1's answer.
- **Rejected:** keeping the `web` service building the frozen tree (it
  rebuilds Flutter web on every shared `up`); a placeholder page on
  `:9090` (an image for nothing); parsing the headers out of
  `deployment.md` (clever); dropping `frontend/doc/` from the trap roots
  (a hundred findings); an "outdated in part" mark on the design notes
  (dated thinking is not edited, and the maintainer wants no history
  narration).

## Files to Modify

```yaml
runtime:
  docker-compose.yml:                   drop `web`; the header comment
  .env.example:                         drop KEEPCLONE_BACKEND_URL
  backend/tool/smoke_test.py:           drop section 12; docstring
  core/bindings/wasm/check/check.mjs:   headers as constants
  .cairn/cairn.yml:                     pins: [mobile]
  .vscode/settings.json, launch.json, keepclone.code-workspace
registry and traps:
  doc/architecture/slices/schema.yml, slices/README.md
  doc/architecture/traps/schema.yml:    the example only
  doc/architecture/account-records.md, deletion.md, wire-contract.md:
                                        trap binds
records:
  doc/adr/0038-*.md:                    the ruling's edit, binds, built_note
  doc/adr/0002, 0003, 0005-0011, 0013-0024, 0026-0030, 0032-0034,
    0036, 0037, 0039, 0040:             binds, detail, accepted links
  doc/principles/P001-*.md:             binds
  doc/areas.yml:                        `client`
docs:
  CLAUDE.md, README.md, doc/toolbox.md, doc/prototype.md,
  doc/architecture.md, doc/architecture/{deployment,records,
    scope-and-limits,sync-loop,wire-contract}.md,
  doc/differences-from-keep.md,
  core/CLAUDE.md, core/doc/architecture/{crypto,attachments,document,
    bindings,storage}.md, core/doc/slices/bindings-wasm/bindings-wasm.md,
  mobile/CLAUDE.md, mobile/doc/architecture.md,
  backend/README.md, backend/doc/architecture/conventions.md,
  backend/settings.gradle.kts (a comment),
  frontend/CLAUDE.md (the freeze paragraph, nothing else)
new:
  mobile/tool/golden_path_check.py
the store (not the repository):
  this task's 40-log.md and 50-result.md
```

## Task Checklist

Phase 0 — baseline
1. Record the baseline: `cairn adr check`, `cairn arch check` (10
   `unused` notices at `d172a3a`), `git grep -n "frontend" --
   ':!frontend' | wc -l`, and the simulation's output before any edit.

Phase 1 — records and registry
2. Registry: drop the `frontend:` block; the schema's and README's prose
   name three registries.
3. Trap binds in `account-records.md`, `deletion.md`, `wire-contract.md`,
   `deployment.md`: each names the path the trap is about now.
4. `ADR-0038` per the ruling: the three sentences, the three binds, the
   `built_note` (the Flutter shell on Android built; remaining: search,
   whatever of r8/r9 F150 and F151 left unbuilt, the DOM shell F099,
   iOS F037), r5's and *The browser*'s "already" clause. No Revisions
   line, no `revised` date.
5. Every other record and `P001`: binds, detail, accepted records'
   evidence and links, per Fork 2's default — `ADR-0032` and `ADR-0039`
   included, `ADR-0032`'s prose left to `D013`. `cairn adr check` clean.
6. `doc/areas.yml`'s `client`.

Phase 2 — the runtime surface
7. Compose, `.env.example`, `smoke_test.py`, `check.mjs`, `.cairn/cairn.yml`,
   `.vscode/`.
8. `doc/toolbox.md`: the rows go or change as the Analysis table says; a
   golden-path row for `mobile/` (who, what it needs: the packed core
   library, a debug build for `run-as`, a stack and a device).
9. `deployment.md` rewritten around one image until F099, the isolation
   pair and why, what `:9090` is; check the proxy section's base-path
   claim against the core's `Http` before carrying it over, and file it if
   it does not hold.
10. The root and component pages in *Files to Modify*: `README.md`, root
    and component `CLAUDE.md`s, `prototype.md`, the architecture pages,
    the backend's three mentions.
11. `frontend/doc/architecture/`'s 23 pages: name each page's successor
    in the log; a browser-only subject (typography, the web half of
    persistence) is named for F099; a gap is filed as a v2 task
    (`sync-loop.md:244`'s forgotten-position rejoin is the first to check).

Phase 3 — the removal simulation
12. Run the simulation: nothing from `adr check`, baseline from `arch
    check`. Run the grep criteria below and account for every hit.

Phase 4 — the golden path and the phone
13. Port `frontend/tool/golden_path_check.py` to
    `mobile/tool/golden_path_check.py` per Fork 1.
14. On the emulator against a stack of the branch: the check passes.
15. With the maintainer's phone: the phone steps below.

Phase 5 — F100's criteria and the result
16. Each `F100` criterion with what was run (Acceptance Criteria list).
17. `50-result.md`: the grep hits with reasons, the `frontend/doc/`
    successor map, the findings filed, the commit message.
18. Hand the lead the F100 closure (defaults table): the lead moves
    `F100` with a result pointing here.

## Boundaries

- **`frontend/` is untouched** except one paragraph at the head of
  `frontend/CLAUDE.md`. Not its `nginx.conf`, not its `tool/`, not its
  `doc/slices/`, not its `.fvmrc`.
- **No feature work and no behaviour change in `mobile/lib`, `core/` or
  `backend/src`.** The only code edits are `check.mjs`'s header source,
  `smoke_test.py`'s section 12, and the new `mobile/tool/
  golden_path_check.py`. A missing behaviour the golden path finds is a
  finding filed, not a fix.
- **No new core example or API** for the golden path unless the
  maintainer picks Fork 1's B, and then as its own task.
- **Records:** no Revisions line and no `revised` date for a bind
  moving or a status sentence removed; no record says `frontend/` is
  frozen; `ADR-0032`'s prose is `D013`'s; the design notes are not
  edited.
- **`check.mjs`'s `SCHEMA_VERSION` is `T091`'s**, not this task's:
  a `migratedToLatest: false` from it is recorded, not fixed. `T027`
  (review) may touch the same file; rebase on it rather than merging
  around it.
- **`D012` and `D021` are not absorbed.** `D012`'s argument lives in
  `frontend/android/app/build.gradle`, which the freeze keeps; the
  golden-path script builds its own debug APK, so `D021`'s row is not
  needed here.
- **The compose stack is machine-wide:** every run here uses
  `-p keepclone-f117` with moved ports and is taken down with `-v`.
- **Tasks are text:** other tasks' descriptions naming `frontend/` paths
  are not edited here; the ones that should be (F099's golden-path line)
  are reported to the lead.

## Definition of done

Run from the repository root unless a line says otherwise.

```sh
# the removal is one git rm (Phase 3); paths absolute in practice
git archive --format=tar -o <scratch>/F117.tar HEAD   # then: tar -x,
#   git init, git add -A, git rm -r -q --cached frontend, rm -r frontend
cairn adr check      # in the copy: no findings
cairn arch check     # in the copy: only the baseline's `unused` notices

# the checks, here
cairn adr check                                  # no findings
cairn arch check                                 # baseline notices only
cairn context mobile/lib/main.dart               # read next: mobile/ and core/ pages

# nothing live names the frozen tree
git grep -n -E "^\s+- (\.\./)*frontend/" -- doc/adr doc/principles doc/architecture   # nothing
git grep -n -E "evidence: (\.\./)*frontend/" -- doc/adr doc/principles   # superseded records only
git grep -n -E "\]\((\.\./)*frontend/" -- ':!frontend' ':!doc/design-notes'   # superseded records only
git grep -n "frontend" -- docker-compose.yml .cairn .vscode core/bindings/wasm/check doc/architecture/slices/schema.yml   # nothing
git grep -n "cd frontend" -- doc/toolbox.md CLAUDE.md README.md   # nothing
git grep -n "frontend" -- ':!frontend'           # every hit in the result, with its reason

# the shell
cd mobile && fvm dart format .                  # "0 changed"
cd mobile && fvm flutter analyze                 # no issues
cd mobile && fvm flutter test                    # all green, no core library
grep -n -E "^\s+(drift|http|cryptography|appflowy_editor):" mobile/pubspec.yaml   # nothing

# the stack, and what reads it
WEB_PORT=9191 BACKEND_PORT=8191 docker compose -p keepclone-f117 up --build -d
docker compose -p keepclone-f117 ps --services   # db, backend
curl -sI http://localhost:9191/                  # connection refused
cd backend && python3 tool/smoke_test.py --base-url http://localhost:8191 --web-url http://localhost:9191   # all pass
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser firefox   # crossOriginIsolated true; headersSent COOP+COEP
cd mobile && python3 tool/golden_path_check.py --server-url http://10.0.2.2:8191   # emulator: passes
docker compose -p keepclone-f117 down -v

# the other components, unchanged in behaviour
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd backend && ./gradlew test
```

`check.mjs` exits 1 while `T091` is open if `migratedToLatest` is false;
that field is recorded, the header fields are what this task proves.

### The phone steps (the maintainer's device)

1. A stack of the branch on a port the phone reaches over the LAN:
   `WEB_PORT=9191 BACKEND_PORT=8191 docker compose -p keepclone-f117 up
   --build -d`; the phone's server address is `http://<host LAN IP>:8191`.
2. The core library packed (`cargo ndk` row), then
   `cd mobile && python3 tool/golden_path_check.py --device <serial>
   --server-url http://<host LAN IP>:8191` — both halves pass on the
   phone.
3. A second device on the same account: the emulator, enrolled with the
   recovery code from step 2's account.
4. On the phone, open the golden-path note and leave the editor open.
   On the emulator, edit that note's body. Within one sync interval the
   phone's open editor shows the edit without being closed — once with
   the phone's keyboard idle, once while it is composing a word (B070).
5. Type on the phone in the open note; the emulator shows it.
6. Screenshots of 4 and 5 go in the result; the stack is taken down with
   `-v`.

## Risks

- **A record's successor is not obvious** (ADR-0009's router, ADR-0010's
  pins, ADR-0036's hosted plan). What would show it: a bind the executor
  cannot justify from the record's own text. Such a record is listed in
  the result with the bind chosen and why.
- **A `frontend/doc/` page holds knowledge nothing else has.** What
  would show it: a subject the successor search cannot place. Filed as a
  v2 task; the freeze is safe as long as the tree exists, so it does not
  block this task.
- **The golden path finds a real defect in `mobile/`.** What would show
  it: a step that fails on screen or in the file. Filed with the
  screenshot; this task's criterion is not met until it passes, so the
  lead decides whether the fix goes first.
- **The proxy claim does not hold for the core's `Http`** (a base path
  dropped). What would show it: the core joining with `Url::join`. Filed,
  and `deployment.md` says what holds.
- **`T027` or another branch edits `check.mjs` or a record's binds in the
  same window.** What would show it: a merge conflict at rebase; take
  theirs and redo the frontend-only lines.
