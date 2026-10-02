# F117 result: mobile/ is the client, frontend/ is frozen

## Commit

Four commits on `feat/F117-close-the-flutter-transition`, base `0607bb0f`,
tip `66398c69` (review round 1's fixes folded into the commit that owns
each file; the pre-commit hook passes on every one).

```text
doc(adr): bind every record to the code that does its job now          ce32fbc2
chore(mobile): take the frozen client out of the stack and the gates   af233974
doc(mobile): describe mobile/ as the client and frontend/ as frozen    0c12af10
test(mobile): walk the golden path over the core on a device           66398c69
                                                      (footer: Closes F117)
```

## Summary

Nothing outside `frontend/` builds, tests, binds or reads it any more, and
the removal is one `git rm`: on a copy of the tip with `frontend/` removed,
`cairn adr check` finds nothing (124 at the base) and `cairn arch check`
gives the baseline's 10 `unused` notices (it refused to run at the base).
Every record's `frontend/` bind moved to its `mobile/` or `core/`
successor or went (Fork 2 = A); ADR-0038 lost the sentences that said the
Dart underside is deleted and its `built_note` names the Android shell as
built. The compose stack is `db` and `backend`; the smoke test, the wasm
check, the fvm pin and the editor config no longer touch the frozen tree.
The golden path is ported to `mobile/tool/` over the core's tables (Fork 1
= A, with `note_index`) and passes on the emulator against a stack of the
branch.

Where to look first: ADR-0038's frontmatter and *The phones*;
`doc/architecture/deployment.md` (rewritten); `mobile/tool/
golden_path_check.py` (new); the record bind table in the log.

## Changes

```yaml
records (34 + P001):    binds/detail/evidence moved or dropped; the table
                        is in 40-log.md, Phase 1. No Revisions line, no
                        `revised` change anywhere
ADR-0038:               three binds out; r5 and *The browser* lose "the web
                        image already sends"; r7 loses its status clause;
                        *The phones* loses its first sentence (read as the
                        transition, not the target); built_note: Android
                        shell built (F106-F121), not built: search, the DOM
                        shell (F099), iOS (F037)
registry:               slices/schema.yml has three registries; README's C4
                        paragraph names mobile (10) and core (8)
traps:                  account-records, deletion, wire-contract, deployment
                        binds point at core/ or backend/ paths
doc/areas.yml:          `client` = the core and a shell over it
docker-compose.yml:     no `web` service; header says one image until F099
.env.example:           KEEPCLONE_BACKEND_URL gone; six variables
smoke_test.py:          section 12 (the web image) and its helpers gone; the
                        CORS section is now 12; docstring says --web-url is
                        the allowed origin
check.mjs:              ISOLATION_HEADERS constants; no read of nginx.conf
.cairn/cairn.yml:       toolchain.pins: [mobile]
.vscode/:               SDK at mobile/.fvm; two launch configs, cwd mobile
doc/toolbox.md:         frontend rows, the vector regeneration, the Chrome
                        and browser-image rows gone; golden-path row is
                        mobile's; stack and smoke rows say two services
deployment.md:          one image and db, :9090 empty until F099, the
                        isolation pair and why, the proxy claim checked
                        against the core's Http (holds)
root/component docs:    CLAUDE.md, README.md, frontend/CLAUDE.md (the freeze
                        paragraph only), mobile/CLAUDE.md, mobile
                        architecture pages, core/CLAUDE.md and crypto pages
                        (the committed vectors are the reference),
                        doc/architecture.md, records, scope-and-limits,
                        sync-loop, account-records, wire-contract links,
                        encryption.md, prototype.md, differences-from-keep,
                        core attachments/document/bindings/storage,
                        bindings-wasm slice page, backend README, CLAUDE,
                        conventions, config slice page, settings.gradle.kts
new:                    mobile/tool/golden_path_check.py
```

## Tests

