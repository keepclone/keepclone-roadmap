# Result: F091

## Commit

One commit, `c5f05ed`, on
`feat/F091-hold-a-closing-tab-with-undelivered-work`, cut from `main` at
`ba1709d`:

```
feat(sync): ask before a browser tab closes on an undelivered edit

A closing tab got neither exit ADR-0021 gives. `hidden` fires with
nothing waiting on it, and `beforeunload` is synchronous, so no push
finishes inside it -- the edit was durable, and then sat there until
somebody came back to the tab, with nothing said about it.

It is now asked. SyncStatus.hasUndeliveredWork -- pending or
uploading, never a download, because a pull cut short loses nothing
while the browser's fixed wording says it might -- is read at the
instant the tab tries to go, by one beforeunload listener in a
browser-only half of core/lifecycle/. Every other build renders its
child and asks nothing, so no package:web import reaches them, and the
composition root stays the only place core and sync meet.

The browser run found what r5 does not say: nothing is delivered while
the confirmation is up, because Chromium blocks the page's main thread
for as long as it shows. outbox.md carries that, beside the three
places the event does not fire at all -- before the page has sticky
activation, on a mobile browser, and for attachment bytes the outbox
holds no row for.

Closes F091
```

## Summary

A browser tab closing on an undelivered edit now raises the browser's own
confirmation, and one with nothing outstanding closes as it always did.
The question is asked of the same status the sync indicator draws, so the
reason is already on screen when it is asked.

Three pieces, each in the slice that owns it:

```yaml
the predicate:  SyncStatus.hasUndeliveredWork, a derived getter in the
                sync domain
the hook:       HoldTheClosingTab in core/lifecycle/, one export and two
                halves behind a conditional import
the wiring:     app.dart, outermost, handing the hook a bool Function()
```

`core` reaches no feature slice, so the hook knows nothing of sync: it
takes a function, and the composition root is what joins the two — the
same shape `OnLeavingForeground` beside it already uses for the flush.

## Changes

| file | what it now does |
| --- | --- |
| `frontend/lib/sync/domain/sync_status.dart` | carries `hasUndeliveredWork`: pending changes or an upload in flight, and never a download. A getter, so value equality is untouched and the tracker's five-second republish still rebuilds nothing |
| `frontend/lib/core/lifecycle/hold_the_closing_tab.dart` | the export library and the contract both halves honour, including when the browser does not fire the event |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_native.dart` | renders its child and never calls the predicate; the default half, so no device build sees `package:web` |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_web.dart` | one `beforeunload` listener, added in `initState` and removed in `dispose` through **one** converted `JSFunction`; on a true answer it calls `preventDefault()` and sets the legacy `returnValue` |
| `frontend/lib/app.dart` | wraps what it already returned, reading `_syncModule.status.value.hasUndeliveredWork` at the instant of the event |
| `frontend/test/sync/sync_status_test.dart` | the predicate's truth table, six tests through the file's own `statusOf` |
| `frontend/test/core/hold_the_closing_tab_test.dart` | new: the native half renders its child and asks nothing, torn down or not |

No dependency was added: `web` was already direct, at the version in the
lock. `OnLeavingForeground`, `SyncActivityLatch`, `deliverOnTheWayOut` and
the two-second desktop exit bound are untouched.

## Tests

```yaml
fvm dart format .:      381 files, 0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       All tests passed (2630; baseline 2621)
fvm flutter build web:  built build/web
cairn arch check:       no findings
cairn adr check:        no findings
roady task check:       no findings
```

The plan's three greps, each silent on the branch before the first edit:

```yaml
package:web / dart:js_interop outside *_web.dart:  nothing
lib/core/ importing lib/**/sync/:                  nothing
addEventListener / removeEventListener in lib:     exactly two lines,
                                                   both in
                                                   hold_the_closing_tab_web.dart
```

`fvm flutter build web` is the only line that compiles the web half at
all; `analyze` and `test` both run on the VM, where the native half is
what answers.

**By hand, in a browser**, against a stack of this task's own on `8091`,
taken down with `-v` afterwards. What it settled:

| | outcome |
| --- | --- |
| queued edit, server unreachable, **close** | the browser's `beforeunload` confirmation |
| queued edit, server unreachable, **reload** | the same |
| nothing pending, settled, reload | no dialog; the page reloaded |
| stayed, waited for the loop, closed again | no dialog |
| confirmed reload with the server still gone | came back signed in, the edit still queued, the icon offline with a badge of 1 |
| server back | delivered on the next tick, the icon settled |

The origin survived every reload: no re-enrolment and no passphrase.
`40-log.md` says how the run was driven without leaving anything standing
behind a modal, and what it measured about the loop.

## Documentation

- **`frontend/doc/architecture/outbox.md`** gains the third exit beside
  the two it described, the three places it does not fire — sticky
  activation, mobile browsers, attachment bytes with no outbox row — and
  a `trap:` for the one genuine surprise: `.toJS` hands back a new
  JavaScript function on every call, so a listener removed through a
  second conversion is never removed.
- **`frontend/doc/architecture/sync-status.md`** lists the closing tab
  under "What each surface says", as the one reader that draws nothing.
- **`frontend/README.md`**: "a closing tab gets no grace" was no longer
  true and now says what it does instead.
- **`doc/adr/0037-web-is-a-supported-target.md`**: `built_note` drops "a
  closing tab is not held (F091)", and a dated revision records what F091
  built and what the run measured. `built` stays `partial` — F092 and
  F093 are still out. No claim, alternative or argument was edited, and
  `doc/adr/README.md`'s row was re-rendered from the frontmatter.
- **Deliberately untouched**: ADR-0021, which already carries its
  2026-09-15 revision pointing here; `doc/toolbox.md`, because this task
  added no command and ran none the page does not already ship.

## Follow-up

- **ADR-0037 r5 says the loop delivers while the user waits, and it does
  not.** Measured: a dialog held for 9 s produced a single 9148 ms gap in
  a 50 ms ticker and no request to the server. The claim is the
  maintainer's to reword — `00-RULES.md` sends a record carrying
  preference claims to them, and the plan's Boundaries said no claim is
  edited here — so the correction is a revision entry beside it and the
  behaviour is written out in `outbox.md`. Nothing rests on the
  difference: the edit is durable before the tab is asked anything.
- **A pending attachment upload with an empty outbox still closes the tab
  without a question.** Accepted and named in `outbox.md` rather than
  worked around; the outbox holds no row for a picture, so seeing it would
  mean a second read beside the status.
- **The web half has no automated test**, by construction: this project
  ships no browser test runner and the plan refused to add one. What
  covers it is `fvm flutter build web` for the compile and the by-hand
  run for the behaviour.
