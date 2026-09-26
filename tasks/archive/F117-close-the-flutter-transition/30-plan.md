# F117 plan: close the transition

Prepared 2026-09-26 at `d172a3a`; **re-read 2026-09-26 against `main`
at `84607642`** (T045, T027, B142, B155, B158, U018, F150 and T091
landed) **and `F151`'s review tip `2e0e72f8`**. Line numbers below are
at `84607642` unless a line says otherwise; `F151`'s landing shifts
`doc/toolbox.md` (+3 after its line 332, +5 after 703) and
`ADR-0038` (-2 from its `built_note` on). **At execution, check the sha
`F151` landed as against this plan's F151 facts** (the ADR-0038
`built_note`, the toolbox rows, `Schedule.pass_in_flight`, the Sync now
button) before step 4.

Every `depends_on` but `F151` (review) is done — F111, F112, F114,
F115, F116, F118-F121, B041, B070, F150, T091 — and so are the other
units F100's map names (F113, F122, B065, F125, F127). The two forks
below are the lead's defaults (2026-09-26), open to the maintainer's
veto.

**Order: this task executes only after `F151` lands** (the maintainer's
order; `F150` has), and the branch starts from the `main` that carries
it. Both park a pass at the network, which is ADR-0038's r8/r9 ground;
step 4's `built_note` is written against what they built, and any
record, toolbox row or page they touched is taken as they left it
before this task's edit is applied.

**Not a dependency:** `T094` (measure a keystroke and the index's cold
fill on a phone) shares the maintainer's phone session with this task's
phone steps and is folded into that APK batch; it blocks nothing here.
`U016` (ready: docs and a core test) edits `ADR-0013`'s prose, whose
binds this task moves — a rebase at most.

## Analysis

What still reads `frontend/` as live, and what this task does with it.

