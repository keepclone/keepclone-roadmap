# Execution log: F090

## Baseline, before the first edit

Branch cut from `main` at `20dd250`. The plan's mechanical lines, run on
the untouched tree:

```yaml
fvm dart run build_runner build: wrote 92 outputs
fvm flutter analyze:             No issues found!
fvm flutter test:                All tests passed (2599)
cairn arch check:                no findings
cairn adr check:                 no findings

grep dart:io|path_provider|package:path/ over main.dart, app_database.dart:
  six hits -- the state the task removes
grep _openConnection app_database.dart:  two hits (:61, :99)
ls platform_storage*.dart:               absent
grep BlobContents app_database.dart:     absent
ls test/sync/database_blob_bytes_test.dart: absent
ls web/sqlite3.wasm web/drift_worker.js: absent
grep "flutter build web" doc/toolbox.md: absent
grep "run -d chrome" doc/toolbox.md:     absent
```

`fvm flutter build web` is deliberately not in the baseline: it has no
toolbox row yet, and the guard refuses a toolchain command that has none.
Step 2 adds the rows and then runs it, which is where the task's premise
gets checked rather than assumed.

## The premise, checked

With the rows in place, `fvm flutter build web` on the untouched tree fails
as the task says it does, though one step earlier than the description
names: not on `dart:io` but on `dart:ffi`, reached from
`app_database.dart` through `package:drift/native.dart` →
`package:sqlite3`. Same seam, same fix.

## Steps 4 to 7 were done as one

The checklist has the seam at 4, a clean `build web` at 5, and
`BlobContents`/`DatabaseBlobBytes` at 6-7. But `platform_storage_web.dart`
*is* what constructs `DatabaseBlobBytes`, so there is no order in which the
web half exists and the table does not, short of a placeholder written only
to be deleted. The three steps were done together and the build was run
after them. Nothing in 5's claim is weaker for it.

## A picture could not be attached in a browser, and that is not the seam

The first browser run reached the notes list, wrote a note and synced it,
and then refused every picture with "we could not attach that picture" and
an `UnsupportedError` in the log.

`ImageDescriptor` is a stub on the web. `ImageDescriptor.encoded` succeeds
and hands back a descriptor whose `width` and `height` each throw
`UnsupportedError` — so `AttachableImage._measure`, which wraps only the
`encoded` call in a `try`, threw from the property access two lines below
it. The plan's analysis had listed what compiles for web and found
attachments already answered by ADR-0014 r13; this is a second thing a
browser cannot do, and nothing short of running it could have found it.

It was fixed here rather than left as a follow-up, for three reasons: the
Goal asks for a picture drawn in a browser and could not otherwise be met;
no Boundary covers `attachable_image.dart`; and `flutter test` runs on the
VM, where the descriptor is real, so no suite on this machine can ever go
red over it — which is what makes it a bug rather than a limit.

The web build now measures a decoded frame instead. That is what the header
read exists to avoid, so it is taken only where the header cannot be read
(`kIsWeb`), and `measureByDecoding` is public so a VM test drives the
browser's branch directly. The fact itself is a trap on
`frontend/doc/architecture/attachments.md`, which is where the next person
to touch that file will be shown it.

## The unlock was measured twice, and the debug number alone would mislead

The plan's gate says `flutter run -d chrome`, which is a debug build: DDC,
unoptimised, one JS module per library. At the settled cost that unlock
took **19.7 s**, in chunks that held a frame for 68 ms each. The same code
compiled for release, on the same machine and browser, took **3.1 s** and
held no frame past 22 ms.

Reporting only the first would have put a figure in front of the maintainer
that is six times what the app they ship does, and would have described a
page that visibly stutters when the shipped one does not — on the one
decision ADR-0037 r7 defers to them. The release run reads the browser
rather than the app, because `dart:developer`'s log is an empty function on
the web and a release build writes nothing a console can show: frames held,
from `requestAnimationFrame`, and main-thread script seconds, from Chrome's
own counters. Both numbers are in `50-result.md` and in the ADR's Revisions
entry, each labelled with how it was taken.

That the app's logs vanish in a browser is itself a fact nobody had written
down. It is now a paragraph in `frontend/README.md`'s web section, which is
where somebody about to debug a browser-only problem will be.

## Review

Eight findings came back, all decided, and the maintainer had already
settled the unlock in two commits of their own on the branch
(`e486dde`, `c8301e4`). What follows is only what a reader could not get
from the diff.

