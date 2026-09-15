# Plan — F091 Hold a closing tab while work is undelivered

## Analysis

### What the app does on the way out today

`frontend/lib/core/lifecycle/on_leaving_foreground.dart` is the whole of
it. One widget, two paths:

- `AppLifecycleState.hidden` — started, never awaited. A hidden tab
  reaches it, but the platform is already leaving.
- `didRequestAppExit` — awaited, bounded by `SyncModule._exitPushTimeout`,
  and it never answers `AppExitResponse.cancel`. Desktop only.

`frontend/lib/app.dart` wires it in one line around `MultiProvider`, with
`onLeaving: _syncModule.deliverOnTheWayOut` — which makes the debounce
buffer durable and then asks for a flush.

A browser reaches neither usefully: `hidden` fires with nothing waiting on
it, and `beforeunload` is synchronous, so no push completes inside it.
ADR-0037 r5 settles what is left: **block**.

### SD — the close path this task adds (ASCII, sequence)

```text
  user        browser            HoldTheClosingTab        SyncStatus
   |            |                       |                     |
   |-- close -->|                       |                     |
   |            |-- beforeunload ------>|                     |
   |            |                       |-- whileUndelivered? ->|
   |            |                       |<-- true ------------|
   |            |<-- preventDefault() --|                     |
   |<= browser's own dialog ============|                     |
   |            |                       |                     |
   |-- stay --->|   (the five-second loop goes on delivering)  |
```

Nothing in the handler does I/O. It reads one value and answers.

### The state it reads

`SyncModule.status` → `SyncStatusTracker.status` →
`ValueListenable<SyncStatus>`, the same value the icon, the sync screen
and the banners read (`frontend/doc/architecture/sync-status.md`). The two
fields that matter:

- `pendingChanges` — "Changes this device still owes the server, held rows
  included". Every undelivered record is a row until the server acks it.
- `activity` — `idle | downloading | uploading`, latched for a one-second
  floor by `SyncActivityLatch`, and published **only when a phase has
  work**. The attachment transfer pass reports `uploading` through a
  source of its own (`SyncStatusTracker.reportTransferActivity`).

`SyncStatus.unknown` (before the first read) carries `pendingChanges: 0`
and `activity: idle`, so an unobserved status never holds the tab. That is
the right default: nothing is known, and a dialog over nothing is worse
than a close.

### Slice edges

| path | slice | may reach |
| --- | --- | --- |
| `lib/core/lifecycle/**` | `core` | `database` only |
| `lib/app.dart` | `app` | `core/**`, `sync/sync_module.dart`, `sync/domain/**` |
| `lib/sync/domain/**` | `sync` | — |

`core` may not reach `sync`. So the hook takes a `bool Function()` and
imports nothing of sync's; the composition root is what joins the two,
exactly as it already does for `onLeaving`.

### The conditional-import shape `F090` left

`lib/platform_storage.dart` is a library that exports one of two halves:

```dart
export 'platform_storage_native.dart'
    if (dart.library.js_interop) 'platform_storage_web.dart';
```

Native is the default, so a VM test, an Android build and a Linux build
never see `package:web`. `lib/platform_storage_native.dart` also shows the
accepted cost: it takes an argument only the web half uses, "which is the
price of one signature for both". This task copies that shape.

---

## Implementation Strategy

Three pieces, each in the slice that owns the question.

**1. The predicate, in the domain.** A derived getter on `SyncStatus`:

```dart
bool get hasUndeliveredWork =>
    pendingChanges > 0 || activity == SyncActivity.uploading;
```

A getter and **not a field**: `SyncStatus` is compared by value so that the
tracker's five-second republish does not rebuild the notes grid, and every
field is in `==` and `hashCode`. A derived getter changes neither. It reads
no health field — being offline, stale or full is not undelivered work, and
reading one of them here is how a scoped answer leaks a status-wide branch.

**2. The hook, in `core/lifecycle/`,** as a widget with two halves:

```text
core/lifecycle/hold_the_closing_tab.dart          the export, and the contract
core/lifecycle/hold_the_closing_tab_native.dart   returns its child, asks nothing
core/lifecycle/hold_the_closing_tab_web.dart      one beforeunload listener
```

```dart
HoldTheClosingTab({
  required bool Function() whileUndelivered,
  required Widget child,
})
```

A widget rather than an `install(...)` function, for the reason
`OnLeavingForeground` already gives: it has a lifetime — add on
`initState`, remove on `dispose` — and `app.dart` wires it in one line
rather than growing plumbing of its own.

A `bool Function()` rather than the `ValueListenable` itself, and rather
than a captured `bool`: the answer is needed **at the instant of the
event**, and a listener would rebuild the tree on every status tick for a
value nothing draws.

The web half does exactly this and nothing else:

```dart
// Converted once, and this same object is what `dispose` removes.
late final JSFunction _listener = _onBeforeUnload.toJS;

void _onBeforeUnload(web.BeforeUnloadEvent event) {
  if (!widget.whileUndelivered()) return;
  // The spec path, then the legacy one Safari still reads.
  event.preventDefault();
  event.returnValue = '';
}
```

Sketch, not dictation: the parameter is typed as the event itself so
nothing casts, and the repo's "no trailing comments" rule is why these
sit above their lines. `BeforeUnloadEvent.returnValue` is a `String`
setter in `web` 1.1.1.

`_listener` is a field because `.toJS` **hands back a new JS function every
call** (`dart:js_interop`), so `removeEventListener(..., _onBeforeUnload.toJS)`
removes nothing and the handler outlives the widget. Both halves are
converted once and the same object is added and removed.

No message is composed: the wording is the browser's, fixed since 2016
(ADR-0037 r5). `returnValue = ''` is the legacy trigger, not a string
anybody reads.

**3. The wiring, in the composition root.** `app.dart` wraps what it
already returns:

```dart
return HoldTheClosingTab(
  whileUndelivered: () => _syncModule.status.value.hasUndeliveredWork,
  child: OnLeavingForeground(
    onLeaving: _syncModule.deliverOnTheWayOut,
    child: ...
  ),
);
```

Outermost, because it is about the tab, which contains everything else.

### Shapes rejected on the way

| shape | why not |
| --- | --- |
| a `ValueNotifier<bool>` on `SyncModule` the hook listens to | a second source of the same fact, which is `F001`'s own defect; the AC forbids it |
| a field on `SyncStatus` instead of a getter | it enters `==`, and value equality is what stops the five-second republish rebuilding the grid |
| `kIsWeb` and one file | `package:web` would then be imported by every build; the conditional import is what keeps it off native, and `F090` already set the shape |
| the hook reading `SyncModule` directly | `core` may reach `database` and nothing else |
| any push, beacon or worker inside the handler | ADR-0037 rejects all three; `beforeunload` is synchronous |
| `fvm flutter test --platform chrome` for the web half | a run this project does not ship and `doc/toolbox.md` has no row for; the build row and the by-hand browser run are what cover it |

---

## Assumptions

The maintainer was not available for this preparation. Two readings are
the prep session's, recorded so a reviewer can reverse either cheaply.

### A1 — a download does not hold the tab

**Assumed:** `hasUndeliveredWork` is
`pendingChanges > 0 || activity == SyncActivity.uploading`. A tab pulling
records with an empty outbox closes without asking.

**Why.** The task text says "a pull-only flush with nothing outstanding
does not block", and ADR-0037 r5's "a sync is running" is about the edit
that has nowhere else to be. Nothing is lost by closing during a pull: the
cursor advances only over what was applied, so the next visit pulls the
rest. The browser's fixed wording says changes may not be saved, which is
false of a download — and `activity` is a *latched* value with a
one-second floor, so blocking on `downloading` would put a dialog up for a
second after a pull that is already finished. `uploading` is kept because
the attachment transfer pass is the one thing that reports it with an
empty outbox, and those bytes really are undelivered.

