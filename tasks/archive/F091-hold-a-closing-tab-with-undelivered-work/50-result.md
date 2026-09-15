# Result: F091

## Commits

Four on `feat/F091-hold-a-closing-tab-with-undelivered-work`, cut from
`main` at `ba1709d`. Two of them are the maintainer's, on ADR-0037 and
ADR-0021, and are not reproduced here.

`c5f05ed`, the first pass:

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

`b99ee98`, answering the review:

```
fix(sync): ask the closing tab about the edit that is not a row yet

The question was `pendingChanges > 0`, which is false for the five
seconds a debounced edit spends in the snapshot buffer -- so
type-and-close, the commonest close there is, got no question, and
every check in the first pass happened to land after the window had
shut. It counted the opposite case too: a row the server has refused
for good, which staying would never deliver, so that tab would have
gone on asking forever.

SyncModule.hasUndeliveredWork() now puts two facts together. The queue
answers synchronously for an edit still buffered or being written down
-- both halves, since a flush drops the record before it assembles --
and the status for a queued row no fault is holding, or bytes already
on their way up.

HoldTheClosingTab is one widget again, over a conditionally imported
installer. That drops the duplicated class and the parameter the native
half never read, and it lets a VM test drive the install-and-remove
wiring rather than assert the native half back at itself, which is what
the two tests it replaces were doing.

outbox.md states the attachment window honestly -- sub-second, a minute
behind a download backlog, indefinite once an upload was cut -- and
hands it to F094; it names the activity latch's one-second overshoot,
and leaves the dialog measurement where ADR-0037 keeps it.
prototype.md and the core slice page catch up.

Found by the review of F091.
```

## Summary

A browser tab closing while this device still holds an edit the server has
not got raises the browser's own confirmation; one with nothing deliverable
outstanding closes as it always did. The question is asked of the same
facts the sync indicator draws, so the reason for it is already on screen.

```yaml
the question:  SyncModule.hasUndeliveredWork(), synchronous, two sources
  buffered:    SnapshotQueue.hasUnqueuedEdits -- inside the debounce
               window, or the snapshot it became still being written
  queued:      SyncStatus.hasUndeliveredWork -- a row no fault is
               holding, or bytes already on their way up
the hook:      HoldTheClosingTab in core/lifecycle/, one widget over a
               conditionally imported installer
the wiring:    app.dart, outermost, handing the hook a bool Function()
```

`core` reaches no feature slice, so the hook knows nothing of sync: it
takes a function, and the composition root is what joins the two — the
same shape `OnLeavingForeground` beside it already uses for the flush.

## Changes

| file | what it now does |
| --- | --- |
| `frontend/lib/sync/data/snapshot_queue.dart` | answers `hasUnqueuedEdits` synchronously: the debounce buffer **and** the snapshots being written, because `flush` drops a record before it assembles |
| `frontend/lib/sync/domain/sync_status.dart` | carries `hasUndeliveredWork`: `pendingChanges > heldRows` — every row but the ones held for a fault — or an upload in flight |
| `frontend/lib/sync/sync_module.dart` | `hasUndeliveredWork()`, beside `deliverOnTheWayOut`, is the exit's other question and puts the two facts together |
| `frontend/lib/core/lifecycle/hold_the_closing_tab.dart` | the one `HoldTheClosingTab`: installs on `initState`, removes on `dispose`, and takes the installer so a VM test can drive both |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_native.dart` | `installBeforeUnload` returning a remover that does nothing; the default half, so no device build sees `package:web` |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_web.dart` | `installBeforeUnload` adding one `beforeunload` listener and returning a remover closed over the **one** converted `JSFunction` |
| `frontend/lib/app.dart` | wraps what it already returned, handing the hook `_syncModule.hasUndeliveredWork` |
| `frontend/test/sync/snapshot_queue_test.dart` | the buffered edit and the snapshot in flight, the second driven through a stalled assembler |
| `frontend/test/sync/sync_module_test.dart` | the two facts together: an edit is undelivered from the keystroke, not from the row |
| `frontend/test/sync/sync_status_test.dart` | the predicate's truth table, nine tests through the file's own `statusOf` |
| `frontend/test/core/hold_the_closing_tab_test.dart` | the widget's wiring, through an installer the test supplies |

No dependency was added: `web` was already direct, at the version in the
lock. `OnLeavingForeground`, `SyncActivityLatch`, `deliverOnTheWayOut` and
the two-second desktop exit bound are untouched.

## Tests