```yaml
simulation (tip 66398c69, frontend/ removed):
  cairn adr check:   no findings
  cairn arch check:  10 findings (unused) — the baseline's
here:
  cairn adr check:   no findings
  cairn arch check:  10 findings (unused)
  cairn context mobile/lib/main.dart: slice mobile/app; ADR-0009, ADR-0022,
    ADR-0038, P001; read next mobile/ and core/ pages
core:    fmt clean; clippy -D warnings clean; cargo test --no-fail-fast
         1385 passed, 0 failed, 53 ignored
mobile:  dart format 0 changed; flutter analyze no issues; flutter test
         1608 passed (no core library)
stack (keepclone-f117, WEB_PORT 9191, BACKEND_PORT 8191):
  ps --services: backend, db
  curl -sI :9191: connection refused (exit 7)
  smoke_test.py: 111/111 passed
wasm:    wasm-pack build ok; check.mjs --browser firefox: passed: true,
         headersSent Cross-Origin-Opener-Policy same-origin and
         Cross-Origin-Embedder-Policy require-corp only
backend: ./gradlew test — BUILD SUCCESSFUL; 205 tests, 0 failed, 0 skipped
golden path: passed on emulator-5554 at 845a04b4 (below); round 1's
         changes to it are its docstring only, so it was not rerun
wrapped status fragments: git grep -n -E "re-plumb|reference
         implementation|equal to the Dart|until the Flutter" outside
         frontend, notes and records → nothing
```

Every line above was rerun at `66398c69` except the emulator run and the
browser check (round 1 touched only comments in the files that feed
them).

### The golden path on the emulator

`cd mobile && python3 tool/golden_path_check.py --server-url
http://10.0.2.2:8191` (second run `--skip-build`; the first run's app was
killed by the emulator's low-memory killer at launch while `cargo test`
loaded the host, before any step):

```text
== Checking what this run needs
   [ok] server at http://127.0.0.1:8191/server/info is up, api version 1
== Installing on the device                    [ok] installed
== Clearing app data                           [ok] cleared
== Launching the app                           [ok] connect screen is up
== Pointing the app at http://10.0.2.2:8191    [ok] typed
== Testing the connection                      [ok] offers to create an account
== Creating an account   [ok] account created, enrolled, the kit marked saved
== Tapping the FAB       [ok] note created and its editor opened
== Typing title and body [ok] title and body typed
== Pinning the note      [ok] pinned
== Markup strip          [ok] body formatted as Heading 1
== Hashtag               [ok] label 'gplabel' created and attached
== Back to the list      [ok] the card shows title, body and label
== Reading the note index the list's walk filled
   [ok] note 53e42f48-…: 'GpTitle', a level-1 heading 'GpBody ', pinned,
        ranked, one label id 941f6ff7-…
== Force-stop, relaunch  [ok] the note survived a full app restart
== Sync                  [ok] sync screen says 'Everything is synced'
== Reading the core's sync tables
   [ok] outbox empty, nothing due, the note delivered, records
        {'labels': 1, 'note': 1, 'settings': 1}, cursor at 11
== Reopen, delete        [ok] moved to the trash and left the notes list
== Trash                 [ok] the note is in the trash
== Reading the note index the trash's walk filled
   [ok] the note carries TrashedAt 1790440872
== Sync                  [ok] sync screen says 'Everything is synced'
== Reading the core's sync tables
   [ok] outbox empty, nothing due, the note delivered, …, cursor at 12
   [ok] the delete synced: the note's delivered version moved
GOLDEN PATH: ALL CHECKS PASSED
```

The emulator afterwards: the 26eabe0 debug APK reinstalled, `adb reverse
tcp:8080 tcp:8080` in place; the run's `pm clear` wiped the app's data, so
it is **not signed in** to the test account and has to join it again.

## The phone steps (next APK batch)

Not run here. They ran on the dcb097b batch: *Device check* below.

**`golden_path_check.py` wipes the app's data on the device it runs on**
(`pm clear` is its first step): the phone is signed out and empty after
step 2 and has to join its own account again afterwards, and so does any
emulator it is pointed at.

1. A stack of the branch the phone reaches over the LAN:
   `WEB_PORT=9191 BACKEND_PORT=8191 docker compose -p keepclone-f117 up
   --build -d`; the phone's server address is `http://<host LAN IP>:8191`.
2. Pack the core for the phone: the `cargo ndk` row in `doc/toolbox.md`
   (arm64-v8a; this execution packed only x86_64). Then
   `cd mobile && python3 tool/golden_path_check.py --device <serial>
   --server-url http://<host LAN IP>:8191` — it passes on the phone.
