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
