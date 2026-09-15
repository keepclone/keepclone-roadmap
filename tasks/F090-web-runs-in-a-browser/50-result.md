# Result: F090

## Commits

Two on the branch from this work, and two of the maintainer's between them
(`e486dde`, `c8301e4`) accepting the unlock and moving its measurement into
`doc/adr/0037-web-is-a-supported-target/unlock-measurement.md`.

The first, `3a8e881`:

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

The second, `ba1709d`, answers the review, and names the task without a
keyword so the footer scan still finds exactly one:

```
fix(frontend): stop the web build rather than run it on nothing

A browser with no storage started the app anyway. WasmDatabase.open
succeeds against a sqlite3.wasm the server did not hand over -- the
worker compiles it on the first query, and a server with no such file
answers with the page -- so the failure arrived as an exception out of
main before runApp, which is a blank tab. Opening and answering are now
asked separately, drift settling on inMemory is refused by a rule a test
can put every name to, and either way main renders one page saying this
browser cannot keep notes. The persistence ask moves with it: persisted()
first, and only from a launch that already has an account, so the ask is
never a prompt over an empty origin.

Beside that: the picture branch asks the engine whether it has a header
reader instead of asking which platform it is on, and lets go of its
codec when the pixels are what fail; the two artefacts carry a record of
the release they came from, which a test puts to pubspec.lock and to
their own digests; one address check serves both halves of the BlobBytes
port; and the stopwatch around the passphrase stretch goes, because it
reaches nothing in a release web build and the measurement it took now
lives in the ADR.

The docs that had gone stale with the first commit say what is true:
where attachment bytes go, how many tables sync keeps, and what the
LazyDatabase does not buy.

Found by the review of F090.
```

## Summary

The browser is a target that runs now: it enrols against a stack, unlocks,
writes notes, keeps them across a reload, pushes what it wrote while the
server was down, and draws a picture it fetched on demand — and where it
cannot keep an account at all, it says so instead of starting.

Two seams carried every `dart:io` import and both were already ports, so
the change is one file's worth of decision — `platform_storage.dart`, a
conditional export beside `main.dart` — plus a second implementation of
`BlobBytes`, the page that runs when there is nowhere to write, and the two
release artefacts drift opens a wasm database through.

A reviewer looking for where this could still go wrong should read
`platform_storage_web.dart` first: it is the only file that decides
anything about a platform, and the only one no test on this machine can
execute. What guards it is `browserStorageKeepsNotes`, which is plain Dart
and does have a test.

Three things the plan did not know were found by running it, and each is
written up where the next person will meet it rather than only here.
`ImageDescriptor` is a stub on the web, which made every picture
unattachable; `dart:developer`'s log is an empty function there, so nothing
this app logs reaches a browser console in a release build; and a web
database that opens is not yet a web database that works.

## Changes