### The rule about storage takes a name, because a test cannot take the enum

`browserStorageKeepsNotes` is asked about `WasmStorageImplementation.name`
rather than about the value. It would rather take the enum, and cannot:
`WasmStorageImplementation` reaches this tree through
`package:drift/wasm.dart`, which imports `dart:js_interop`, and the SDK's
`libraries.json` has that library on `dartdevc` and `dart2js` and on
neither VM target — so a test importing it would not compile at all, and
the rule would be pure and untested, which is the one thing the finding
asked against.

What that costs is a drift release renaming a value slipping past the
check. What catches it instead is the other finding: a rename arrives with
a version bump, and `web_artefacts_test.dart` fails on a version bump until
somebody looks. `storage_unavailable_test.dart` writes all five names out
for that reader.

### The zero-size branch has no test, and could not honestly have one

`measureByDecoding` now refuses a width or height of zero, the way
`_measureFromHeader` does. Nothing tests it, because the VM decoder will
not produce the state: a PNG declaring a zero dimension is refused by
`instantiateImageCodec` itself, so the call throws before a frame exists
and the refusal that arrives is the ordinary "did not decode" one. Probed
four ways — zero width, zero height, an empty pixel chunk, a header-only
GIF — and every one of them failed at the first call.

The branch stays because the two halves of the class owe its doc one
contract, which is what the finding said; it is a guard against an engine
that answers differently, not against bytes anybody can write here.

The refusal-*after*-instantiate path does have a test, which took finding
the right corruption: truncating a PNG or zeroing it from a fixed offset
breaks the chunk structure and fails at the first call as well. Zeroing
only the payload of the `IDAT` chunk, leaving every length, tag and
checksum in place, is what gets a codec created and then fails — which is
the path where a codec would leak, and the only one a `finally` can be
stood on.

### `meta` moved from a dev dependency to a runtime one

Dropping `package:flutter/foundation.dart` from a domain class took
`@visibleForTesting` with it, and `depend_on_referenced_packages` refuses
`package:meta` in `lib/` while it is only a dev dependency. It is now a
direct one. It is annotations and nothing else, first-party, already in the
lock, and erased from the build — so what it buys is a domain class that no
longer imports the Flutter framework to say one thing about a test.

### Opening the web database is not using it, and the finding's own example proved it

The finding names two causes — `WasmDatabase.open` throwing, and drift
choosing `inMemory` — and a mis-served `sqlite3.wasm` as one of the things
that causes them. It does not. Taking the file away and running it in a
browser, `WasmDatabase.open` **succeeded**, logged `sharedIndexedDb`, and
the app went on to fail on the first query with

```
RethrownDartError: TypeError: Failed to execute 'compile' on
'WebAssembly': Incorrect response MIME type. Expected 'application/wasm'.
```

out of `main.dart:42`, before `runApp` — which is the blank tab the whole
finding exists to remove. drift's remote client compiles the module inside
the worker on `ensureOpen`, so open answers before anything has been read,
and a server that has no such file answers the request with the page
instead of a 404: 200, `text/html`, and a database that will never run a
statement.

So the seam grew a fourth function. `ensureStorageAnswers(database)` runs
one `select 1` on the web and nothing at all on a device, and `main` asks
it inside the same `try`. Two calls rather than one because on the web
opening and working are genuinely two events; folding the check into
`openDatabaseExecutor` would need a `QueryExecutorUser` of its own and a
second copy of `schemaVersion` to hand `ensureOpen`, which is exactly the
kind of duplicate that goes stale.

This is the reason to run the thing rather than reason about it: the
implementation matched the finding as written and did not cover the case
the finding named.

### The web startup path was re-checked in a browser, the stack was not

`flutter build web` proves it compiles and the suite proves the rule, but
neither can see a browser refuse to start. Both paths were run by hand in
Brave 151.1.93.136: the ordinary one, which reaches the sign-in gate, logs
the storage it got, and says nothing about persistence because there is no
account on a fresh origin — which is finding 4 seen from outside; and the
failure, forced by taking `sqlite3.wasm` out of `web/`, which renders the
page with its reason instead of the app. The file was restored and
`web_artefacts_test.dart` re-run against its digest afterwards.

Enrolment and sync were not re-run: nothing in this pass touches the wire,
and the stack for it is the one this task already took down.
