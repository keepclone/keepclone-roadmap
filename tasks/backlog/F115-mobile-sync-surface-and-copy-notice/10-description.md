# Re-plumb the sync surface in mobile/, and give the copy notice a screen

# Abstract

`mobile/` says nothing about sync: no status, no held or quarantined
rows, nothing feeding the core lifecycle or running the timer it asks
for — and the copy a returning device keeps after the ninety-day horizon
has never had a screen on any shell.

# Context

Unit 9 of `F100`. Works against `F110`'s interface and the surface `F109`
builds; does not touch `api.rs`. Runs beside `F111`, `F112`, `F113` and
`F116`.

`ADR-0032` settles what the app says about sync: one status on two axes,
behind every surface. The Dart side classified it itself; after `F109`
the core answers a typed `Status` — activity, health, loudness,
severity, remedy, the counts and the facts — and the shell only
switches on it.

`F109` is built, so the vocabulary this unit draws against is settled
rather than expected (`core/doc/architecture/application-api.md`):

```yaml
Schedule:   next_pass_at, next_transfer_at, next_status_change_at —
            absolute millis, or None. The core owns the rule, the shell
            owns the timer and asks Schedule when to be asked again
Lifecycle:  a Command, not a port. Lifecycle{Foreground|Background|
            GoingAway}: Foreground makes a pass due, Background stops
            the schedule and seals and sends, GoingAway seals and sends
            and leaves the schedule alone
rows:       HeldRow and QuarantinedRow, each id, kind, reason and
            error_type and no payload; RetryHeld{record_id} -> Done or
            NoHeldRow, and can_retry is true only for a row the server
            refused for good
notices:    NoticeRaised{note_id, copy_id, cause} as an event, Notices
            to list what is unacknowledged, AcknowledgeNotice(id)
```

**Connectivity is fed nowhere** — the question this task carried is
answered, and the answer is no. `Status.is_offline` is derived from the
pass, which is the only source that cannot lie: a device on wifi with no
route to a private server is connected and unreachable. A shell that
knows the network came back asks for a pass, which is what "sync now"
already is.

**The copy notice is the one surface nothing has ever drawn.** `F101` and
`F098` left it: a device that comes back after the ninety-day horizon
keeps its unsynced note edits as a copy and raises a notice, and no shell
renders it. `ADR-0027`'s fork review is the nearest thing that exists
(`frontend/lib/notes/presentation/conflict_review/`), and it is the
fallback shape this unit starts from.

## What this unit draws

```yaml
the indicator:   sync_status_icon.dart, sync_status_text.dart — the two
                 axes, how loud each cell is, and the activity floor
                 (frontend/doc/architecture/sync-status.md)
the sync screen: sync_screen.dart — last successful pass, what failed
the held rows:   the outbox gate's three reasons (ADR-0028 —
                 FrozenByQuarantine, RejectedPermanently,
                 NeedsANewerWriter) and the quarantine (ADR-0024), each
                 with what it is waiting for and, where can_retry says
                 so, a RetryHeld. F046 is the screen this replaces;
                 record_attention_text.dart is its wording
the banners:     systemic_hold_banner.dart (a full account, ADR-0035),
                 update_required_banner.dart (the API floor, ADR-0029)
the copy notice: the notice itself, and the screen that reviews a copy —
                 both sides shown, and the three outcomes
                 (frontend/doc/architecture/conflict-review.md,
                 note_copy_text.dart)
the lifecycle:   the observer that sends Lifecycle{Foreground},
                 {Background} and {GoingAway} as the app moves, and the
                 timer the shell runs on the three timestamps Schedule
                 answers with — F109 owns the rule, a shell owns the
                 timer. frontend/lib/core/lifecycle/ is the reference;
                 hold_the_closing_tab_web.dart does not come to a phone
```

## Open questions

- **What the copy notice says and where it appears.** A horizon copy is
  not a fork: nobody edited the same note in two places at once, the
  device was simply away too long. Keep has no counterpart, so the
  wording and the placement are the maintainer's call. The fork review's
  three outcomes are the fallback and may be wrong for this case.
- What the sync indicator looks like once forks are rare (`F100`'s open
  question). `ADR-0032`'s cells were designed when a fork was common.
- Whether the held-rows screen is reachable from the indicator or only
  from settings.

# Goal

A person can see whether their notes are getting through, what is stuck
and why, act on it, and understand a copy the app kept for them — and the
app syncs on the way out without being asked.

# Acceptance Criteria

- `F109`'s typed `Status` drives every surface that mentions sync;
  nothing in Dart classifies a failure or derives a remedy.
- The held and quarantined rows are listed with their reason and what
  each is waiting for, and `RetryHeld` from the screen clears a row that
  succeeds — offered only where `can_retry` says it would do something.
- The two banners appear on the states they belong to: a full account
  (`ADR-0035`) and a server below the API floor (`ADR-0029`).
- **A horizon copy raises a notice the person can open, the screen shows
  both the kept copy and what the account has, and every outcome it
  offers is a core command.** This is the first time the notice is
  rendered anywhere.
- A Flutter observer sends `Lifecycle{Foreground}`, `{Background}` and
  `{GoingAway}` as the app moves, and the shell's timer runs on
  `Schedule`'s three timestamps rather than on a period of its own; a
  test drives both against the fake, including the seal on the way out.
- Widget tests cover each surface against the hand-written fake, with no
  core library present.
- Checked by hand against a stack of the branch: a pass that fails, a row
  that is held, and a copy raised, each showing what it should.
- `cd mobile && fvm flutter analyze` clean, `fvm flutter test` green,
  `cairn arch check` clean.
- `mobile/doc/` describes the sync slice; nothing under `frontend/` is
  edited.

# Evidence

- `ADR-0032`, `ADR-0028`, `ADR-0024`, `ADR-0027`, `ADR-0029`, `ADR-0035`
- `core/doc/architecture/application-api.md` — `Schedule`, `Lifecycle`,
  `Status`, the held and quarantined rows, and the notices, as `F109`
  built them
- `F109`'s `50-result.md` — the surface this unit draws against
- `F101`'s and `F098`'s results — the copy notice nobody renders
- `frontend/doc/architecture/sync-status.md`, `outbox-gate.md`,
  `conflict-review.md`; `frontend/lib/sync/presentation/`,
  `frontend/lib/notes/presentation/conflict_review/`,
  `frontend/lib/core/lifecycle/`
- `F046`, `F001`, `F012` — the shipped Dart surfaces this replaces