**If no** — if r5 is to be read literally as any activity at all: change
the comparison to `activity != SyncActivity.idle`, and the two
`downloading` rows in the truth table. One line and one test each; no
other part of this plan moves.

**Decided** — yes, on 2026-09-15 by the session driving the task on the
maintainer's instruction. A dialog that says changes may be lost, over a
download that loses nothing, is the friction ADR-0037 r5 was written to
avoid.

### A2 — ADR-0037's `built_note` is this task's to correct

**Assumed:** the executor edits ADR-0037's `built_note` to drop "a closing
tab is not held (F091)" and appends a short dated revision saying what
F091 built, following `F090`'s precedent in the same record. `built` stays
`partial` (F092 and F093 are still out). No `rationale` claim, alternative
or argument is touched.

**If no** — drop step 9's ADR line; the record then says a closing tab is
not held while it is, which `00-RULES.md`'s "update the architecture docs
in the same pass" refuses, so this is the expensive direction.

**Decided** — yes, on 2026-09-15 by the session driving the task: F090
set the precedent in the same record.

---

## Files to Modify

| file | why |
| --- | --- |
| `frontend/lib/sync/domain/sync_status.dart` | the predicate, as a derived getter, with the reason `downloading` is not in it |
| `frontend/lib/core/lifecycle/hold_the_closing_tab.dart` | new — the export of the two halves and the contract both honour |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_native.dart` | new — returns its child; the default half, so no build but a browser's takes it |
| `frontend/lib/core/lifecycle/hold_the_closing_tab_web.dart` | new — the one `beforeunload` listener, added and removed with one converted function |
| `frontend/lib/app.dart` | wires the predicate to the hook; the only place the two slices meet |
| `frontend/test/sync/sync_status_test.dart` | the predicate's truth table, through the file's existing `statusOf` helper |
| `frontend/test/core/hold_the_closing_tab_test.dart` | new — the native half renders its child and never asks the predicate |
| `frontend/doc/architecture/outbox.md` | the web exit beside the two it describes, where it does not fire, and the `.toJS` trap |
| `frontend/doc/architecture/sync-status.md` | one bullet under "What each surface says": the closing tab is now a reader of the status |
| `frontend/README.md` | "a closing tab gets no grace" stops being true under "The web build" |
| `doc/adr/0037-web-is-a-supported-target.md` | `built_note` and a dated revision (A2) |

---

## Task Checklist

1. **Baseline first.** Run the mechanical half of the done gate before
   the first edit and note what it says, so a line that was already red
   is not read as this change's.
2. Add `SyncStatus.hasUndeliveredWork` with its reasoning comment.
3. Add its truth table to `frontend/test/sync/sync_status_test.dart`,
   using the file's `statusOf` helper. The claims:
   - a queued edit holds the tab, whether or not the server is reachable;
   - a held row holds it too — `pendingChanges` counts held rows, and a
     row frozen by its owning domain is the user typing, which is exactly
     an edit that has not gone anywhere;
   - an upload in flight with an empty outbox holds it, which is the
     attachment pass reporting through its own source;
   - a download with an empty outbox does **not** (A1);
   - an idle, empty, healthy status does not, and neither does
     `SyncStatus.unknown`;
   - being stale, being offline, or a full account does not, with an
     empty outbox and nothing running: health is not undelivered work.
4. Add the three `hold_the_closing_tab*.dart` files.
5. Add `frontend/test/core/hold_the_closing_tab_test.dart`. The claims:
   the widget renders its child, and on the VM half the predicate is never
   called — including after the widget is torn down.
6. Wire it in `app.dart`.
7. `fvm dart format .`, then the mechanical gate below. `fvm flutter
   build web` is the only line that compiles the web half at all.
8. The by-hand browser run below, against a stack of the executor's own.
   It is the only check that sees the dialog. Record what it answered
   about the loop while the dialog is up (claim 5) — that answer decides
   one sentence in step 9.
9. Documentation, in this order: `outbox.md` (the web exit, where it does
   not fire, the trap), `sync-status.md` (one bullet), `README.md` (the
   stale sentence), ADR-0037 (`built_note` + revision, per A2).
10. Re-run the mechanical gate, write `50-result.md`, propose the commit
    message. Do not commit.

---

## Boundaries

**`OnLeavingForeground` is not touched.** Not its `hidden` listener, not
`didRequestAppExit`, not the rule that it never answers
`AppExitResponse.cancel`. That contract is ADR-0021's and carries its own
trap in `outbox.md`; the new hook sits *beside* it in the same directory,
never inside it. Its test file stays as it is.

**No new field on `SyncStatus`,** and no edit to `SyncStatus.from`,
`_healthOf`, `_loudnessOf`, `_remedyOf`, `_systemicRows`, `isSettled`,
`isOnlyTheAccountFull`, `operator ==` or `hashCode`. A field would enter
value equality, and value equality is what keeps the tracker's
five-second republish from rebuilding the notes grid
(`sync-status.md` §"Nothing that moves with the clock").

**No second source of the fact.** No `ValueNotifier<bool>` on
`SyncModule`, no count taken from `SyncRepository` for this, no flag
written anywhere. One status, read live.

**Nothing under `lib/core/` imports sync,** directly or transitively. The
hook's only knowledge of sync is a `bool Function()` handed to it by
`app.dart` (`frontend/doc/slices/core/meta.yml`).

**`package:web` and `dart:js_interop` are *imported* in `*_web.dart` and
nowhere else** — not in the native half, not in `app.dart`, not in a
test. The export library's `if (dart.library.js_interop)` clause is not
an import and is the whole point of the file; it stays.

**The handler does no work.** No push, no `flushNow`, no `sendBeacon`, no
service worker, no `await`, no logging on the hot path. ADR-0037 rejected
the first three by name; the fourth cannot help a synchronous event.

**No message text.** The wording is the browser's (ADR-0037 r5).
`returnValue = ''` is the legacy trigger and is not a string to fill in.

**`SyncActivityLatch` and its one-second floor are untouched**, and so are
`deliverOnTheWayOut`, `makeBufferedEditsDurable` and the two-second
desktop exit bound.

**No new dependency.** `web: ^1.1.1` is already a direct dependency
(`pubspec.lock` 1.1.1). Do not add, upgrade or pin anything, and do not
regenerate `pubspec.lock`.

**No ADR claim is edited.** In ADR-0037 only `built_note` and a new dated
revision entry; `status` and `built` stay as they are. No other ADR
changes — ADR-0021 already carries its 2026-09-15 revision pointing here.

**No new toolbox row and no new kind of test run.** In particular not
`fvm flutter test --platform chrome`: a command without a row in
`doc/toolbox.md` is not shipped, and the `PreToolUse` hook refuses it.

**Never the shared stack.** The browser run uses a stack of the
executor's own on `8091` (`backend/README.md` "A stack of your own").
Rebuilding `:8080` replaces every worktree's.

**The predicate is not widened to pending attachment bytes.** The outbox
holds no row for a picture, so a blob queued behind a delivered note is
outside what one status can see. It is documented in `outbox.md`, not
worked around with a second read.

**No router, no `go_router`.** ADR-0009 stands; `beforeunload` is a
document-level event and needs nothing from routing.

---

## Definition of done

### Mechanical

```sh
cd frontend && fvm dart format .                 # nothing left to reformat
cd frontend && fvm flutter analyze               # no issues
cd frontend && fvm flutter test                  # all green
cd frontend && fvm flutter build web             # compiles the web half
cairn arch check                                 # no findings
```

Each of the three below is clean on this branch today, so anything it
prints is this change's.

```sh
# the web half reaches no other build
cd frontend && grep -rn "^import 'package:web\|^import 'dart:js_interop" \
    lib --include="*.dart" | grep -v "_web\.dart:"       # returns nothing