```yaml
frontend/lib/platform_storage.dart: >-
  new. The conditional export and the two signatures the composition root
  asks through. Native is the default half; web is taken on
  dart.library.js_interop.
frontend/lib/platform_storage_native.dart: >-
  new. Today's `_openConnection` and `_blobDirectory`, moved: a
  LazyDatabase over a path_provider file, and FileBlobBytes over a
  directory beside it. It has nothing to prove and nothing to ask for, and
  says why.
frontend/lib/platform_storage_web.dart: >-
  new, and the only file here that decides anything about a platform.
  WasmDatabase.open on the two pinned assets; the chosen storage and any
  missing browser features logged; one statement run to prove the storage
  answers at all; DatabaseBlobBytes handed in; and the persistence ask,
  which checks `persisted()` before it asks.
frontend/lib/storage_unavailable.dart: >-
  new. What says there is nowhere to keep notes, the rule that decides it
  for a browser, and the page that runs instead of the app. The rule is
  plain Dart so that a machine can test it.
frontend/lib/main.dart: >-
  dart:io, path and path_provider are gone; the executor, the blob bytes
  and the persistence ask come from platform_storage.dart, and a storage
  that cannot keep an account ends in a page rather than an exception.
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
  FileBlobBytes needs, and the bytes go in as they came where they are
  already a `Uint8List`.
frontend/lib/sync/domain/blob_envelope.dart: >-
  `requireBlobAddress` beside `isBlobAddress`, so the port's two
  implementations refuse the same things out of one place rather than two
  copies of it. `FileBlobBytes` and `DatabaseBlobBytes` both call it.
frontend/lib/notes/domain/attachable_image.dart: >-
  the size comes off the header where the engine has a reader and off a
  decoded frame where it says it has none, by catching that answer rather
  than by testing `kIsWeb`. The decode disposes its codec however it ends,
  and refuses a zero dimension the way the header read does. No Flutter
  framework import left in a domain class.
frontend/lib/auth/domain/keyring_vault.dart: >-
  no instrument. The stopwatch and its INFO line are gone: they reach
  nothing in a release web build and would have logged a wrong-passphrase
  attempt beside every real unlock. The doc points at the ADR's detail
  file, which says how to take the number again.
frontend/lib/sync/domain/blob_bytes.dart: >-
  KDoc. The sentence saying an IndexedDB implementation was not this
  pipeline's to answer is no longer true; the two implementations are
  named instead.
frontend/lib/sync/data/blobs_table.dart: >-
  KDoc only. No column added or removed. "Never in a column" now says in a
  column of *this* table, and names where the bytes are on each platform.
frontend/web/sqlite3.wasm: new. 730989 bytes, the sqlite3-2.9.4 release asset.
frontend/web/drift_worker.js: new. 355298 bytes, the drift-2.31.0 release asset.
frontend/web/artefacts.lock: >-
  new. Which release each of those came from and what it hashes to, so the
  pin is a record a test can read rather than a sentence in a document.
frontend/pubspec.yaml: >-
  `web` moves from a transitive dependency to a direct one, so
  navigator.storage.persist() is reached through typed bindings; `meta`
  moves from a dev dependency to a direct one, so a domain class can say
  `@visibleForTesting` without importing the Flutter framework for it.
  Both were already in the lock and neither adds anything to the build.
frontend/doc/slices/app/meta.yml: >-
  the app slice owns the two new test files.
```

## Tests

```yaml
fvm dart format .:     0 changed
fvm dart run build_runner build: clean
fvm flutter analyze:   no issues
fvm flutter test:      2621 passing, 0 failing (2599 before this branch)
fvm flutter build web: clean, JavaScript, no --wasm
cairn arch check:      no findings
cairn adr check:       no findings
roady task check:      no findings
```

New tests, twenty-two in all:

```yaml
test/sync/database_blob_bytes_test.dart:   # eight, the port's contract
  - bytes written at an address read back as those bytes
  - an address nothing was written to reads null
  - a removed address reads null
  - removing an address it never held is not an error
  - a sealed blob, which arrives typed, reads back as itself
  - a second write at one address replaces the first whole
  - a name that is not 64 lowercase hex is refused, on all three calls
  - signing out takes the bytes with it
test/notes/attachable_image_test.dart:     # four, the browser's branch
  - measuring by decoding gives the picture its own size
  - it refuses bytes that do not decode
  - it refuses a picture that only fails once a codec exists
  - it agrees with the header read on the same picture
test/storage_unavailable_test.dart:        # six, the rule and the page
  - the origin private file system keeps notes, either way it is reached
  - IndexedDB does, even the one drift calls unsafe
  - memory does not, which is the whole of the rule
  - the page says so, and says why when there is a why
  - the page says only the headline when nothing else is known
  - the failure keeps its reason where a log can read it
test/web_artefacts_test.dart:              # four, the pin
  - the record covers both files the web database opens through
  - each file is still the one its record hashed
  - neither package has moved past the artefact it is read by
  - each record names the release its own version came from
```

