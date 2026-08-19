# Say what sync is doing, and whether it can

# Abstract

A checkmark shown while a sync is running is false information, and offline
looks the same as sending

# Context

`F001` built one enum — `synced | waiting | attention`
(`frontend/lib/sync/domain/sync_status.dart:9-28`) — and argued
deliberately that "syncing now" is absent and that offline is quiet. Both
are being reopened, on evidence from use.

**The checkmark lies.** `cloud_done_outlined` is shown for the whole time
an attempt is running, because the model has no way to say an attempt is
running. A user who edits a note and looks up sees a state that claims a
delivery that has not happened. That is the reverse of what the icon is
for.

**Offline and sending are the same glyph.** `waiting` is reached from
`pendingChanges > 0` *or* `lastAttemptUnreachable`
(`sync_status.dart:231-249`) and renders as `cloud_upload_outlined` in
`onSurfaceVariant` either way (`sync_status_icon.dart:57-70`). "Your edits
are on their way" and "this device cannot reach its server" are not the
same news.

**The one enum is carrying two independent questions.** *What is it doing*
— idle, downloading, uploading — and *can it* — fine, blocked for now,
blocked for good. Every sentence the app wants to say is a cell in that
grid, which is why no amount of adding values to `SyncState` produces
them: the axes multiply, they do not concatenate.

**Tapping the icon does not answer "why".** It opens the account screen
(`notes_list_screen.dart:169`), and `RecordsNeedingAttentionScreen` is one
tile deeper and lists *records*. With the server unreachable and nothing
held, that screen says "Nothing is held. Everything this device has typed
has reached the server." — which is true about the outbox and useless
about the question that was asked.

`B018` is the precondition: until the transport is bounded, the fact that
the server is unreachable arrives more than two minutes late, and every
sentence built on it is a lie told confidently.

# Goal

The icon says what sync is doing and whether it can do it, and tapping it
says why not and what that costs the user — in both directions, outbound
and inbound.

# Acceptance Criteria

- `SyncStatus` carries **activity** (`idle | downloading | uploading`) and
  **health** (`healthy | blocked | broken`) as separate values, and the
  single `SyncState` enum is gone from the model rather than kept beside
  them.
- The engine publishes which half of `flush` it is in
  (`sync_engine.dart:100-128`) and the tracker folds it in; nothing else
  in the sync stack learns about presentation.
- Downloading and uploading are **shown as soon as they start**, with a
  minimum visible duration of one second, so an edit always produces a
  visible short sync that settles into "everything is synced". No
  delay-before-showing: the ritual is the point.
- **An attempt with no work to do shows nothing.** Uploading appears only
  when the push has rows to send, downloading only once a pull has
  actually received records. The five-second loop polling an idle server
  leaves the icon settled.
- Offline has a glyph of its own and stays **grey while it is recent**. It
  escalates on time alone, not on user action.
- A state that a retry cannot fix is red, and one that a retry may fix is
  never red before its escalation window.
- Tapping the icon opens a screen that states, in the user's terms: what
  is happening, why it cannot happen if it cannot, **when the next attempt
  is** (a live countdown), and the impact in both directions — how many
  changes have not gone out, and since when this device may not be seeing
  other devices' changes.
- Both impact sentences are correct when the other is empty: "3 notes not
  yet uploaded, and no download possible" and "nothing waiting to go out,
  but this device may not be showing the latest" are both reachable.
- A record-level list stays reachable for held and quarantined records —
  today's `RecordsNeedingAttentionScreen` content is kept, not replaced.
- `SyncSeverity` keeps its meaning: what a hold costs the account is the
  owning domain's answer (`ADR-0024` §6, `ADR-0028` §6), and it decides
  red-versus-amber within a broken state rather than being replaced by the
  new axes.
- The app bar icon does not rebuild once a second. A live countdown
  belongs to the screen that shows it.
- Colour is never the only carrier: every state's sentence is on the
  tooltip and the semantics label, as `F001` established.
- The model is recorded as an ADR, and
  `frontend/doc/architecture/sync-status.md` and the doc comment on
  `SyncState` are corrected in the same pass — both currently state the
  opposite.

# Evidence

- Maintainer, 2026-08-19, on the current icon: "it shows a checkmark in a
  cloud even though things are not synced — which indicates a false
  information."