3. A second device on the same account: the emulator, running a debug
   build of this branch (`cd mobile && fvm flutter build apk --debug
   --target-platform android-x64` after the x86_64 `cargo ndk` row, then
   `adb -s emulator-5554 install -r
   build/app/outputs/flutter-apk/app-debug.apk` — not the 26eabe0 APK it
   carries now), joined with the recovery kit the phone's account shows
   (Account → recovery kit), at the server address
   `http://10.0.2.2:8191` (the host's stack through the emulator's alias)
   or the LAN address the phone uses, `http://<host LAN IP>:8191`.
4. On the phone, open the golden-path note (in the trash after step 2 —
   restore it first, or create a note by hand for steps 4-5) and leave the
   editor open. On the emulator, edit that note's body. Within one pass of
   the phone (due five seconds after the last began) the phone's open
   editor shows the edit without being closed — once with the phone's
   keyboard idle, once while it is composing a word (B070). While that
   pass is out, the phone keeps taking keystrokes.
5. Type on the phone in the open note; the emulator shows it.
6. Screenshots of 4 and 5 into this result; `docker compose -p
   keepclone-f117 down -v`.

## F100's acceptance criteria

| Criterion | Run | Holds |
|---|---|---|
| `mobile/pubspec.yaml` has no drift, http, cryptography, appflowy_editor; analyze clean | `grep -E "^\s+(drift\|http\|cryptography\|appflowy_editor):" mobile/pubspec.yaml` → nothing; `fvm flutter analyze` → no issues | yes |
| Exactly one Dart file names the generated package, exporting the value classes; enforced by `cairn arch check` | `grep -rln "package:keepclone_core" mobile/lib` → `lib/core/core_bindings.dart` only | the fact holds, but **`cairn arch check` does not enforce it**: the toolbox's gate row does — `grep -rn "^import 'package:keepclone_core" mobile/lib \| wc -l` (`doc/toolbox.md`, the row at 639 on this branch; `mobile/doc/slices/core/core.md:90`), which matches `^import` lines only. What arch check enforces is the other half: a feature slice reaches the core only through `lib/core/**`. The criterion's wording is the lead's to correct in F100 |
| No Dart file parses a record, holds a key, or decides which notes a view holds; no cubit holds a rule | reviewed: `mobile/lib` imports no crypto, storage or HTTP package (pubspec above); `core_secrets.dart` hands handles, not keys; views are the core's `OpenView`/windows (`notes-list.md`); `server_address.dart` holds the one named exception (a caution on typed text, documented as such) | yes, as reviewed; not re-audited file by file in this task |
| Widget tests fake the Dart interface and pass with no core library | `fvm flutter test` → 1608 passed; no jniLibs or host library read from `test/` | yes |
| `flutter_rust_bridge` pinned without a caret on three sides; both generated halves committed | `=2.13.0` in `core/bindings/flutter/Cargo.toml`; `2.13.0` in the package's pubspec; `--version 2.13.0` in the toolbox's codegen row; `frb_generated.rs` and `lib/src/rust/**` tracked | yes |
| The golden path passes on Android against a backend of the branch, screen and SQLite both | the run above, emulator-5554, stack on :8191; the phone in *Device check*, step 2 | yes |
| A note edited on a second device appears in the phone's open editor, and the phone's open note reaches the other device | *Device check*, steps 3-5 | yes |
| `mobile/`'s architecture page, CLAUDE.md and registry describe a shell; `frontend/` frozen, not built, not tested, not in compose or the registry; ADR-0038's built_note names F099 and F037 | read; compose `ps --services` = backend, db; registry block gone; built_note | yes |

## Every `frontend` hit outside frontend/, with its reason

`git grep -n "frontend" -- ':!frontend'` at the tip: 59 lines (291 at the
base).

