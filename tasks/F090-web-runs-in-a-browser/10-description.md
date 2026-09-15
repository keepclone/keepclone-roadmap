# Run the app in a browser, with its storage in the origin

# Abstract

Web compiles against `dart:io` today, so nothing runs in a browser at all

# Context

ADR-0037 makes web a supported target, best-effort by construction, and
`doc/design-notes/2026-09-15-web-as-a-supported-target.md` carries the
session. Two seams carry every `dart:io` import, and both are ports
already:

- `frontend/lib/database/app_database.dart` resolves its own file and
  opens a `NativeDatabase`. The constructor takes an executor; the
  composition root should hand one in, native or web, through a
  conditional import. On web that is drift's `WasmDatabase.open` with
  `sqlite3.wasm` and `drift_worker.js` in `web/`, which drift documents
  and which lands in the origin private file system with an IndexedDB
  fallback.
- `frontend/lib/sync/domain/blob_bytes.dart` is the port; `FileBlobBytes`
  is the native implementation and `main.dart` resolves its directory.
  On web the bytes are a table in the same drift database (ADR-0037 r3).
  Web already fetches on demand (`keepsEveryAttachment: !kIsWeb`).

What compiles unchanged: the secure stores (`flutter_secure_storage` has
a web implementation, origin storage under a WebCrypto key), the crypto
suite, `image_picker`, the editor's platform checks, the hidden-tab flush.

The unlock: `package:cryptography` takes its no-ffi Argon2 path on web,
yields every 500 blocks, and spawns nothing. ADR-0037 r7 keeps it on the
main thread and asks for a measurement at the settled cost (m=64 MiB,
t=2, p=1) in a browser: total time, and how long a chunk holds a frame.
The fallback, if the maintainer refuses the number, is a Web Worker
running the same Dart code through `CryptoSuite.stretchPassphrase`, a
second entry point compiled with `dart compile js`. Not a second Argon2.

Eviction: ask `navigator.storage.persist()`; a wiped origin is a new
device and enrols again. Nothing to build for that beyond the ask.

No toolbox row builds web today, so a web-only compile break is
invisible. `doc/toolbox.md` says a command without a row is not shipped.

Nothing serves the build from the backend yet — that is F092 — so a
browser run reaches the stack cross-origin, and the backend disables CORS
on purpose (ADR-0037 r4, `backend/.../config/SecurityConfig.kt:34`). The
by-hand run is made with the browser's web security off until F092 lands;
no CORS policy is written here.

## Settled with the maintainer on 2026-09-15

- **Measure and stop.** The executor records the unlock's total time and
  its longest frame in the task result and does not build the worker.
  The maintainer decides with the number in hand; a refused number makes
  the worker a follow-up task, not part of this one.
- **JavaScript is the compile target.** The default `flutter build web`;
  no cross-origin isolation headers, and every dependency compiles. Wasm
  is a lever to measure later if the number is poor.
- **Which storage drift lands on is drift's, not this task's.** It probes
  the browser and takes the best available; the executor records what
  Chrome chose and what it was missing. Nothing here decides it.

# Goal

The app runs in Chrome from `fvm flutter build web`: enrols, unlocks,
writes a note, keeps it across a reload, syncs against the running stack
and shows a picture fetched on demand. The unlock is measured and the
number written down.

# Acceptance Criteria

- `doc/toolbox.md` has a row that builds and one that runs the web
  target, and the build is clean under the pinned SDK.
- `app_database.dart` and `main.dart` import nothing from `dart:io` on
  web; the executor and the blob bytes are handed in by the composition
  root through conditional imports, and the native path is unchanged.
- Attachment bytes on web live in a table of the drift database, behind
  the existing `BlobBytes` port, with a unit test against the port.
- A note written offline in the browser survives a reload and is pushed
  when the server is back.
- `navigator.storage.persist()` is asked once, and its answer is logged,
  not surfaced.
- The unlock at the settled cost is measured in Chrome: total time and
  the longest frame, recorded in the task result and in a dated
  `## Revisions` entry on ADR-0037 beside r6. The design note is not
  edited. The worker fallback is not built here: the maintainer decides
  on the number.
- `frontend/doc/architecture/persistence.md` and `attachments.md` say
  what the web build stores and where.

# Evidence

- ADR-0037, and the 2026-09-15 design note
- `frontend/lib/database/app_database.dart:99-105` — `_openConnection`,
  `NativeDatabase` on a `path_provider` file
- `frontend/lib/main.dart:50-53` — `FileBlobBytes` on a resolved directory
- `frontend/lib/app.dart:221` — `keepsEveryAttachment: !kIsWeb`
- `package:cryptography` 2.9.0, `lib/src/dart/argon2.dart:690-696` — the
  yield every 500 blocks; `argon2_impl_browser.dart` — no isolates
- `frontend/doc/architecture/testing.md` — "Argon2id never completes
  inside `testWidgets`", the same timers under a fake clock
