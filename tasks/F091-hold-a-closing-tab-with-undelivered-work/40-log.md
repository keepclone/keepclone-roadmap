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