```yaml
the pages that say it is frozen:
  CLAUDE.md:14, README.md:14,18, mobile/CLAUDE.md:21,
  mobile/doc/architecture.md:32
the commit scope:        CLAUDE.md:295 (`- frontend`)
the trap roots:          doc/architecture/traps/schema.yml:108 — kept on
                         purpose: while the tree exists, a root dropped
                         reports every trap in frontend/doc/ as misplaced
                         (about a hundred findings, measured in
                         preparation), and once frontend/ is removed a
                         missing root is silent, so the git rm needs no
                         edit here either
superseded records' prose and evidence:
  ADR-0006:20,37,48,94; ADR-0007:47,71,78,143,316; ADR-0037:202,309,322
dated design notes:      doc/design-notes/* (19 lines)
comments naming where a port came from:
  core/crates/keepclone-core/src/application/status.rs:5,
  core/crates/keepclone-core/tests/application.rs:577,
  core/crates/keepclone-document/src/rank.rs:5,
  core/crates/keepclone-document/tests/{checklist.rs:2, operations.rs:3,
    rank.rs:2, session.rs:3},
  core/doc/architecture/application-api.md:393,
  core/doc/architecture/attachments.md:627 (the Dart client's
    prepare-then-write, named in words for a reader coming from it),
  mobile/doc/architecture/editor.md:905,1178, pictures.md:195,
  mobile/lib/notes/editor/drag/checklist_drag.dart:225,
  mobile/lib/notes/editor/drag/dragging_row.dart:179,
  mobile/lib/notes/editor/note_checklist_body.dart:59,
  mobile/lib/notes/editor/widgets/checklist_menu.dart:4,
  mobile/lib/notes/list/selection.dart:73,
  mobile/lib/notes/list/widgets/selection_app_bar.dart:13,
  mobile/lib/notes/pictures/delivery_mark.dart:10,
  mobile/lib/notes/pictures/picking/device_picture_picker.dart:22,
  mobile/test/notes/list/sort_order_sheet_test.dart:37
task text:               none in this repository (the board is a sibling)
```

