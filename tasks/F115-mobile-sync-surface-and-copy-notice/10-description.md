# Re-plumb the sync surface in mobile/, and give the copy notice a screen

# Abstract

`mobile/` says nothing about sync and — worse — **runs no sync pass at
all while the app is open**: nothing sends `Command.SyncPass` after the
one the account's `Open` does, because no shell runs the timer `F109`'s
`Schedule` asks for. There is also no status, no held or quarantined
rows, nothing feeding `Lifecycle`, and the copy a returning device keeps
after the ninety-day horizon has never had a screen on any shell.

# Context

Unit 9 of `F100`, and the one it calls next in importance. Works against
`F110`'s interface and the surface `F109` built; **does not touch
`api.rs`**. Executes from the main `F112` lands.

## The defect that makes this urgent

`grep -rn "syncPass" mobile/lib` answers nothing. The only pass the app
ever runs is the bootstrap inside `Command.Open`, so a phone left open
sends and receives nothing until it is restarted — found on a phone on
2026-09-22. `F109` built the half that answers *when*; no shell built
the half that *asks*.

## What the core already answers, and what it does not

Every message this unit needs exists in
`core/crates/keepclone-core/src/application/messages.rs` and is already
typed on the Dart side in `mobile/lib/core/core_sync.dart`. **No change
to `api.rs`, the generated halves, the golden-path fixture or
`FakeCoreClient` is needed**, so this unit does not enter `B041`'s
serial queue.

```yaml
Schedule:   next_pass_at, next_transfer_at, next_status_change_at —
            absolute Unix millis or None. The core owns the rule; the
            shell owns the timer and re-asks after every action
Lifecycle:  Command.lifecycle(Foreground|Background|GoingAway).
            Foreground makes a pass due, Background stops the schedule
            and seals and sends, GoingAway seals and sends and leaves
            the schedule alone
Status:     both ADR-0032 axes already classified — activity, health,
            loudness, severity, remedy, systemic_remedy, account_state,
            the counts and the facts. The one-second activity floor is
            the core's; next_status_change_at is when it lapses
rows:       HeldRow and QuarantinedRow, no payload on either;
            RetryHeld{record_id}; can_retry is true only for
            HoldReason.RejectedPermanently
notices:    CoreEvent.NoticeRaised{Notice}, Command.Notices,
            Command.AcknowledgeNotice{copy_id}.
            Notice = {note_id, copy_id, cause: Horizon}
```

Three things the core does **not** answer, and this unit therefore does
not draw:

```yaml
a storage figure:   ADR-0035's bytes-used are in no Reply, so the sync
                    screen draws no storage bar — only account_state ==
                    Full, its explanation, and notes_waiting_for_room
both sides at once: there is no copy-comparison reply. The copy is an
                    ordinary note under copy_id, so the review screen
                    reads the two notes itself
an adopt command:   nothing writes the copy's content onto the original
                    record, so "make the copy the note" is not offered
```

**Connectivity is fed nowhere.** `Status.is_offline` is derived from the
pass, the only source that cannot lie about a private server. A shell
that notices the network came back asks for a pass, which is what "sync
now" already is.

## The copy notice, decided

A horizon copy is not a fork: nobody edited the same note in two places
at once, the device was simply away longer than the compaction horizon.
The core already keeps it as **an ordinary note, ranked above every
other note** (`keepclone-sync/src/fork.rs::keep_as_copy`), so after
`F112` the copy already appears at the top of the list with nothing
saying what it is. That is what the notice has to explain.

`ADR-0027`'s fork review offered three outcomes. This case gets **two**,
because the third has no core command behind it. The wording, the
placement and the two outcomes are settled in `30-plan.md` under "Open
to veto", together with `F100`'s question about what `ADR-0032`'s cells
look like now that forks are rare.

# Goal

A person can see whether their notes are getting through, what is stuck
and why, act on it, and understand a copy the app kept for them — and
the app syncs while it is open, on the way to the background and on the
way out, without being asked.

# Acceptance Criteria

- **A pass runs after `Open` with nothing tapped, and the next one is
  sent at the instant `Schedule` named** — never on a period of the
  shell's own. `Timer.periodic` appears nowhere in the slice.
- A `WidgetsBindingObserver` sends `Lifecycle{Foreground}`,
  `{Background}` and `{GoingAway}` as the app moves, and no pass is sent
  while the app is not in front.
- `F109`'s typed `Status` drives every surface that mentions sync;
  nothing in Dart derives a health, a loudness, a severity or a remedy,
  and nothing latches the activity.
- The indicator renders health before activity, takes its colour from
  `loudness` alone, and opens the sync screen (`ADR-0032` §6). The
  countdown to the next pass is the screen's and is never on the status
  (§7).
- The held and quarantined rows are the sync screen's last section, each
  with its reason and what it is waiting for; `RetryHeld` is offered
  only where `can_retry` says it would do something, and a row that
  succeeds leaves the list.
- The two banners appear on the states they belong to: a systemic hold
  (`ADR-0035`, worded from `systemic_remedy` alone) and a server above
  this build's API floor (`ADR-0029`).
- **A horizon copy raises a banner the person can open; the screen shows
  the kept copy beside what the account has, and both outcomes it offers
  are core commands** — `AcknowledgeNotice`, and `Trash` on the copy
  followed by `AcknowledgeNotice`. This is the first time the notice is
  rendered anywhere.
- The status and the unacknowledged notices are read on mount as well as
  followed on the stream: `Command.Start`'s replay is already past by
  the time a `Phase.open` surface exists.
- Widget tests cover each surface against `FakeCoreClient`, with no core
  library present; the clock and the timer are injected so a test moves
  time without waiting.
- By hand on a phone against a stack of the branch: a pass that fails
  and then recovers, and a second device's edit landing live in an open
  editor (re-running `F113`'s device check 4). A held row and a horizon
  copy cannot be produced on a device without moving a clock ninety
  days, so they are proven by widget test and not by hand.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` describes the sync slice and the traps under it; nothing
  under `frontend/`, `core/` or `mobile/lib/core/` is edited.

# Evidence

- `ADR-0032` §4-§7 (the cell table, the floor, the page, the countdown),
  `ADR-0028`, `ADR-0024` §9, `ADR-0027` (2026-09-16 revision),
  `ADR-0029`, `ADR-0035`
- `core/doc/architecture/application-api.md` — `Schedule`, `Lifecycle`,
  `Status`, the rows and the notices, and the trap "the activity is
  reported after the pass, not during it"
- `mobile/lib/core/core_sync.dart` — the whole typed surface, already
  written and called by nothing
- `keepclone-sync/src/fork.rs::keep_as_copy` — the copy is a note,
  ranked above every other
- `F109`'s, `F101`'s and `F098`'s results; `F111`'s deferral of the
  bootstrap outcome to this unit
- `frontend/lib/sync/presentation/`,
  `frontend/lib/notes/presentation/conflict_review/`,
  `frontend/lib/core/lifecycle/`,
  `frontend/doc/architecture/sync-status.md`, `outbox-gate.md`,
  `conflict-review.md` — the shipped Dart surfaces this replaces, as a
  read-only reference
- `F046`, `F001`, `F012` — the screens those surfaces came from
