# Result: F090

## Commit

```
feat(frontend): run the app in a browser, with its storage in the origin

The web target did not compile at all: the database resolved its own file
and reached dart:ffi through drift/native, and the attachment bytes were
files. Both were already ports, so the composition root now answers both
-- a LazyDatabase over a path_provider file and a directory of blobs on a
device, drift's wasm database and a table of bytes in it in a browser --
and neither main.dart nor app_database.dart imports dart:io any more.
AppDatabase's executor is required, so "the database does not resolve its
own storage" is a fact the compiler keeps.

A picture could not be attached in a browser either: ImageDescriptor is a
stub there and answers width and height with UnsupportedError, which no
test on the VM can ever see. The web build measures a decoded frame.

doc/toolbox.md gains the rows that build and run the target, because
without one nothing in the toolchain could see a web-only break. The
unlock is measured at the settled cost and the numbers are on ADR-0037,
whose `built` moves from none to partial.

Closes F090
```

## Summary

The browser is a target that runs now: it enrols against a stack, unlocks,
writes notes, keeps them across a reload, pushes what it wrote while the
server was down, and draws a picture it fetched on demand.

Two seams carried every `dart:io` import and both were already ports, so
the change is one file's worth of decision — `platform_storage.dart`, a
conditional export beside `main.dart` — plus a second implementation of
`BlobBytes` and the two release artefacts drift opens a wasm database
through. A reviewer looking for where this could have gone wrong should
read `platform_storage_native.dart` against the code it replaced: the
native path had to keep resolving its file lazily, on the first query and
not at startup, and it does.

Two things the plan did not know were found by running it, and both are
written up where the next person will meet them rather than only here.
`ImageDescriptor` is a stub on the web, which made every picture
unattachable; and `dart:developer`'s log is an empty function there, so
nothing this app logs reaches a browser console in a release build.

## Changes

```yaml
frontend/lib/platform_storage.dart: >-
  new. The conditional export and the two signatures the composition root
  asks through. Native is the default half; web is taken on
  dart.library.js_interop.
frontend/lib/platform_storage_native.dart: >-
  new. Today's `_openConnection` and `_blobDirectory`, moved: a
  LazyDatabase over a path_provider file, and FileBlobBytes over a
  directory beside it. The resolution stays inside the LazyDatabase, so
  when it happens has not moved either.
frontend/lib/platform_storage_web.dart: >-
  new. WasmDatabase.open on the two pinned assets, the chosen storage and
  any missing browser features logged, DatabaseBlobBytes handed in, and
  navigator.storage.persist() asked once and logged -- not awaited,
  because nothing branches on the answer.
frontend/lib/main.dart: >-
  dart:io, path and path_provider are gone; the executor and the blob
  bytes come from platform_storage.dart.
frontend/lib/database/app_database.dart: >-
  the executor is required and `_openConnection` is gone, which is what
  makes "the database never resolves its own file" checked rather than
  agreed. BlobContents registered. Four io imports removed.
frontend/lib/sync/data/blob_contents_table.dart: >-
  new. One row per address: the address, and the sealed bytes. A table of
  its own, because `blobs` is read by every transfer pass and the free.
frontend/lib/sync/data/database_blob_bytes.dart: >-
  new. BlobBytes over AppDatabase. One `insertOnConflictUpdate`, so the
  port's "never leave a partial write readable" holds without the rename
  FileBlobBytes needs; the same address check, so the two implementations
  accept the same things.
frontend/lib/notes/domain/attachable_image.dart: >-
  the size is read from the header where the engine reads one and off a
  decoded frame where it does not, which is the browser. See Findings.
frontend/lib/auth/domain/keyring_vault.dart: >-
  one Stopwatch around the passphrase stretch, one INFO line carrying the
  duration and the cost. The whole instrument (ADR-0037 r7).
frontend/lib/sync/domain/blob_bytes.dart: >-
  KDoc. The sentence saying an IndexedDB implementation was not this
  pipeline's to answer is no longer true; the two implementations are
  named instead.
frontend/lib/sync/data/blobs_table.dart: >-
  KDoc only. No column added or removed. "Never in a column" now says in a
  column of *this* table, and names where the bytes are on each platform.
frontend/web/sqlite3.wasm: new. 730989 bytes, the sqlite3-2.9.4 release asset.
frontend/web/drift_worker.js: new. 355298 bytes, the drift-2.31.0 release asset.
frontend/pubspec.yaml: >-
  `web` moves from a transitive dependency to a direct one, so
  navigator.storage.persist() is reached through typed bindings. Already
  in the lock at 1.1.1; nothing else moved.
```

## Tests

