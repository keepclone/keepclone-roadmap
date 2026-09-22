# Plan — F115

Prepared without the maintainer. Every fork below is **closed with a
default**; none is left for the executor. The defaults are marked open
to veto, and a veto on D1, D2 or D5 moves an acceptance criterion.

---

## Open to veto

| # | Choice | Default | Why |
|---|---|---|---|
| D1 | What the copy notice says, and where | A `MaterialBanner` in the sliver `F112` reserved above the list: *"This device was away too long to merge an edit, so it was kept as a separate copy."* Actions **Review** and **Not now**. *Not now* hides it for this run and acknowledges nothing, so `Command.Start` re-announces it next launch | The copy is already a real note ranked above every other, so after `F112` the list silently shows a duplicate. The banner explains the duplicate where it appears, and a dismissal that wrote to the core would destroy the only record of it |
| D2 | How many outcomes the review offers | **Two**: *Keep both* (`AcknowledgeNotice`) and *Delete the copy* (`Trash(copy_id)` then `AcknowledgeNotice`). Not `ADR-0027`'s three | The third, "keep mine", writes the copy's content onto the original record, and no core command does that. Trashing the original instead would throw away the shared history and every other device's edits. `Trash` and not `DeleteForever`: `ADR-0013`'s window is the undo |
| D3 | What `ADR-0032`'s cells look like now forks are rare (`F100`'s open question) | **Unchanged.** Implement the §4 table as written | Neither axis ever asked about forks — a horizon copy is a notice, not a health state. The core's `status.rs` already derives every cell, so a different table is a core change, and nothing says the table is wrong |
| D4 | Is the set-aside list reached from the indicator or from settings | **From the indicator only.** It is the sync screen's last section; the drawer's *Settings* tile stays `F121`'s and gets no sync row | `ADR-0032` §6 decided exactly this, and the same facts on two pages refreshed on two schedules is the defect §2 exists to prevent |
| D5 | Where the timer and the observer live | One `SyncRunning` widget in the new slice, wrapped around the whole `Phase.open` subtree in `main.dart`. It owns the timer, the observer and one `SyncPresence` | It has to keep running while the editor or the account screen is pushed over the list, and it has to stop when the phase leaves `open`. Both are true of the root and of nothing lower |
| D6 | How the surfaces reach the status | `InheritedNotifier<SyncPresence>` from `SyncRunning`; `SyncStatusAction` and `SyncBanners` are `const` widgets that read it | `mobile/CLAUDE.md` names `provider`, which is not a dependency yet. `InheritedNotifier` is the same pattern from the framework and costs nothing. It also keeps `NotesListScreen`'s constructor unchanged |
| D7 | Cubit or `ChangeNotifier` | `ChangeNotifier`, matching `OpenNotesView`. No `flutter_bloc` | No new dependency, and this tree already made that call for the list. Either way the holder carries no rule |
| D8 | `AppLifecycleState` mapping | `resumed → Foreground`, `hidden → Background`, `detached → GoingAway`; `inactive` and `paused` send nothing | Android delivers `inactive` for a notification shade pull, which is not leaving. `paused` follows `hidden`, so acting on both would send `Background` twice. `frontend`'s `on_leaving_foreground.dart` chose `hidden` for the same reason |
| D9 | The bootstrap outcome `F111` deferred | Nothing special. `Reply.Opened{bootstrap}` is already folded into `Status`, so the indicator says it | Two surfaces reporting one pass is §2's defect again |
| D10 | The sync screen's storage bar | **Not drawn.** `account_state == Full`, its explanation and `notes_waiting_for_room` only | No Reply carries the account's bytes. Adding one is a core task, not this one |

---

## Boundaries

Named files and symbols that must not move:

- **`mobile/lib/core/**` is not edited.** `core_sync.dart` already
  carries every message this unit sends. If a surface seems to need a
  new one, that is a finding for the lead and a core task of its own
  (`B041`'s serial queue) — not a line added here.
- **`core/`, `core/bindings/flutter/src/api.rs`, the generated halves in
  `mobile/packages/keepclone_core/`, `core/crates/keepclone-core/
  fixtures/golden-path.json` and `mobile/test/support/golden_path.dart`
  are not touched.** This unit adds no message, so none of them moves.
- **`mobile/test/support/fake_core_client.dart` is not edited.** Its
  `answering:` callback already answers any `Command`; a test writes its
  own closure.
- **`frontend/` is read-only.** Read it for how something was worded;
  import nothing, edit nothing.
- **`mobile/tool/measure/` belongs to the `core` slice.** Not this
  task's.
- **Nothing in Dart derives a health, a loudness, a severity or a
  remedy, and nothing latches an activity.** `Status` carries the
  answers; the shell switches. The one-second floor is the core's
  (`application-api.md`, "the activity is reported after the pass").
- **`SystemicHoldBanner` reads `status.systemicRemedy` and never
  `status.remedy` or the whole-status sentence** — the trap
  `frontend/doc/architecture/sync-status.md` records.
- **No `Timer.periodic` anywhere in the slice.** The schedule is three
  absolute instants; one `Timer` is armed at the earliest of them and
  re-armed after every action.
- **No countdown value on `SyncPresence`.** `ADR-0032` §7: a field that
  moves with the clock rebuilds every surface on somebody else's timer.
  The sync screen ticks its own second.
- **Do not send a lifecycle event outside `Phase.open`.** `SyncRunning`
  disposes when the phase leaves `open` (sign-out); it cancels its timer
  and sends nothing, because the account is closed and the command would
  be refused.
- **In `notes_list_screen.dart`, change only the two slots `F112`
  reserved.** The `AppBar` action list and the first sliver of
  `_NotesScrollView`. The view's pause/resume discipline, the masonry,
  the metrics cache and `_sentenceFor` stay exactly as they are.
- **Nothing the core answered is rendered.** A `Failure` becomes a
  sentence written in this slice, as `F112` and `F111` already do.

---

## Definition of done

Mechanical, and each line narrow enough that only this change moves it.
Establish the baseline before the first edit.

```sh
cd mobile && fvm dart format .          # rewrites nothing on a second run
cd mobile && fvm flutter analyze        # no issues
cd mobile && fvm flutter test           # all green, no core library present
cairn arch check                        # clean: the new slice and its edges

# the one file that may name the generated package, still one
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l      # 1

# both slots F112 reserved are filled — its two placeholder comments go
# with them. (The third SizedBox.shrink in that file is _MasonrySection's
# empty case and stays.)
grep -n "slot \`F115\` fills" mobile/lib/notes/list/notes_list_screen.dart
                                        # returns nothing

# the schedule, never a period
grep -rn "Timer.periodic" mobile/lib/sync/                # returns nothing

# the axes are switched on inside the sync slice and nowhere else.
# They are plain Dart enums in the generated half — Health.healthy,
# Loudness.calm, Remedy.syncNow, Severity.systemic, Activity.idle.
grep -rnE "\b(Health|Loudness|Severity|Remedy|Activity)\." \
  mobile/lib --include=*.dart | grep -v "^mobile/lib/sync/"
                                        # returns nothing

# the app does run a pass now
grep -rn "syncPass()" mobile/lib/sync/                    # returns matches
```

`cargo test` and `fvm flutter test tool/measure` are **not** in this
gate: this task changes nothing under `core/` or `mobile/lib/core/`, and
the skill's rule is that a gate names only what the task's scope can
affect.

By hand, against a stack of the branch (`doc/toolbox.md`'s rows for the
running stack and the second device):

| # | What must be shown |
|---|---|
| 1 | With the app open and untouched, a pass runs and repeats — not once at launch and then never |
| 2 | A second device's edit lands live in an open editor, with no tap. This re-runs `F113`'s device check 4, which `B041` left unrun |
| 3 | The stack stopped: the indicator moves off healthy and the sync screen says why; the stack back: it clears without a restart |
| 4 | Sending the app to the background and returning it seals and sends, then resumes the schedule |

The emulator runs as the second device against `http://10.0.2.2:8080`;
a physical phone reaches the same stack through
`adb reverse tcp:8080 tcp:8080`.

A held row and a horizon copy are **not** on this list: neither can be
produced on a device without moving a clock ninety days or making a
server refuse a row for good. They are proven by widget test.

---

## Analysis

What exists at `5acb828` plus `F112`:

```text
mobile/lib/core/core_sync.dart     every message this unit needs, typed
                                   and called by nothing
mobile/lib/main.dart               PhaseRoute; Phase.open -> _open() ->
                                   NotesListScreen. The event listener
                                   goes on before Command.start
notes_list_screen.dart             AppBar actions ends in
                                   `const SizedBox.shrink()`, commented
                                   "the slot F115 fills"; _NotesScrollView's
                                   first sliver is the same, for the banner
mobile/doc/slices/                 app, auth, core, editor, list. No sync
mobile/lib/sync/                   does not exist
```

Two facts the code makes plain and the description repeats: nothing in
`mobile/lib` ever sends `SyncPass`, and the copy a horizon fork keeps is
an ordinary note ranked above every other, so `F112`'s list already
shows it unexplained.

One seam trap. `main.dart` listens to `core.events` *before*
`Command.start`, and `Start` is what re-announces `StatusChanged` and
every unacknowledged `NoticeRaised`. A surface that only exists once the
phase is `open` has already missed both. So `SyncPresence` **reads**
`status()` and `notices()` on mount and treats the stream as a refresh
signal, not as the source. `StatusChanged` carries no payload anyway.

---

## Implementation strategy

One new slice, `mobile/lib/sync/`, reached from `app` through one port
and from `list` through two. The presentation is a much smaller port of
`frontend/lib/sync/presentation/`: the wording survives, the
classification does not — it is already Rust.

```text
main.dart
  Phase.open -> SyncRunning(core:, builder: (_) => NotesListScreen(...))
                  ├─ WidgetsBindingObserver  -> Command.lifecycle(...)
                  ├─ one Timer armed on Schedule's earliest instant
                  └─ InheritedNotifier<SyncPresence>
                       ├─ Status          (read on mount, on StatusChanged,
                       │                   after every pass, and at
                       │                   next_status_change_at)
                       └─ List<Notice>    (read on mount, on NoticeRaised)

NotesListScreen   AppBar action  -> const SyncStatusAction()
                  first sliver   -> const SyncBanners()
```

**The clock.** `SyncClock` holds one `Timer` and no period. After every
action — mount, a pass, a transfer, a lifecycle event, a `StatusChanged`
— it re-reads `Schedule` and arms one timer at the earliest non-null of
the three instants. `next_pass_at` fires `syncPass()`,
`next_transfer_at` fires `transferPass()`, `next_status_change_at` fires
a `status()` re-read and no pass. An instant already past fires once,
immediately, and must not spin. All three null arms nothing. The timer
factory and "now" are constructor parameters so a test moves time.

**Lifecycle.** The observer maps `AppLifecycleState` per D8 and sends
`Command.lifecycle`. `Foreground` is followed by a pass and a re-arm;
`Background` cancels the timer and arms nothing; `GoingAway` cancels and
sends nothing after. Android may never deliver `detached` on a swipe
kill — `Background` has already sealed and sent by then, which is the
point of doing the work there.

**The wording lives in two files, not one.** `sync_words.dart` for the
status sentences and the set-aside rows (`sync_status_text.dart` +
`record_attention_text.dart`); `copy_words.dart` for the notice and the
review (`note_copy_text.dart`). The frontend kept them apart because the
copy's cause is about note content, which a set-aside row cannot name;
keep the split.

**The review screen reads two notes itself.** `Command.Note` is asked of
an *open* note (`editor.rs::read_note`), so the screen opens both,
reads both, and closes both on dispose — the discipline the editor
already keeps. If the original answers `NoSuchNote` (trashed or purged
elsewhere), the screen shows the copy alone and offers only *Keep both*.
It renders each side as **read-only plain text** joined from
`Note.lines`' spans, inside this slice: reaching into
`mobile/lib/notes/editor/` for the real renderer would buy a second edge
and a live text field on a screen that must not be typed in.

Shapes rejected on the way:

- *A `SyncStatusAction` that owns its own status* — two surfaces reading
  the core on two schedules, which is `ADR-0032` §2 one layer up.
- *A periodic timer with the schedule as a hint* — it would drift from
  the core's rule and re-create exactly what `F109` removed.
- *A bottom sheet for the detail surface* — `ADR-0032` rejected it by
  name.
- *`provider` and `flutter_bloc`* — two dependencies to do what an
  `InheritedNotifier` and a `ChangeNotifier` already do here.
- *Reusing `F112`'s `OpenNotesView` to spot the copy in the list* — a
  card carries no `forkedFrom`, and cross-referencing ids into the
  masonry would put a rule in the list.

---

## Files to modify

New, `mobile/lib/sync/`:

| File | Why |
|---|---|
| `sync_running.dart` | the one port `app` reaches: owns the clock, the observer and the presence, and publishes the presence downward |
| `sync_clock.dart` | the timer over `Schedule`'s three instants, and the `AppLifecycleState` mapping |
| `sync_presence.dart` | `ChangeNotifier` holding the `Status` and the unacknowledged notices. Holds no rule |
| `sync_words.dart` | the status sentences and the set-aside reasons. Pure functions, no widgets |
| `copy_words.dart` | the notice's and the review's wording |
| `sync_screen.dart` | `ADR-0032` §6's page: the headline, the impact in both directions, the countdown, *Sync now*, and the set-aside rows as its last section |
| `copy_review_screen.dart` | both sides, side by side above 600 px and stacked below, and D2's two outcomes |
| `widgets/sync_status_action.dart` | the `AppBar` action — a port for `list` |
| `widgets/sync_banners.dart` | the three banners stacked — the other port for `list` |
| `widgets/systemic_hold_banner.dart`, `widgets/update_required_banner.dart`, `widgets/copy_notice_banner.dart`, `widgets/set_aside_card.dart` | behind those two ports |

New tests mirror them under `mobile/test/sync/`.

Changed:

| File | Change |
|---|---|
| `mobile/lib/main.dart` | `_open()` wraps `NotesListScreen` in `SyncRunning` |
| `mobile/lib/notes/list/notes_list_screen.dart` | the two reserved `SizedBox.shrink()`s become `const SyncStatusAction()` and `const SyncBanners()`. Nothing else |
| `mobile/doc/slices/sync/{meta.yml,sync.md}` | new slice: owns `mobile/lib/sync/**`, `mobile/test/sync/**`; one edge, to `core` via `mobile/lib/core/**` |
| `mobile/doc/slices/app/meta.yml` | an edge to `sync` via `sync_running.dart` |
| `mobile/doc/slices/list/meta.yml` | an edge to `sync` via the two widget ports |
| `mobile/doc/slices/README.md` | the table gains a row |
| `mobile/doc/architecture/sync.md` | new page: the clock, the lifecycle mapping, what the core answers and what it does not, and the traps below |
| `mobile/doc/architecture.md` | the index gains a row |

Traps to write on that page, in
`doc/architecture/traps/schema.yml`'s format:

1. **Health is rendered before activity.** A pass that pulled a page and
   then failed says it cannot reach the server, not that it is
   downloading.
2. **The systemic banner reads `systemicRemedy` alone.** The
   whole-status remedy answers a different question and makes the banner
   contradict the icon.
3. **`Command.Start`'s replay is gone before a `Phase.open` surface
   exists.** Read the status and the notices on mount; the stream is a
   refresh signal.
4. **The schedule is three absolute instants, not a period.** Re-ask
   after every action; an instant already past fires once and must not
   spin.

---

## Checklist

**Phase 1 — the timer (the deliverable that closes the defect).**

1. `sync_clock.dart` and `sync_presence.dart`, with the timer factory
   and the clock injected.
2. `sync_running.dart`; `main.dart` wraps the open phase in it.
3. Prove, against `FakeCoreClient`: a pass runs after `Open` with
   nothing tapped; the next pass is sent at `next_pass_at` and no
   sooner; an all-null `Schedule` arms nothing; an instant already past
   fires once and does not spin; `next_status_change_at` re-reads the
   status and runs no pass; `StatusChanged` re-reads the status and runs
   no pass.
4. Prove the lifecycle: `resumed` sends `Foreground` before the pass;
   `hidden` sends `Background` and no pass follows; `detached` sends
   `GoingAway`; `inactive` sends nothing; leaving `Phase.open` cancels
   the timer and sends nothing.

**Phase 2 — the indicator and the sync screen.**

5. `sync_words.dart`; `widgets/sync_status_action.dart`; fill the
   `AppBar` slot.
6. `sync_screen.dart` with the countdown ticking on the screen, *Sync
   now*, and the set-aside section over `heldRows()`.
7. Prove: every cell of `ADR-0032` §4's table renders its glyph,
   sentence and colour; a `broken` status with `activity != idle` says
   it is broken; the colour comes from `loudness` and the badge from
   `queued`; the semantics carry the sentence and the stable name; a
   retry is offered only where `can_retry`, and a row that succeeds
   leaves the list; the countdown is on the screen and nothing rebuilds
   the list as it ticks.

**Phase 3 — the banners.**

8. `widgets/systemic_hold_banner.dart`,
   `widgets/update_required_banner.dart`, `widgets/sync_banners.dart`;
   fill the sliver slot.
9. Prove: the systemic banner appears only on broken-and-systemic and is
   worded from `systemicRemedy`; the update banner appears on
   `account_state == UpgradeRequired` and offers no retry; neither
   appears on a healthy status.

**Phase 4 — the copy notice.**

10. `copy_words.dart`, `widgets/copy_notice_banner.dart`,
    `copy_review_screen.dart`.
11. Prove: a `NoticeRaised` on the stream raises the banner without a
    reload; a notice already unacknowledged at mount raises it too;
    *Not now* hides it and sends no command; *Keep both* acknowledges
    and the banner goes; *Delete the copy* trashes the copy and then
    acknowledges, in that order; an original that answers `NoSuchNote`
    leaves only the copy and one outcome; both note sessions are closed
    when the screen is popped.

**Phase 5 — registry, docs, gate.**

12. The slice files, the two new edges, the README row.
13. `mobile/doc/architecture/sync.md` with the four traps, and the index
    row.
14. Run the done gate, then the by-hand table on a phone with a second
    device.

---

## Risks

| Risk | What would show it |
|---|---|
| The timer fires while a pass is still in flight, so passes overlap | A second `SyncPass` sent before the first answered. The clock must arm only after an action returns |
| An instant already past re-arms at zero and spins the core | A test that hands back a `Schedule` in the past and counts the passes in one second |
| Android never delivers `detached`, so `GoingAway` never fires on a real kill | Accepted: `Background` has already sealed and sent. Worth a line on the page rather than a workaround |
| The banner sliver changes the list's scroll offset when it appears or goes | Scroll down, raise a notice, and see whether the position holds |
| `next_status_change_at` is often only a second away (the activity floor), so the clock churns | Count the commands sent during one healthy pass; the floor should cost one extra `Status` read, not a loop |
| `cairn arch check` rejects the `list → sync` edge as the wrong direction | Run it in phase 5 before the widgets are finished, not after |
| The review screen holds two editor sessions open while the list's view is live, and a pass seals the notes an editor holds open | Pop the screen mid-pass and check both sessions closed and the list still draws |