`DatabaseBlobBytes` is platform-independent Dart, so its contract is
answered on the VM over `AppDatabase(NativeDatabase.memory())` — the same
contract `blob_store_test.dart` puts to `FileBlobBytes`.

**Both halves of the artefact pin were made to fail before they were
trusted**: the recorded drift version was bumped by hand and the test
refused it, and a byte was appended to `drift_worker.js` and the test
refused that. Both were put back and the test re-run.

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

The review's changes to that path were re-checked in a browser with no
stack at all, because none of them touches the wire:

```yaml
starts:   the app reaches the sign-in gate and logs the storage it got
persist:  nothing asked and nothing logged about it, because a fresh
          origin holds no account -- which is the point of the change
refuses:  with `web/sqlite3.wasm` taken away, the page renders instead of
          the app, carrying the reason. The file was put back and
          `web_artefacts_test.dart` re-run against its digest
```

## The unlock, measured

**The numbers and how they were taken are on
`doc/adr/0037-web-is-a-supported-target/unlock-measurement.md`**, which is
where the maintainer put them and which r6 now names as its evidence. In
one line: about three seconds on the release build, with no frame held
longer than 22 ms, at m=64 MiB, t=2, p=1; the debug build is six times
slower and is not the figure that ships.

The maintainer read it and accepted it (`e486dde`), which states r7's
threshold by example. The Web Worker stays unbuilt and no task carries it.

Nothing in the tree measures this any more. The stopwatch that took the
debug number is gone: it reaches nothing in a release web build, which is
the build the figure is about, and on a device it would have timed every
mistyped passphrase into the log beside the real unlocks. The detail file
says how to take the number again — browser tools on a release build —
which is how the release half of it was taken in the first place.

This task moved `built` and added a dated `## Revisions` entry; r6's own
wording was the maintainer's to change and they changed it (`c8301e4`).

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
  are not built, and a dated `## Revisions` entry. No rationale claim
  edited here; the maintainer then rewrote r3 and r6 around the numbers
  and moved the measurement into a detail file of its own.
doc/adr/README.md: the index row for ADR-0037 follows `built`.
doc/prototype.md: >-
  "the build compiles against dart:io today" was the task's own premise and
  is no longer true.
frontend/doc/architecture/persistence.md: >-
  `blob_contents` in the table; a section on the database not resolving its
  own storage, with the four calls drawn and what the `LazyDatabase` does
  and does not buy; what a browser stores and where, why OPFS was not what
  it got, and what happens to the app where it can store nothing; a
  paragraph on the whole database sitting in the wasm heap while IndexedDB
  is the file system, and what bounds that; and the trap on the two pinned
  assets, now bound to `pubspec.yaml` and `pubspec.lock` as well, so a
  `pub upgrade` meets it.
frontend/doc/architecture/attachments.md: >-
  "Where the bytes live" covers both platforms, with the object diagram;
  and a trap on `ImageDescriptor` having no width or height on the web,
  which says that what decides is the error rather than the platform.
frontend/doc/architecture.md: the persistence row says what it now covers.
frontend/doc/slices/app/app.md: >-
  the slice is no longer three files, and the new one is the composition
  root's question rather than the schema's.
frontend/doc/slices/sync/sync.md: >-
  the bytes are no longer "files ... resolved in main.dart"; where they go
  is the composition root's, and this slice asks neither a filesystem nor
  a browser.
frontend/doc/slices/sync/meta.yml: eight bookkeeping tables, not seven.
frontend/README.md: >-
  a web-build section that points at the two toolbox rows rather than
  restating them, so the cross-origin paragraph exists once. What is left
  is what those rows do not say: the storage and its pinned artefacts, the
  page a browser with no storage gets, and that nothing the app logs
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
see is a bug rather than a follow-up. A decoded frame answers instead —
which is what the header read exists to avoid, so it is the fallback — and
`measureByDecoding` is public so a VM test drives the browser's branch
directly. What sends a build down it is the `UnsupportedError` itself,
caught in `_measure`: the engine is asked whether it has a reader rather
than which platform it is. The fact is a trap on `attachments.md`.