```yaml
fvm flutter analyze:  no issues
fvm flutter test:     2609 passing, 0 failing (2599 before this branch)
fvm flutter build web: clean, JavaScript, no --wasm
cairn arch check:     no findings
cairn adr check:      no findings
roady task check:     no findings
```

New tests, ten in all:

```yaml
test/sync/database_blob_bytes_test.dart:  # seven, the port's contract
  - bytes written at an address read back as those bytes
  - an address nothing was written to reads null
  - a removed address reads null
  - removing an address it never held is not an error
  - a second write at one address replaces the first whole
  - a name that is not 64 lowercase hex is refused, on all three calls
  - signing out takes the bytes with it
test/notes/attachable_image_test.dart:    # three, the browser's branch
  - measuring by decoding gives the picture its own size
  - it refuses bytes that do not decode
  - it agrees with the header read on the same picture
```

`DatabaseBlobBytes` is platform-independent Dart, so its contract is
answered on the VM over `AppDatabase(NativeDatabase.memory())` — the same
contract `blob_store_test.dart` puts to `FileBlobBytes`.

By hand, in Brave 151.1.93.136 on Linux, against a stack of this branch's
own on `:8091` (`docker compose -p keepclone-mine`, taken down with `-v`
afterwards). The shared stack on `:8080` was not touched. The browser was
started with `--web-browser-flag=--disable-web-security`, which the plan
settled, because F092 has not made the two same-origin yet:

```yaml
enrol:    an account is created against localhost:8091 and opens
unlock:   measured, below
write:    a note is written, titled and edited, and pushed
reload:   both notes and the picture survive a full page reload
storage:  drift chose sharedIndexedDb; the browser was missing
          dedicatedWorkersInSharedWorkers and sharedArrayBuffers
offline:  the stack was stopped, a note written, the page reloaded -- the
          note was still there and still unpushed -- and the stack
          started: it was pushed at the next pass
picture:  a picture was attached, sealed and delivered; after a sign-out
          and a re-connect on a fresh origin the card drew it again, and
          the browser's own request log shows where it came from:
          GET /attachment/blobs/ed60879f...
persist:  asked once, refused, logged at INFO, nothing on screen
```

## The unlock, measured

At the settled cost — m=64 MiB, t=2, p=1 — on one Linux machine, in Brave
151.1.93.136:

| | debug build | release build |
| --- | --- | --- |
| the passphrase stretch | 19.7 s | ~3.1 s |
| longest frame held | 159 ms | 22 ms |
| typical chunk | 68 ms | under 50 ms |
| tasks over 50 ms | 258, 18.1 s of the 19.7 | none |
| main-thread JavaScript | — | 2.2 s of the 3.1 |

**The release figure is the one to decide on.** It is what the app does
when it is shipped; the debug figure is beside it because the plan's gate
prescribes `flutter run -d chrome`, which is a debug build, and a number
taken there and quoted alone would have been six times the truth.

They are read differently, and that is worth knowing before either is
trusted. The debug number is the app's own: a `Stopwatch` around
`KeyringVault._passphraseKey`, logged at INFO, which is the line that
stays in the tree so the number can be re-taken after a browser update.
The release build writes no log a browser can show, so its numbers are the
browser's own — `requestAnimationFrame` gaps for the frames held, Chrome's
`ScriptDuration` counter for the JavaScript seconds, and a `longtask`
observer that recorded nothing at all across the whole unlock.

What that says about ADR-0037 r6: it holds, and more comfortably than it
claimed. On the build that ships the unlock does not stutter — no frame in
it is held longer than one the notes list itself drops — and the page is
simply busy for about three seconds, once per device. **The threshold is
still the maintainer's to state, and the worker is not built**: that is
what "measure and stop" asked for, and this is the number to state it
against.

**r6's closing sentence is now answerable** — "how long a chunk takes in a
browser has not been measured" is no longer true, and the sentence could be
replaced by the release figures. That is a proposal, not an edit: r6 is an
empirical claim and this run re-measured it rather than reversing it, so
what this task changed is `built` and a dated `## Revisions` entry beside
it (`doc/adr/00-RULES.md`).

## Documentation

```yaml
doc/toolbox.md: >-
  two rows, added before the build was first run: one that builds the web
  target and one that runs it. The build row says it is the only line on
  the page that can see a dart:io import reaching the web half; the run
  row says why a browser run needs its web security off until F092, and
  that a debug run is the only one whose log lines are readable.
doc/adr/0037-web-is-a-supported-target.md: >-
  `built` none -> partial with a `built_note` naming the three parts that
  are not built, and a dated `## Revisions` entry carrying both
  measurements, the storage drift chose and why, and the refused
  persistence. No rationale claim edited.