# core still imports nothing of sync's
cd frontend && grep -rn "^import '.*/sync/" lib/core/ --include="*.dart"
#   returns nothing  (the `/sync/` is deliberate: `.*sync` also matches
#   `dart:async`, and every second file in core imports it)

# the listener exists in one file
cd frontend && grep -rn "addEventListener\|removeEventListener" \
    lib --include="*.dart"
#   exactly two lines, both in
#   lib/core/lifecycle/hold_the_closing_tab_web.dart
```

All three are about code, not prose: a doc comment in the export library
or in `outbox.md` may name `beforeunload` or `SyncStatus` freely, which is
why neither word is what these lines match on.

### By hand, in a browser

The only check that sees the dialog. Against a stack of the executor's own,
never `:8080`:

```sh
cd backend && BACKEND_PORT=8091 docker compose -p keepclone-f091 up --build -d
cd frontend && fvm flutter run -d chrome --web-browser-flag=--disable-web-security
# enrol against http://localhost:8091
```

The browser flag is required until F092 serves the build at the backend's
root (`doc/toolbox.md`, the `run -d chrome` row); `CHROME_EXECUTABLE`
picks the browser. Type in a note first — `beforeunload` does not fire
before the page has sticky activation, and a tab closed without ever
interacting will look like a failure that is not one.

What the run has to settle:

1. With an edit queued and the server unreachable, **closing** the tab
   puts the browser's confirmation up, and so does **reloading** it. Take
   the server away *from the browser* — its dev tools' own offline mode —
   rather than from the machine: the enrolment and the origin then
   survive the check, and the only compose lines run are the two the
   toolbox row ships.
2. With the server back and the indicator settled, neither does.
3. Staying, waiting for the loop to deliver, then closing: no dialog.
4. A confirmed reload comes back with the edit still queued and delivers
   it once the server returns — leaving loses nothing, which is what makes
   the block honest rather than load-bearing.
5. Whether the five-second loop actually runs while the dialog is showing.
   ADR-0037 r5 says the loop delivers while the user waits; a modal
   `beforeunload` dialog may block the main thread. Whichever it is,
   `outbox.md` says that and not the other.

Take it down afterwards:

```sh
cd backend && docker compose -p keepclone-f091 down -v
```

---

## Risks

**`.toJS` is not idempotent, and the failure is silent.** The SDK says
"calling this on the same Function again will always result in a new
JavaScript function", so a listener added and removed through two separate
`.toJS` calls is never removed: it survives the widget, keeps a reference
to it, and goes on answering. Claim to prove: after the widget is gone, no
handler remains. This is the task's one genuine surprise, and it earns a
`trap:` block on `outbox.md` beside the lifecycle trap already there.

**`beforeunload` needs sticky activation.** A by-hand run that opens the
app and closes it without touching anything sees no dialog and is not a
bug. Step 8 interacts first.

**A pending attachment upload with an empty outbox is invisible to the
predicate.** `OutboxHold` holds nothing for a picture, so bytes queued
behind a note the server already has do not hold the tab. Accepted; it is
named in `outbox.md` beside the mobile-browser case, because a limit the
docs do not state is one somebody rediscovers as a bug.

**The latched activity lags by up to a second.** A tab closed immediately
after a push finishes can still be asked. Harmless — the answer is "yes,
wait" — but worth a sentence so it is not read as a defect.

**`SyncModule.dispose()` disposes the status notifier during
`App.dispose`.** The closure only reads `.value`, which a disposed
`ValueNotifier` still answers, and the web half removes its listener in
`dispose`. If the run shows otherwise, the fix is the widget guarding its
own teardown — never a flag mirroring the status.

**A release web build logs nothing a browser console can show**
(`frontend/README.md`): the by-hand run is a debug run, or the evidence is
what the browser itself shows.

**`F090` is in `review`, not `done`.** Its code is on this branch and is
what this plan builds on: the conditional-import shape, `package:web` as a
direct dependency, and a browser that runs the app at all. If review sends
`F090` back, re-read `platform_storage.dart` before copying its shape —
nothing else here depends on it.