```yaml
fvm dart format .:      381 files, 0 changed
fvm flutter analyze:    No issues found!
fvm flutter test:       All tests passed (2636; 2621 before the task)
fvm flutter build web:  built build/web
cairn arch check:       no findings
cairn adr check:        no findings
roady task check:       no findings
```

`build_runner` was not run: nothing annotated `@freezed` or
`@JsonSerializable` changed, and no drift table moved.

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
what answers. **The web installer is therefore untested**, and cannot be
tested here: the build row and the by-hand run are what cover it.

**By hand, in a browser**, against a stack of this task's own on `8091`,
taken down with `-v` afterwards. What the two runs settled:

| | outcome |
| --- | --- |
| queued edit, server unreachable, **close** | the browser's `beforeunload` confirmation |
| queued edit, server unreachable, **reload** | the same |
| nothing pending, settled, reload | no dialog; the page reloaded |
| stayed, waited for the loop, closed again | no dialog |
| confirmed reload with the server still gone | came back signed in, the edit still queued, the icon offline with a badge of 1 |
| server back | delivered on the next tick, the icon settled |
| **an edit, then a close 1322 ms later** | the confirmation, with no `/sync/push` since the edit and a settled icon showing no badge |
| **only a row the server refused for good** | **no dialog**, with the sync screen naming the refusal and the badge still at 1 |

`40-log.md` says how both runs were driven without ever leaving anything
standing behind a modal.

## Documentation

- **`frontend/doc/architecture/outbox.md`** carries the third exit beside
  the two it described: what the two facts are, the three places it does
  not fire, the attachment window stated honestly and handed to `F094`,
  the activity latch's one-second overshoot, and a `trap:` for `.toJS`
  handing back a new JavaScript function on every call.
- **`frontend/doc/architecture/sync-status.md`** lists the closing tab
  under "What each surface says" as the one reader that draws nothing, and
  says it is half the answer.
- **`frontend/doc/slices/core/core.md`** names the new hook beside
  `OnLeavingForeground` on the `lifecycle/` line.
- **`frontend/README.md`** and **`doc/prototype.md`**: "a closing tab gets
  no grace" and "a closing tab is not held" were both stale, and now say
  what `built_note` says.
- **`doc/adr/0037-web-is-a-supported-target.md`**: `built_note` drops its
  clause, and the F091 revision entry names the predicate as built and
  hands the bytes to `F094`. r5, the exit paragraph and ADR-0021's
  revision are the maintainer's own two commits. No claim, alternative or
  argument was edited here, and `doc/adr/README.md`'s row was re-rendered
  from the frontmatter.
- **Deliberately untouched**:
  `doc/design-notes/2026-09-15-web-as-a-supported-target.md`, which still
  says *pending or syncing* — it is a dated account of the session that
  produced ADR-0037, and its `decisions:` list names the record as what
  carries them; and `doc/toolbox.md`, because this task added no command
  and ran none the page does not already ship.

## Review

Seven findings, all decided by the maintainer before this pass, and all
acted on:

1. An edit inside the debounce window holds the tab, through
   `SnapshotQueue.hasUnqueuedEdits` ORed in by
   `SyncModule.hasUndeliveredWork()`. `beforeunload` still does no I/O.
2. A row held for a fault comes out of the predicate; one frozen by its
   owning domain stays in, because closing the tab closes the editor that
   froze it. The truth table covers every `OutboxHold` value.
3. `HoldTheClosingTab` is defined once, over a conditionally imported
   `installBeforeUnload`; the duplicated class and the unread parameter
   are gone.
4. The two tests that could not fail are gone, replaced by three that
   drive the widget through an injected installer.
5. `outbox.md` states the attachment window honestly and points at `F094`,
   and names the latch's one-second overshoot.
6. `doc/prototype.md` no longer says a closing tab is not held.
7. `core.md` names the hook, and the umbrella says why it is not a third
   case inside `OnLeavingForeground` — Flutter's web engine maps only
   `focus`, `blur` and `visibilitychange` onto lifecycle states and never
   reports `didRequestAppExit` there.

And one owner per fact: the 9 s / 50 ms measurement lives only in
ADR-0037's revision, the predicate's reasons only on the getter, and the
`didRequestAppExit` reasoning only in `on_leaving_foreground.dart`.

## Follow-up

- **`F094` carries the attachment bytes.** A picture whose note has already
  been delivered is outside this predicate, and once an upload has been cut
  the gap is indefinite. `outbox.md` states it and hands it over.
- **The web installer has no automated test**, by construction: this
  project ships no browser test runner and the plan refused to add one.