doc/adr/README.md: the index row for ADR-0037 follows `built`.
doc/prototype.md: >-
  "the build compiles against dart:io today" was the task's own premise and
  is no longer true.
frontend/doc/architecture/persistence.md: >-
  `blob_contents` in the table; a section on the database not resolving its
  own storage, with the two halves drawn; what a browser stores and where,
  and why OPFS was not what it got; and a trap on the two pinned assets --
  what they are pinned to, and what a `pub upgrade` of drift or sqlite3
  then owes.
frontend/doc/architecture/attachments.md: >-
  "Where the bytes live" covers both platforms, with the object diagram;
  and a trap on `ImageDescriptor` having no width or height on the web.
frontend/doc/architecture.md: the persistence row says what it now covers.
frontend/doc/slices/app/app.md: >-
  the slice is no longer three files, and the new one is the composition
  root's question rather than the schema's.
frontend/README.md: >-
  a web-build section the two toolbox rows reference: the two commands, the
  pinned assets, the cross-origin flag, and that nothing the app logs
  reaches a browser console.
doc/design-notes/2026-09-15-web-as-a-supported-target.md: >-
  deliberately not edited. It records what was thought on 2026-09-15; the
  numbers go to the ADR's Revisions entry (doc/adr/00-RULES.md).
frontend/tool/golden_path_check.py: >-
  deliberately not edited, and not waived: it reads notes, documents,
  labels, note_labels, record_snapshots, quarantined_records and
  record_heads, names no blob table and no column that moved, so it stays
  true.
```

## Findings

**`ImageDescriptor` is a stub on the web, and the failure is silent
everywhere a test can look.** `ImageDescriptor.encoded` succeeds there and
hands back a descriptor whose `width` and `height` each throw
`UnsupportedError`, so `AttachableImage._measure` — which wrapped only the
`encoded` call — threw from the property access two lines below it, and
every picture in a browser came back as "we could not attach that
picture". `flutter test` runs on the VM, where the descriptor is real, so
no suite on this machine could ever go red over it.

It was fixed here rather than filed, because the Goal asks for a picture
drawn in a browser, no Boundary covers that file, and a limit no test can
see is a bug rather than a follow-up. The web build measures a decoded
frame instead — which is what the header read exists to avoid, so it is
taken only under `kIsWeb` — and `measureByDecoding` is public so a VM test
drives the browser's branch directly. The fact is a trap on
`attachments.md`.

**Nothing the app logs reaches a browser console in a release build.**
`dart:developer`'s `log` is an empty function under dart2js, so
`AppLogger` writes into it and nothing comes out; the lines are visible
under `fvm flutter run -d chrome` only because the debug service relays
them. This is why the release measurement had to be taken from the browser
rather than from the app, and it is a paragraph in `frontend/README.md`'s
web section. Whether the web build should route `package:logging` to
`console` instead is a decision, not a fix, and it is not made here.

**Which storage an origin gets is decided by whoever serves it.** drift
landed on `sharedIndexedDb`, not the origin private file system, because
OPFS wants either a shared worker that may spawn a dedicated one — Firefox
alone — or cross-origin isolation, which is the `Cross-Origin-Opener-Policy`
and `Cross-Origin-Embedder-Policy` pair a server sets. That makes it F092's
question rather than this one's, and it is now on `persistence.md` and in
the ADR's revision.

## Follow-up

```yaml
the worker, or not: >-
  ADR-0037 r7's threshold is unstated and the number is now in hand. On the
  release build the unlock holds no frame past 22 ms, which is an argument
  for leaving it on the main thread; it is the maintainer's call and a task
  of its own either way.
r6's closing sentence: >-
  "how long a chunk takes in a browser has not been measured" could be
  replaced by the release figures. An empirical claim, re-measured and not
  reversed, so it is proposed here rather than edited.
cross-origin isolation, in F092: >-
  serving the build with COOP and COEP would move the web database from
  IndexedDB to OPFS, and is also what a wasm build of the client would
  need. Worth deciding there rather than leaving it to whatever the
  browser happens to allow.
Safari and Firefox: >-
  measured in neither. The design note's `still_open` asks for all three;
  this run had one browser on one machine.
logging on the web: >-
  every log line the app writes is discarded in a browser release build.
  Routing `package:logging` to the console on web is a small change and a
  real decision, and nothing here needed it.
a picture is re-encoded by the browser's picker: >-
  the 119 KiB PNG handed over arrived as 5.5 KiB. `image_picker_for_web`
  honours the bound and the quality the app asks for, where the desktops
  ignore both. Not a defect -- the sniff and the measurement both run on
  what comes back -- but it is a difference nothing had written down.
```
