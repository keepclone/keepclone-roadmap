# Execution log: F091

## Baseline, before the first edit

Branch cut from `main` at `ba1709d`, which carries F090. The plan's
mechanical lines, run on the untouched tree:

```yaml
fvm dart format .:      377 files, 0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       All tests passed (2621)
fvm flutter build web:  built build/web
cairn arch check:       no findings
cairn adr check:        no findings
roady task check:       no findings

grep package:web|dart:js_interop over lib, outside *_web.dart: nothing
grep "^import '.*/sync/" over lib/core/:                       nothing
grep addEventListener|removeEventListener over lib:            nothing
```

The three greps are the plan's own, and each was already silent, so
anything they print at the end is this change's.

## How the browser run was driven, since nobody could click

The plan's step 8 is the only check that sees the dialog, and a
`beforeunload` confirmation is a browser modal: anything driving the page
from inside it stops answering the moment the dialog is up. So the run was
driven over the Chrome DevTools Protocol, against the very browser
`fvm flutter run -d chrome --web-browser-flag=--disable-web-security`
launched — the CDP port is on that process's own command line, and a
throwaway Node client in the session's scratchpad spoke to it. Nothing of
it is in the repository and no toolbox row was added: the sanctioned run is
the toolbox's, and this only watched it.

That shape is what makes the modal safe. `Page.javascriptDialogOpening`
reports the dialog and its type without the driver being behind it, and
`Page.handleJavaScriptDialog` answers it, so the browser was never left
standing on a question. Enrolment, the note and the edits went in as
trusted input events at screenshot coordinates, which is also what gives
the page the sticky activation `beforeunload` needs.

The server was taken away from the browser with `Network.setBlockedURLs`
on `*localhost:8091*` — the Network panel's own request blocking rather
than full offline emulation, because the dev server has to keep serving
the page for a confirmed reload to be watched coming back. The two compose
lines were the toolbox's, on a stack of this task's own on `8091`.

There is no picture of the dialog. The desktop was locked for the whole
run, so an X root capture is a picture of the lock screen; what stands as
evidence is the protocol event, `type=beforeunload`, and the fact that
answering it decided whether the page stayed.

## Claim 5: the loop does not deliver while the dialog is up

ADR-0037 r5 says "the ordinary loop delivers while the user waits". It
does not. With a dialog held open for 9 s, a 50 ms ticker installed in the
page recorded **one gap of 9148 ms** across it — nine ticks in total, none
inside the dialog — and **zero requests** left for the backend while it was
showing. Chromium blocks the page's main thread for as long as a
`beforeunload` confirmation is up, and a Dart timer on the web is a timer
on that same thread, so the five-second loop is stopped with everything
else. Delivery resumes the moment the user stays, which the run then
watched happen.

That is the sentence `outbox.md` now carries, and ADR-0037 has a dated
revision beside r5 saying it. The claim itself was left alone: ADR-0037
carries preference claims, so `00-RULES.md` sends a change to the
maintainer, and the plan's Boundaries say no claim is edited here. The
reword is named as a follow-up in `50-result.md` instead.

## What the run settled, point by point

```yaml
queued edit, server blocked, close:   DIALOG (beforeunload), stayed
queued edit, server blocked, reload:  DIALOG (beforeunload), stayed
nothing pending, settled, reload:     no dialog, page reloaded
stayed, loop delivered, close again:  no dialog
confirmed reload, server still gone:  came back signed in, edit still
                                      queued, badge 1, offline icon
server back:                          delivered within one tick, icon
                                      settled
```

The origin survived every reload: the account was never re-enrolled and no
passphrase was asked for.

## Review

Seven findings came back, all decided by the maintainer before this pass
started, and two commits of theirs on the branch (`ab1b727`, `7e9510e`)
moved ADR-0037 r5 and ADR-0021's revision to what the code should ask.
What follows is only what a reader could not get from the diff.

### The predicate was asked of the wrong moment, and the docs hid it

`pendingChanges > 0` is true only once an edit is a `record_snapshots`
row, and the debounce holds it for five seconds before it becomes one. So
the commonest close of all — type, close — was the one that got no
question, and every check in the first pass happened to arrive after the
window had closed, which is why nothing caught it. The fix is two facts
ORed in `SyncModule.hasUndeliveredWork()`, because the queue is the only
thing that can answer for the window and it can answer synchronously.

`SnapshotQueue.hasUnqueuedEdits` reads `_snapshotsUnderWay` as well as the
buffer, and that second half is not defensive: `flush` removes the record
from `_dirty` **before** it assembles, so a buffer-only answer goes quiet
for the whole of the write that follows — which is exactly the moment an
editor closing on a note is in.

### The two widget tests could not fail, and the review proved it

`flutter test` runs on the VM, where the conditional import resolves to
the native half — so "the predicate is never called" and "a torn-down one
asks nothing either" asserted the native half's own definition back at
itself. The review broke the web file on purpose and watched them pass.
They are gone. What replaced them drives the widget through an installer
the test supplies, so what is asserted is the widget's own wiring: it
installs once with the predicate it was given, and removes on dispose.
The web installer stays untested on the VM and there is no way to change
that here; `fvm flutter build web` and the browser run are what cover it.

### One class, one definition

Both halves used to declare a `HoldTheClosingTab` of their own, which is
how the native one ended up with a constructor parameter it never read.
The halves are now one function each — `installBeforeUnload`, which
returns its own remover — and the widget is written once above them. The
web half converts `.toJS` once into a local and the remover closes over
it, which is the same guarantee the field gave and is what made the
injected installer possible at all.

### ADR-0037's F091 revision entry described a predicate that no longer exists

The maintainer's two commits reworded r5, the exit paragraph and
`built_note`, and edited the tail of the revision entry — but the entry's
own first sentence still said "pending or uploading, never a download",
which is not what the code asks any more. It now names
`SyncModule.hasUndeliveredWork()` and its three cases, and points at F094
for the bytes. No claim, alternative or argument was touched.

`doc/design-notes/2026-09-15-web-as-a-supported-target.md` still says
*pending or syncing* and was left alone on purpose: a design note is a
dated account of the session that produced ADR-0037, and its `decisions:`
list names the record as what carries them.

### How the two new cases were verified

Same method as the first run — the Chrome DevTools Protocol against the
browser the toolbox row launches, so nothing ever sits behind the modal —
on a stack of this task's own on `8091`, taken down with `-v` afterwards.

**Type and close inside the window.** Pinning from the list is an edit
that leaves the sync indicator on screen, which the note editor does not.
Pinned, cancelled the selection, and closed **1322 ms** later: the browser
put its confirmation up, `/sync/push` had not been called once since the
edit, and the screenshot taken a moment before shows the settled
cloud-with-a-check and **no badge** — so the status half was saying
nothing was owed while the tab was asking. Stayed; fourteen seconds later
the debounce had fired and the one push had gone, and closing again asked
nothing.

**A permanently refused row.** Produced by answering `/sync/push` with a
413 through `Fetch.fulfillRequest` — 413 is in the client's own permanent
set, so `_deliver` holds every queued row as `rejectedPermanently`. One
unpin, one refused push, and the sync screen then read "The server refused
the whole batch this change was in" over a single held note, with the
icon's badge still showing 1. Closing that tab asked **nothing**, which is
`pendingChanges == heldRows` answering false.