| File | What | F117 |
|---|---|---|
| `docker-compose.yml:1-5, 63-81` | header "two images"; `web` service, `context: frontend`, `:9090` | service goes; header comment says one image until F099; backend's `KEEPCLONE_WEB_URL` default stays |
| `.env.example:32-49` | `WEB_PORT`, `KEEPCLONE_BACKEND_URL` (read by the web image) | `KEEPCLONE_BACKEND_URL` and its comment go; `WEB_PORT` stays, since the CORS default derives from it |
| `backend/tool/smoke_test.py:39-44, 1095, 1100-1189` | docstring's two images; section 12 checks the Flutter web image | `check_web_client` and its call go; the docstring's `--web-url` says "the origin the API must allow"; section 13 (`check_cross_origin`, 1192) stays |
| `core/bindings/wasm/check/check.mjs:2-5, 28, 57-66, 201` | the header comment "parsed from frontend/nginx.conf"; `NGINX_CONF`; `headersFromNginxConf()`; its call in `main()` | two constants (COOP `same-origin`, COEP `require-corp`) with a comment naming `deployment.md`; the function, the constant path and the `readFileSync` of the conf go; `Cache-Control` is the web image's, not the worker check's, and is not carried |
| `.cairn/cairn.yml:19-27` | `toolchain.pins: [frontend, mobile]` | `[mobile]`; the comment's "first is where a refusal sends" still reads true |
| `.vscode/settings.json:5-6`, `launch.json` (six `cwd: frontend`), `keepclone.code-workspace:32` | SDK path and launch configs at `frontend/`; "Flutter 3.32.0" | SDK path `mobile/.fvm/flutter_sdk`; launch configs `cwd: mobile`, Android and pick-device only (no Linux, Chrome runner) |
| `doc/architecture/slices/schema.yml:4, 49, 54-57, 197` | `frontend:` registry block; prose naming `frontend/test`; an example glob | block goes; prose and example name `mobile/` |
| `doc/architecture/slices/README.md:7, 39, 44` | four registries, "frontend is a container with eight" | three registries; the C4 paragraph uses `mobile` |
| `doc/architecture/traps/schema.yml:48, 108` | example binds `frontend/lib/core/theme/**`; root `frontend/doc/` | example uses a `mobile/` path; root **stays** (see Implementation Strategy) |
| `doc/architecture/account-records.md:123-124`, `deletion.md:72-73`, `wire-contract.md:287` trap blocks | five trap binds on `frontend/lib/...` | each moves to the `core/` or `mobile/` path the trap is now about, or the bind goes if the trap is Dart-only |
| `doc/architecture/deployment.md:17, 52, 59, 83, 140` | two images, nginx in `frontend/`, the sixth trap bind (`frontend/nginx.conf`), `.fvmrc` cache key, `ApiClient` | rewritten: one image and `db` until F099; the isolation pair and why (the core's OPFS, ADR-0038 r5); the trap binds `SecurityConfig.kt` and `check.mjs`; the proxy section speaks of the core's `Http`, if the base-path claim holds there (`D027` names the same claim) |
| `doc/architecture.md:14-21, 55`, `records.md:24-27`, `scope-and-limits.md:28-35`, `sync-loop.md:8-12`, `account-records.md:15`, `wire-contract.md:226, 236, 268` | the Dart client as today's client; the index's *Implementation status* ("No shell syncs through the core yet ... the Flutter app does not sync today"); "the Flutter client does not sync until F100"; "the app does not sync until the Flutter shell is re-plumbed"; "the Dart client's screen compares the two sides"; links to `frontend/doc/` | say what the shell and the core do; the status block says the Android shell syncs through the core and the DOM shell is F099's; the "until F100" sentences go; links re-point to `mobile/doc/` or `core/doc/` |
| `doc/encryption.md:224-226` | "`sync_codec.dart` ... does not sync against this wire until the Flutter shell is put onto the core (F100)" | the sentence goes; the envelope is the core's alone |
| `doc/encryption.md:338-341`, `core/CLAUDE.md:10-13`, `core/doc/architecture/crypto.md:6-8, 58-62, 113-116`, `core/doc/slices/crypto/crypto.md:18, 30-46` | the Dart client as the crypto reference "until the Flutter shell is re-plumbed"; vectors regenerated from Dart; "the Dart client is still a reader of every wrap" | the committed vectors are the reference; provenance may be named in words, no link; the reader argument keeps its reason where it still holds (any client reads every wrap) |
| `doc/toolbox.md` rows at 55, 68, 85, 96, 117, 356, 1073, 1089, 1126 (the browser row); intro 47; 422, 556; 1142, 1174; stack rows 888-944; smoke row 945-968 | frontend rows, web image, "`frontend/` and `mobile/`", "unlike `frontend/lib/_gen/`" | rows go; golden-path row is `cd mobile && python3 tool/golden_path_check.py`; compose rows say two services and no `:9090`; smoke row loses "It drives both images"; the comparisons with `frontend/lib/_gen/` go |
| `CLAUDE.md:11, 24, 57, 78-81, 103, 132` | tree, commands, hand checks, registries | tree line for `frontend/` is the frozen wording; its commands and registry go; golden path at `mobile/tool/`; line 297 (the commit scope) stays |
| `README.md:10-13, 43-44, 108-110` | layout without `mobile/`; frontend as the client; guard "outside `frontend/`" | layout lists `mobile/` as the client and `frontend/` frozen; guard says `mobile/` |
| `mobile/CLAUDE.md:21-23`, `mobile/doc/architecture.md:31-32`, `mobile/doc/architecture/android-build.md:29` | "read-only reference", "until it goes", "the same pin frontend/ carries" | "frozen reference: not built, not tested"; no "until it goes"; the pin line says `mobile/.fvmrc` alone |
| `frontend/CLAUDE.md` head | none | one freeze paragraph, nothing else in the tree |
| `core/doc/architecture/{attachments.md:626-627, document.md:8-9, bindings.md:21, 78, storage.md:342}`, `core/doc/slices/bindings-wasm/bindings-wasm.md:10, 34` | links to `frontend/doc/`; "parsed from `frontend/nginx.conf`"; "unlike `frontend/lib/_gen/`" | re-point to the successor page, or name the subject in words; `bindings-wasm.md` and `bindings.md` say the constants |
| `doc/differences-from-keep.md:109` | link to `frontend/doc/.../editor-screen.md` | re-point to `mobile/doc/architecture/editor.md` |
| `doc/prototype.md:76, 88, 110-112` | "Android + Linux desktop verified"; web under ADR-0037; `SyncTransport` in Dart | Android, from `mobile/`; web is F099 under ADR-0038; the backend paragraph names the core's engine |
| `doc/areas.yml:79-84` | `client` = "the Flutter client" | "a shell": what is local to a client shell and never observable from the server |
| `backend/README.md:122`, `backend/doc/architecture/conventions.md:9`, `backend/settings.gradle.kts:4` | web image rebuilt; "fvm in `frontend/`" | web image sentence goes; "fvm in `mobile/`" |
| 34 records in `doc/adr/` and `P001` | 124 list entries on `frontend/` (111 binds, 13 detail) | Phase 1 |
| `.githooks/pre-commit`, `.claude/settings.json` | nothing names `frontend/` | unchanged; the hook's `arch check` stops covering `frontend/` because the registry block goes |

**Re-read at `84607642`, the removal's numbers stand:** six trap binds
outside `frontend/` (account-records 2, deletion 2, deployment 1,
wire-contract 1); 124 list entries naming `frontend/` across 35 files —
34 records and `P001` (`cairn adr for frontend/lib` names 33 of the
records and `P001`; `ADR-0010` binds only `frontend/` toolchain paths).
The records: 0002, 0003, 0005-0011, 0013-0024, 0026-0030, 0032-0034,
0036-0040. `evidence:` and prose links into `frontend/`: superseded
`ADR-0006` (4) and `ADR-0007` (3); accepted `ADR-0032` (1, r-evidence
`sync_scheduler.dart`), `ADR-0033` (2), `ADR-0034` (1, prose).
`U018`'s `ADR-0032` revision and `B158`'s `ADR-0003` revision moved no
bind. Preparation's "124 findings" was `cairn adr check` at `d172a3a`;
Phase 0 re-runs it.

**What the re-read added to the list**, all status sentences that a
`frontend` grep does not catch: `doc/architecture.md:14-21` (the
index's *Implementation status*: "the Flutter app does not sync
today"), `account-records.md:15` and `sync-loop.md:12` ("the Flutter
client does not sync until F100"), `records.md:25-27`,
`scope-and-limits.md:28-35` (the limit it states is gone: the shell
syncs, and the copy review is `mobile/`'s), `doc/encryption.md:224-226`
(`sync_codec.dart`) and `338-341`, `crypto.md:6-8` and
`core/doc/slices/crypto/crypto.md:33` ("the Dart client stays the
reference until the Flutter shell is re-plumbed"),
`android-build.md:29`. The Definition of done greps for them.

**What the re-read took off it:** `sync-loop.md`'s forgotten-position
rejoin, "specified by the Dart client", is built — `B158` wrote the
section and the core's trap, and `frontend/doc/architecture/
rejoining-an-account.md`'s successor is that section and
`core/doc/architecture/sync.md`'s trap.

Not touched and allowed by the criteria: `mobile/lib` and `mobile/test`
comments naming what `frontend/` shipped, `mobile/doc/architecture/
editor.md:894, 1167` and `pictures.md:195` naming the same, core source
and doc comments naming where a port came from (`status.rs:5`,
`rank.rs:5`, `application-api.md:381`, the document crate's tests), the
design notes, the commit scope `frontend` in the root `CLAUDE.md`.

**The golden path has no `mobile/` equivalent.** `mobile/tool/` holds
only `measure/`. The Dart check (1359 lines) builds a debug APK itself
(`run-as` needs a debuggable package, which is also why a physical phone
cannot be read with a release build), enrols, then walks create, edit,
format (Heading 1), label, back, restart, sync, delete, trash, and reads
`files/keepclone.sqlite` twice, with its `-wal` and `-shm` sidecars —
which the core needs too: it runs the file in WAL at `synchronous =
NORMAL` and checkpoints at each pass (`keepclone-storage/src/lib.rs`).
`mobile/` keeps the application id `dev.keepclone.keepclone` and the
file name `keepclone.sqlite` under the support directory
(`mobile/lib/main.dart:32, 49-54`), so the device side carries over, and
most published names do (`Sync status`, `Test connection`, `New note`,
`Formatting`, `Delete note?`, `I have saved this`, `Not now`,
`Everything is synced`). What does not: the Dart check read drift's
plain columns (`notes.title`, `documents.content_json`, `labels`,
`record_heads.seq`, `record_snapshots`, `quarantined_records`); the
core's schema is at migration 0008 (below). The APK needs the core
library packed first (the toolbox's `cargo ndk` row).

**The core's tables at 0008** (`core/crates/keepclone-storage/src/
migrations.rs`), which the database half reads:

```yaml
sync_records:   record_id, type ('note' | 'labels' | 'settings' |
                'devices'), document (the CRDT BLOB), exported_version,
                delivered_version, due_at (set while an edit is owed and
                not sealed), tombstoned, awaiting_reread (0008, B158),
                checkpoint_bytes, deltas_bytes, created_here,
                compact_due, refetch_due, cut_due, has_checkpoint,
                newest_min_write
sync_outbox:    sealed rows not yet acked: status 'queued' | 'held'
sync_quarantine, sync_waiting (0006, B143):  pulled rows set aside
sync_cursor:    the one row: cursor, account_state ('ok' | ...),
                last_pull_at
note_index:     (0007, T027) record_id, updated_at, note — the whole
                Note as serde JSON: title, meta (Pinned, TrashedAt,
                Rank, ...), labels (label ids), lines (each with its
                heading), attachments; filled by a reader walking a
                closed note, emptied by triggers whenever the row's
                document is rewritten
blobs:          pictures; none in this path
```

**"Delivered", after F150/F151.** An edit is owed with no outbox row
until a pass seals it (`due_at` set, `Engine::owes_edits`); the seal
writes a `sync_outbox` row and the record's `exported_version`; the ack
deletes the row and sets `delivered_version` to it. So "it synced" in
SQL is: no `sync_outbox` row, no record with `due_at` set, the note's
`delivered_version` equal to its `exported_version`, nothing in
`sync_quarantine` or `sync_waiting`, `awaiting_reread` 0, and the cursor
row `ok` with `cursor > 0`. A record pass is now parked at the network
(`F151`): it answers `Accepted` and runs in steps, so a pass can be in
flight while the screen is idle. **The script cannot read
`Schedule.pass_in_flight`** — it is in the process — so it waits on
what the screen publishes for it: on the sync screen, *Sync now* is
replaced by a progress indicator from the press until `passNow`
resolves, and `passNow` resolves on the first schedule read that says
`pass_in_flight` is false (`mobile/doc/architecture/sync.md`, "Sync now
resolves on the schedule"). The settle predicate is the Dart check's,
unchanged in shape: *Sync now* present again **and** "Everything is
synced" — which since `U018` also needs no unsealed edit and no picture
owed (`has_undelivered_work` false). A press may honestly move nothing
yet (an edit sealed by the pass the press joined), so the script presses
again, as the Dart one does. The file is read right after the settle;
the next timed pass is due five seconds after the last one started,
and with no second device it has nothing to move.

**`F100`'s criteria, as they stand at `84607642`:** `mobile/pubspec.yaml`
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
   | adb run-as cat keepclone.sqlite{,-wal,-shm} ------->  |
   |                                     sqlite3 on host   |
   |   A: sync_records by type, sync_outbox empty, due_at  |
   |      none, delivered = exported, cursor ok and > 0;   |
   |      note_index's JSON for the note (T027)            |
   |   B: A, plus  cargo run --example dump_record <file>  |
   |      -> the note's document as JSON (heading, label)  |
```

| | A: the tables the core publishes | B: A plus a host-side dump through the core |
|---|---|---|
| sees | a note record exists, is sealed and delivered, the outbox drains, a labels record exists; and, from `note_index`, the title, the heading line, the label id on the note and `TrashedAt` — what the Dart check saw | the same, read from the document itself rather than from its derived entry |
| costs | nothing outside `mobile/tool/` | a core example, its toolbox row, and a Rust build on every run; core work in a closing unit |
| misses | an entry is derived: present only once a reader walked the note closed, and gone when its row is rewritten until the next walk | — |

**Default: A** (the lead, 2026-09-26). The database half checks record
rows by type, the outbox empty, nothing owed, delivered equal to
exported, and the cursor advanced. "Checked twice over" keeps a second
witness that is not the screen, and what the file says in SQL —
written, sealed, delivered, drained — is what a screen cannot.
Alternative: B, which becomes its own core task only if the maintainer
asks, and is never built in this task.

**What `T027` changed inside A (re-read, 2026-09-26).** The fork was
drawn when a record was one CRDT `BLOB` and nothing else; migration 0007
added `note_index`, one of the core's tables, whose `note` column is the
whole `Note` as JSON. Reading it costs A nothing and closes most of what
B was for. **The plan reads it**, under one rule: the script reads it
only where the screen has just walked the note closed — back on the
list after the label step, on the trash screen after the trash step —
and **requires** the entry there rather than skipping when it is
absent, so the check cannot pass vacuously; a missing entry at those
points is a finding (the list's walk is what fills it). The note is
found by its title in `note_index` and joined to `sync_records` by
`record_id`. Its JSON is the core's serde shape, not a wire contract:
the assertions name the keys they read, as the Dart check named its
columns. This is the lead's to confirm, since it is not in the
2026-09-26 wording of A; the alternative is A as worded, the content
left to the screen and the core's tests.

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
moving does not. `U018`'s 2026-09-26 revision of `ADR-0032` touched its
prose and table, not its binds, so the split still holds. Alternative:
B, dropping the `frontend/` binds only and leaving the `mobile/` ones
to `D013` in v2.1.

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
  files, `cairn adr for <frontend path>` names what it governed; the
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
  build step, the sidecar pull, `--device`, `--server-url`,
  `--skip-build`); change the names to `mobile/`'s, the steps to
  `mobile/`'s screens, and the database half to Fork 1's answer over the
  tables above. The sync step waits as described under Analysis.
- **The status sentences go with the links.** A page that says the app
  does not sync until F100, or that the Dart client is the reference
  until the shell is re-plumbed, is corrected in the same pass as its
  `frontend/` link; the Definition of done greps for both.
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
  doc/encryption.md,
  doc/architecture.md, doc/architecture/{deployment,records,
    scope-and-limits,sync-loop,wire-contract,account-records}.md,
  doc/differences-from-keep.md,
  core/CLAUDE.md, core/doc/architecture/{crypto,attachments,document,
    bindings,storage}.md, core/doc/slices/bindings-wasm/bindings-wasm.md,
  core/doc/slices/crypto/crypto.md,
  mobile/CLAUDE.md, mobile/doc/architecture.md,
  mobile/doc/architecture/android-build.md,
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
   `unused` notices at `d172a3a`; re-count), `git grep -n "frontend" --
   ':!frontend' | wc -l`, and the simulation's output before any edit.
   Confirm `F151`'s landed sha carries what this plan read on its tip.

Phase 1 — records and registry
2. Registry: drop the `frontend:` block; the schema's and README's prose
   name three registries.
3. Trap binds in `account-records.md`, `deletion.md`, `wire-contract.md`,
   `deployment.md`: each names the path the trap is about now.
4. `ADR-0038` per the ruling: the sentences, the three binds
   (`frontend/lib/**`, `frontend/doc/architecture.md`,
   `frontend/Dockerfile`), the `built_note`, r5's and *The browser*'s
   "already" clause. No Revisions line, no `revised` date. On `F151`'s
   tip the sentences to remove are: `built_note`'s "the re-plumbed
   Flutter shell, and the deletion of the Dart underside"; r7's "so its
   underside is deleted when the shell is re-plumbed" (its argument
   before it stays); *The phones*' "the Dart domain, data, sync and
   crypto are deleted when the shell is re-plumbed" (the section keeps
   "keeps its screens' knowledge and loses its underside" only if it
   reads as target, not status — the executor says which in the log).
   `F151` took "a record pass that waits at the network" and "a
   command's read before it writes inside the transaction that writes"
   out of *Not built* without naming them among what is built; the
   rewritten `built_note` names them (F151) beside the transfer pass
   (F150), names the Flutter shell on Android as built (F106-F121), and
   leaves as not built: search, the DOM shell (F099), iOS (F037). What
   stays of r3, *Cost accepted* ("re-plumbed and partly emptied") and
   the ADR-0037 paragraph under *The browser* is the decision's own
   reasoning and is not edited.
5. Every other record and `P001`: binds, detail, accepted records'
   evidence and links, per Fork 2's default — `ADR-0032` and `ADR-0039`
   included, `ADR-0032`'s prose left to `D013`. `cairn adr check` clean.
6. `doc/areas.yml`'s `client`.

Phase 2 — the runtime surface
7. Compose, `.env.example`, `smoke_test.py`, `check.mjs` (lines 2-5,
   28, 57-66, 201), `.cairn/cairn.yml`, `.vscode/`.
8. `doc/toolbox.md`: the rows go or change as the Analysis table says; a
   golden-path row for `mobile/` (who, what it needs: the packed core
   library, a debug build for `run-as`, a stack and a device).
9. `deployment.md` rewritten around one image until F099, the isolation
   pair and why, what `:9090` is; check the proxy section's base-path
   claim against the core's `Http` before carrying it over, and file it if
   it does not hold (`D027` names the same claim; hand it the answer).
10. The root and component pages in *Files to Modify*: `README.md`, root
    and component `CLAUDE.md`s, `prototype.md`, `encryption.md`, the
    architecture pages and their status sentences, the backend's three
    mentions.
11. `frontend/doc/architecture/`'s 23 pages: name each page's successor
    in the log; a browser-only subject (typography, the web half of
    persistence) is named for F099; a gap is filed as a v2 task. Two are
    already placed: `rejoining-an-account.md` → `sync-loop.md`'s rejoin
    section and the core's trap (`B158`); `outbox-gate.md` → `D014`,
    the task filed for it.

Phase 3 — the removal simulation
12. Run the simulation: nothing from `adr check`, baseline from `arch
    check`. Run the grep criteria below and account for every hit.

Phase 4 — the golden path and the phone
13. Port `frontend/tool/golden_path_check.py` to
    `mobile/tool/golden_path_check.py` per Fork 1, over the tables above.
14. On the emulator against a stack of the branch: the check passes.
15. With the maintainer's phone: the phone steps below (`T094`'s
    measurement may share the session; it is not this task's).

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
  maintainer picks Fork 1's B, and then as its own task. Reading
  `note_index` is SQL on the host, not core work.
- **Records:** no Revisions line and no `revised` date for a bind
  moving or a status sentence removed; no record says `frontend/` is
  frozen; `ADR-0032`'s prose is `D013`'s; the design notes are not
  edited.
- **`check.mjs`'s schema proof is `T091`'s** and reads the version
  from the file; this task changes the header source only.
- **`D012` and `D021` are not absorbed.** `D012`'s argument lives in
  `frontend/android/app/build.gradle`, which the freeze keeps; the
  golden-path script builds its own debug APK, so `D021`'s row is not
  needed here. `D027`'s four stale lines are its own unless the lead
  hands them here.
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

# nothing live says the transition is still under way
git grep -n -E "until F100|does not sync|shell is re-plumbed|stays the reference|until it goes|syncs through the core yet" -- ':!frontend' ':!doc/design-notes' ':!doc/adr'   # only checked_section.dart's "does not sync" (a checkbox's own state)
git grep -n -E "re-plumbed|deleted when|deletion of the Dart" -- doc/adr/0038-one-rust-core-and-a-shell-per-platform.md   # Revisions entries and Cost accepted only
# the same sentences wrapped over two lines: one fragment per alternative,
# each short enough to sit on one line (added in review round 1)
git grep -n -E "re-plumb|reference implementation|equal to the Dart|until the Flutter" -- ':!frontend' ':!doc/design-notes' ':!doc/adr'   # nothing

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
node core/bindings/wasm/check/check.mjs --browser firefox   # passed: true; headersSent COOP+COEP only
cd mobile && python3 tool/golden_path_check.py --server-url http://10.0.2.2:8191   # emulator: passes
docker compose -p keepclone-f117 down -v

# the other components, unchanged in behaviour
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd backend && ./gradlew test
```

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
   On the emulator, edit that note's body. Within one pass of the phone
   (one is due five seconds after the last began) the phone's open
   editor shows the edit without being closed — the pass refreshes the
   open note in the step that applies the page (`F151`), not at the
   pass's end — once with the phone's keyboard idle, once while it is
   composing a word (`B070`). While that pass is out, the phone keeps
   taking keystrokes: nothing freezes while it waits at the network.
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
- **The index entry is absent where the script requires it.** What
  would show it: the list or the trash screen drawn, and no
  `note_index` row for the note. A finding about when a walk fills, not
  a reason to make the read optional; if the lead declines the index
  read, A as worded stands.
- **The proxy claim does not hold for the core's `Http`** (a base path
  dropped). What would show it: the core joining with `Url::join`. Filed,
  and `deployment.md` says what holds.
- **Another branch edits a record's binds or a page here in the same
  window** — `U016` (`ADR-0013`'s prose), `D027` (the root docs), a
  post-`F151` fix. What would show it: a merge conflict at rebase; take
  theirs and redo the frontend-only lines.