Markdown links into `frontend/` outside `frontend/` and the design notes:
ADR-0006:94 only (superseded). `docker-compose.yml`, `.cairn`, `.vscode`,
`core/bindings/wasm/check`, `slices/schema.yml`: no hit. `cd frontend` in
the toolbox, CLAUDE.md, README.md: no hit. The status-sentence grep
(`until F100|does not sync|shell is re-plumbed|stays the reference|until
it goes|syncs through the core yet`) outside frontend, notes and records:
`checked_section.dart:12` only (a checkbox's own state). In ADR-0038,
`re-plumbed|deleted when|deletion of the Dart`: *Cost accepted* (410) and
the 2026-09-17 Revisions entry (521) only.

## `frontend/doc/architecture/` → where its content lives

In 40-log.md, Phase 2 (all 23 pages placed; `typography.md` is
browser-only and F099's; `outbox-gate.md` is D014's).

## Documentation

Updated as listed under Changes. Left alone on purpose: the design notes;
superseded records' prose and evidence; ADR-0032's prose (D013's);
`doc/encryption.md`'s reason for Argon2 `p = 1` (a finding, below);
`README.md`'s "why it stores whole snapshots rather than edits" and
`prototype.md`'s roadmap link (D027's root-docs ground).

## Findings to file

1. **The editor's delete says nothing and offers no undo.** From the
   editor, *Delete* → *Delete note?* → the editor closes and the list
   shows no "Note moved to trash" with *Undo*. Keep shows exactly that,
   and `frontend/` did (its golden path asserted it). v2 (shipped before).
2. **A picture the account deleted draws a broken glyph.**
   `mobile/doc/architecture/pictures.md`'s table draws `blobDeleted` as
   `broken_image_outlined`; ADR-0014 ("What a device draws": the account
   says deleted → no tile) and `frontend/`'s grid leave the tile out. v2.
3. **The colour contrast test lost the derived dark.** `frontend/`'s
   `control_chrome_contrast_test.dart` checked `onSurface` over a derived
   dark for every hue (ADR-0033 r4's 4.69:1 at L 0.20);
   `mobile/test/notes/colour/note_palette_contrast_test.dart` checks the
   eleven swatches only. ADR-0033 r4's evidence now points at the source
   comment. v2.
4. **`mobile/doc/architecture/editor.md` does not say a read-only note's
   text stays selectable**, which `doc/differences-from-keep.md` relies on
   (it now links the page). A sentence and a widget test. v2.
5. **Argon2 `p = 1`'s reason rests on the frozen client.**
   `doc/encryption.md` and `core/doc/architecture/crypto.md` pin `p` to 1
   because `package:cryptography` hangs on lanes in isolates; no live
   client uses it now. Whether the pin keeps another reason (every wrap
   must open everywhere, the browser worker) is ADR-0020's to re-derive;
   the text was not reworded here.
6. **Two accepted records' `built_note`s name the Dart client as a
   status**: ADR-0027 ("the Dart client's gate and keep-both are built")
   and ADR-0041 ("the Dart client pads nothing"); and ADR-0020:318 ("The
   *Library* section below describes the Dart client"). Outside this
   task's authorised record edits; for the lead.
7. **The toolbox's emulator row says the probe `main.dart` draws** (a
   phase, `ServerInfo`, an account made) — `main.dart` draws the whole
   shell. Stale since F111; D021's ground.
8. **F099's description names `frontend/tool/golden_path_check.py`** —
   now `mobile/tool/golden_path_check.py` (tasks are text; reported, not
   edited).

## Follow-up

- F100's closure is the lead's: `ready` → `in-progress` → `review` with a
  result pointing here; the maintainer accepts.
- The phone steps above: run on the dcb097b batch (*Device check*).
- The emulator needs re-joining to the test account.
- D013 shrinks to ADR-0032's prose (Fork 2 = A); the lead's task-update.

## Device check

The phone steps above, numbered as there.

```yaml
dates:   2026-09-27, the lead's agent (steps 1-6 but one half of 4);
         2026-10-02, the maintainer (step 4 while SwiftKey composes)
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
devices: Galaxy S23 (SwiftKey); emulator-5554 as the second
         device
frames:  {keepclone}/screenshots/dcb097b
```

- **Step 1, the stack: done.** The branch had merged, so the stack was
  main's machine-wide one on the host's `:8080`, not a stack of the
  branch. The phone reached it as `http://127.0.0.1:8080` through `adb
  reverse` (`/actuator/health` UP); the emulator as
  `http://10.0.2.2:8080`.
- **Step 2, the golden path on the phone: PASS.** Run from a checkout
  of main at ff4cfbc8 with `--skip-build` and this APK in place:
  `GOLDEN PATH: ALL CHECKS PASSED` (enrol, note, Heading 1, label,
  restart, sync with the cursor at 12, trash and Undo, trash, sync with
  the cursor at 14).
  Frames: `phone-golden-path.txt`, `phone-F117-4-golden-path-end.png`.
- **Step 3, the emulator on the phone's account: PASS.** The emulator
  signed out of its own account and joined with the phone's kit at
  `http://10.0.2.2:8080`; its list shows GpTitle, restored from Trash
  on the phone.
  Frames: `phone-F117-5-kit.png`, `phone-F117-5-emulator-joined.png`.
- **Step 4, the keyboard idle: PASS.** "Emuone" typed on the emulator;
  the phone's open editor read "GpBody Emuone" at the next look, under
  5 s, and did not close.
  Frames: `phone-F117-6-emulator-edit.png`,
  `phone-F117-6-remote-edit-in-open-editor.png`.
- **Step 4, the phone keeps typing while a pass is out: PASS.** 19
  letters, one every 0.7 s, on the phone while the emulator put
  "Emutwo " at the body's start. Both editors ended on "Emutwo GpBody
  EmuonePhonekeysduringpass", every letter in order.
  Frame: `phone-F117-6-typing-through-remote-edit.png`.
- **Step 4, while SwiftKey composes (B070): PASS, the maintainer on
  2026-10-02.** The phone composing `Wond`; the emulator inserted at
  the note's start, and in a second run `REMOTE` at its end. Each
  showed in the phone's open editor within 5 s; the end insert read
  `Wond|REMOTE`, with "Wonder" still suggested. No frames. The agent's
  run could not show this half: `adb shell input text` commits text
  directly, so no composition runs.
- **Step 5, the phone's typing reaches the emulator: PASS.** The
  emulator's open editor shows the phone's letters.
  Frame: `phone-F117-7-emulator-shows-phone-typing.png`.
- **Step 6: done.** The frames are the ones named above. No stack of
  the branch was brought up, so there was none to take down.