- The vocabulary asked for, verbatim: "Everything synced", "Currently
  downloading new data from server", "Currently uploading data to server",
  "Sync currently not possible (tap to see why and e.g. retrying in
  5s… or a hint like 'You have no internet connection')", "Sync
  permanently not possible (tap why)".
- On what the detail surface owes the user: "as a user I want to
  understand *why* and *what is the impact* (e.g. '3 notes not yet
  uploaded; no download possible' or 'nothing in outbox, but no pull
  possible hence might not show latest data from server')."
- `frontend/lib/sync/domain/sync_status.dart:9-28` — "Three, not six […]
  'Syncing now' is deliberately absent".
- `frontend/doc/architecture/sync-status.md:63-69` — offline is quiet, and
  escalates only at 24 hours.
- `frontend/lib/sync/domain/sync_engine.dart:100-128` — `flush` is
  `_pullAll` then `_pushQueued`, so the two activities already exist as
  phases and are simply never published.
- `frontend/lib/sync/domain/sync_scheduler.dart:31,150` — a fixed
  five-second `Timer.periodic`, so "the next attempt" is a known instant
  and needs no backoff model to be named.
- `frontend/lib/sync/presentation/records_needing_attention_screen.dart:52-71`
  — the empty state answers a question about the outbox, not about
  reachability.

# Findings

**The health axis is nearly free.** `SyncRemedy` already separates "try
again" from "update the app" and "report"
(`sync_status.dart:31-53`), which is the same cut as blocked-versus-broken.
The genuinely new facts are the activity phase and the next-attempt
instant.

**Loudness is a third thing, derived from health, severity and time.**

```
healthy                                  -> grey
blocked, recent                          -> grey   (offline is normal here)
blocked, past the first window           -> amber
blocked, past the second window          -> red
broken, severity local (a note, a label) -> amber
broken, severity systemic (settings, devices, or an unknown kind) -> red
```

That keeps `ADR-0024` §6 and `ADR-0028` §6 intact — severity stays the
owning domain's answer about cost — while the new axes answer the
questions severity was never asked.

**The activity states are invisible on a healthy LAN.** A whole flush
against a nearby server finishes well under a second, against a
five-second loop. Their value is at first sync and on a bad connection,
which is exactly when the checkmark is least trustworthy — so a minimum
visible duration is not polish, it is what makes the state observable at
all.

**Inbound impact has no fact of its own yet.** `lastSuccessfulSync` is
written only on a completed flush (`sync_status_tracker.dart:126-149`),
and a flush is pull-then-push, so "when did this device last hear from the
server" is already that value. No new persistence is needed; the sentence
is new, the fact is not.

# Decisions

Settled with the maintainer on 2026-08-19.

- **Two axes, not more states.** Activity and health are orthogonal and
  are modelled that way.
- **Offline is grey, not amber.** Being offline is normal in an
  offline-first app, and an amber that is usually correct trains people to
  ignore amber. It escalates on time, which is what distinguishes "on the
  train" from "the server address moved last week".
- **The escalation windows are 24 hours to amber and 7 days to red.** The
  first reuses `staleAfter`, which `F001` already argued for; the second
  is new. A week unreachable is not a connection that will come back on
  its own, so it reads as loudly as a state a retry cannot fix.
- **Activity shows immediately, for at least one second, gently
  animated.** A delay-before-showing was rejected: seeing a short sync
  after every edit is what builds trust that the app is doing its job. The
  floor and the animation are what make a sub-second flush observable at
  all.
- **An idle poll is not activity.** Publishing every attempt's phases
  would strobe the icon for a second in every five, forever, and the
  settled state is worth more than that literalism. The phases are
  published when they have work: rows to push, records actually pulled.
- **The detail surface is a page, not a bottom sheet** — and it is
  today's `RecordsNeedingAttentionScreen` grown into a sync screen rather
  than a second surface beside it. A page survives raised font scale, has
  room for content that will grow, is neutral on desktop and web where a
  modal bottom sheet is a phone idiom worn in the wrong place, and handles
  content that changes underneath the reader. The glance-level answer is
  already free on the tooltip and the semantics label, so the tapped
  surface is the detail surface and should be optimised for detail.
- **The icon's target moves** from the account screen to that page; the
  account screen keeps a tile pointing at it, as it does today for held
  records.
- **The countdown lives on that page**, never in the app bar.
- **The model gets an ADR.** How loud the app is about sync has now been
  argued twice from scratch; the second time is what an ADR is for.