**A web database that opens is not a web database that works.**
`WasmDatabase.open` returns before the worker has compiled its wasm, so a
`sqlite3.wasm` a server answers with the page instead of the file — 200,
the wrong media type — opens cleanly, reports `sharedIndexedDb`, and
throws on the first statement. That is out of `main` before `runApp`,
which is the blank tab the review's first finding is about, and it is the
cause that finding names. `ensureStorageAnswers` runs one `select 1` on the
web and nothing on a device, and `main` asks it inside the same `try` as
the open. Found by running it, not by reading it.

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

## Review

Eight findings, all decided by the reviewer and all addressed. What each
came down to:

```yaml
1 a browser with no storage: >-
  it started the app anyway. `openDatabaseExecutor` now throws
  `StorageUnavailable` where the database will not open and where drift
  settled on `inMemory`, `ensureStorageAnswers` catches the case where it
  opened and answers nothing, and `main` renders one page instead of the
  app. The rule about which storage is acceptable is plain Dart with a
  test over every name drift can report. Native's shape is unchanged: it
  proves nothing and asks for nothing, and says why.
2 the decode leaked its codec: >-
  it is disposed in a `finally` now, and a zero dimension is refused the
  way the header read refuses one. The refusal-after-instantiate path has
  a test. The zero-dimension path does not, and could not honestly: the VM
  decoder refuses those bytes before a codec exists -- see 40-log.md.
3 kIsWeb: >-
  gone. `_measure` catches the `UnsupportedError` the descriptor throws and
  falls back to decoding, so the engine is asked rather than the platform
  guessed at. `measureByDecoding` keeps `@visibleForTesting`, now from
  `package:meta`, and no Flutter framework import is left in the class.
4 the persistence ask: >-
  `persisted()` first, and only from a launch that already has an account.
  The sign-in gate asks nothing, which was checked in a browser.
5 the stopwatch: >-
  removed, with it. The number and how to take it again are in the ADR's
  detail file.
6 the artefact pin: >-
  `web/artefacts.lock` records the release and the sha256 of each file,
  `test/web_artefacts_test.dart` puts that to `pubspec.lock` and to the
  bytes, and both halves were made to fail before being trusted. The trap
  binds `pubspec.yaml` and `pubspec.lock` too, so `cairn context` on
  either shows it.
7 stale and narrating docs: >-
  every one named. The `LazyDatabase` claim was the load-bearing one: it
  said the lazy open kept a platform channel off the path to the first
  frame, and it does not, because the bootstrap reads a row and resolves
  the blob directory before `runApp` either way. The `LazyDatabase` stays
  -- it is drift's own shape for `createInBackground` -- and the claim now
  says what it actually buys, which is nothing at startup.
8 two copies of one check: >-
  `requireBlobAddress` lives beside `isBlobAddress` and both
  implementations call it. `DatabaseBlobBytes.write` no longer copies a
  `Uint8List` to store it.
```

## Follow-up

```yaml
the worker: >-
  settled while this was in review. The maintainer accepted the release
  figure, so the fallback stays unbuilt and no task carries it (ADR-0037,
  2026-09-15). Left here only so a reader of this result is not sent
  looking for an open question.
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
a renamed drift storage would slip past the rule: >-
  `browserStorageKeepsNotes` is asked about the name of the implementation
  because a VM test cannot import the enum: `dart:js_interop` is web-only,
  so a test against `WasmStorageImplementation` would not compile. What
  catches a rename instead is the artefact pin, which fails on the version
  bump that brings it. Taking the enum directly would want the rule to
  live in the web half, where nothing can test it.
```
