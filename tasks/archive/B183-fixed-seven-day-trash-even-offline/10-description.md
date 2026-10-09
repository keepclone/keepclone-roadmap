# Keep notes in the trash for a fixed seven days, and empty it even offline

# Abstract

How long the trash keeps a note is an account setting (7, 14 or 30
days), and a device that has not yet received a change to it, or cannot
read that change, empties the trash on the old value, so after a
lengthening it deletes for good notes the account still keeps. Decided
2026-09-29: the time becomes a fixed 7 days, as in Keep, so no two
devices can disagree, and each device deletes a note from itself once
its 7 days are up, online or not. A restore made elsewhere in the
meantime is saved by B182, which this waits on.

# Context

Found in `F126`'s preparation, 2026-09-27 (its plan, Risks, second:
"A window this device has not caught up with").

```yaml
the window:     the settings record's trash_window_days, read by
                Settings::trash_window_days; the view's cutoff and,
                with F126, the sweep's (account/notes.rs
                trash_window_start on F126's branch)
the quarantine: ADR-0024 - a row this device cannot apply (a build that
                predates the record's shape, a key not yet fetched) is
                held, retried at each Sync pass's first step
                (pass.rs first_step -> retry_quarantine), and frozen
                outbound; the row applied before it stays what the
                device reads
the acceptance: ADR-0013, 2026-08-13 revision - "Two devices can
                disagree about it while it propagates ... the
                disagreement ends at the next pull"
```

With the settings record quarantined, the next pull does not end the
disagreement: the old window holds until an update lets the device
apply the row. Which direction costs something:

```yaml
account lengthened the window (7 -> 30), this device holds the row:
  it sweeps at 7 days notes every other device keeps until 30 - a
  purge, so they are gone from the account, with no copy
account shortened it (30 -> 7):
  it shows notes the others have swept, until their tombstones arrive;
  nothing is lost
```

Before `F126` the old window only decided what this device's Trash view
showed. With the sweep it decides what the account loses, and a newer
build writing the settings record in a shape an older one cannot apply
is exactly the case the quarantine exists for.

**Against Keep.** Keep's trash is emptied by the service on one clock;
a phone running an old Keep never empties anyone's trash early.

## Open questions

All answered on 2026-09-29, by removing the setting (Decided,
below); kept as they were put.

- **Bug, or the accepted disagreement stretched?** ADR-0013's
  revision argues the window's disagreement is harmless because it is
  short and because shortening asks first; a quarantine makes it long,
  and a lengthening never asks. The default reading here is that the
  revision did not foresee it, so it is a bug; the maintainer may read
  it the other way, and then the task becomes a line in ADR-0013.
- **The fix's shape**, if it is one. The default: while the settings
  record has a row in the quarantine, the sweep sweeps nothing (as
  `F126`'s V5 does for a window that will not read); the view keeps
  the old window. The alternative, sweeping on the longer of the two
  windows, needs the held row's value, which is exactly what cannot be
  read.

## Widened, 2026-09-27

From `F126`'s `50-result.md` (Findings, 2: "a lengthened window not
yet pulled, or held in the quarantine (ADR-0024), sweeps on the old
one") and its round-2 log.

**The quarantine case, for the sweep, is taken in `F126`.** Round 2
reads the quarantine inside the sweep's transaction
(`CheckedWrite::is_quarantined`) and a held row of the settings record
sweeps nothing (`a_window_this_device_holds_in_the_quarantine_sweeps_
nothing`) — the default above. Once `F126` is accepted, what is left of
the quarantine case here is the Trash view's reading under a held row
(the second criterion), and the doc sentence.

**The not-yet-pulled case is new here.** `F126` sweeps only at the end
of a completed pass, so the window it reads was pulled in that pass. A
lengthened window still misses it two ways:

```yaml
pushed after this device's last pull:
  the sweep tombstones at pass N's end on the old window; the DELETE
  goes at pass N+1's step 3, before that pass pulls the new window -
  B182's gap, with a setting where B182 has a restore. B182's "a
  delete stage after the pull" would show the new window before the
  DELETE, but cancelling an owed delete because the window grew is a
  rule of its own, and the tombstone has already forgotten the note
  here (B182's "what a cancelled delete does locally")
made on a device still offline:
  nothing on this device can know it; the lengthening arrives after
  the purge. ADR-0013's 2026-08-13 revision accepts the disagreement
  "while it propagates", but argued it for the view: with the sweep,
  the cost of the minutes is every note trashed between the old and
  the new window's age, gone from the account with no copy
```

A shortened window not yet pulled costs nothing (the device shows
notes others swept until their tombstones arrive), as before.

Open, added (answered 2026-09-29, below): **whether the offline case
is a bug at all.** The default
reading is that it is ADR-0013's accepted disagreement, and the ADR's
revision gains a sentence saying a lengthening made offline does not
save notes another device sweeps first; the alternative is a margin on
the sweep (sweep only notes past the window by more than some grace),
which narrows it and never closes it. The in-flight case is closed by
whatever closes `B182`, if `B182` adopts the cancel rule; otherwise it
is this task's.

## Decided, 2026-09-29

The options the maintainer weighed, once `B182` was decided as the
server-side conditional delete:

```yaml
1 accept:        an ADR-0013 sentence; the silent purge stays
2 responsible:   keep the setting, empty offline, the device's own
                 decision goes through, a hint on every change
3 account wins:  keep the setting, empty offline, re-check an owed
                 delete against the window the next pull brings and
                 fetch the note back; still loses a lengthening made
                 on a device that is offline, so a hint on every
                 change, with the count on a shortening (about M on
                 top of B182, and a gate left in the delete path for
                 good)
4 fixed:         no setting; 7 days everywhere (about S)
```

**Option 4, 7 days.** Only it leaves nothing lost: devices cannot
disagree about a window nobody can change. The setting was never a
product choice — ADR-0013's first wording ("client-side metadata, so
it is a setting") and `F025`, which built it because the docs said so
— and Keep has none. Nothing has shipped, so no one loses a setting
they relied on; option 3 is written down here if people ask for it
later.

**Emptying offline.** The person's expectation: what is in the trash
is gone from this device when its time is up, and from every device
once this one syncs. So the device deletes the note locally when its
7 days are up — its data and its pictures, save a picture another
live note shows — without waiting for a completed pass, and owes the
`DELETE`. That departs from `F126`'s "a pass that pulled to the end
sweeps the trash, here and nowhere else" (`application/record.rs`),
whose reason was that the pull shows a restore made elsewhere before
anything is swept; `B182`'s refused delete and fetch-back are what
take that reason's place, hence the dependency. It agrees with
ADR-0013's "a device that pulled the trashed state purges on its own
timer".

**When the core looks.** Today the check "has a note's time run out"
runs only at a completed pass's end, which a device with no network
never reaches. The maintainer, 2026-09-29: emptying the trash is a
product promise and must not depend on whether sync runs at all — not
on the network, and not on an account told to upgrade, for which the
core attempts no pass (`application/sync.rs` `passes_run`). So the
check leaves the pass: it runs on the core's own clock. The default
for preparation: at start, and at the instant the next note's 7 days
are up, which the core can name — a due instant on the schedule it
already hands the shell (`schedule_over`, beside
`next_status_change_at`, which the shell's one timer already honours).
An owed `DELETE` goes with the next pass that reaches the server.
Nothing a person sees depends on the timing: the trash view stops
showing a note the moment its 7 days are up, and this decides only
when its data leaves the device.

**What stays from `F126`:** a note a session holds open is left alone,
and so is a note the quarantine holds a row of. `F126`'s check for a
held settings row goes, since the window is no longer read from it.

# Goal

The trash keeps a note for 7 days on every device, a figure no device
can disagree about, and a device deletes a note from itself when those
days are up, whether or not it can reach the server.

(As filed: "A device that cannot read, or has not yet read, the
account's current trash window purges nothing on a window the account
no longer has — or the architecture records why that is accepted."
Answered on 2026-09-29 by removing the window's variability.)

# Acceptance Criteria

- The window is a fixed 7 days: the settings record carries no
  `trash_window_days`, `SetTrashWindowDays` and `TrashDueUnder` are
  gone, and the settings screen has no trash entry and no shortening
  prompt; the trash view, the emptying and `TrashWindow` (which the
  shells still ask, and which answers 7) read the one constant, and a
  settings record that still carries the old key changes nothing.
- A note whose 7 days are up is deleted on the device with no network:
  a test advances the clock on a device that cannot reach the server,
  and the note and its trash entry are gone, its pictures leaving with
  it as a Delete forever's do since `B182` (a picture another live note
  shows stays; one whose only copy is here keeps its bytes until the
  server takes the delete); no request is made; the `DELETE` is owed
  and goes as `B182` sends it once the device is back.
- The check depends on no pass: a note's time running out deletes it
  from the device with no network, and on an account told to upgrade,
  as it does online — at start, and at the moment its 7 days are up
  while the app is open.
- A two-device test: device A, offline, empties a note; device B
  restores it and pushes; A comes back, its delete is refused
  (`B182`), and the note is on the account and on both devices,
  restored, with its pictures.
- A note a session holds open, and a note the quarantine holds a row
  of, are not emptied; the open one is emptied once closed. `F126`'s
  tests of both stay, moved off the pass; its tests of the window's
  stored value and of which passes sweep go with the setting and the
  pass rule.
- `ADR-0013` gains a revision: the window is fixed at 7 days, the
  2026-08-13 setting and its accepted disagreement retired, and a
  device empties its own trash on its own timer, online or not.
- Every doc that names the setting says 7 days: at least
  `doc/architecture/deletion.md`, `doc/architecture/account-records.md`,
  `doc/security.md` (what the settings record leaks),
  `doc/prototype.md`, `core/doc/architecture/application-api.md`,
  `core/doc/slices/application/application.md`,
  `mobile/doc/architecture/settings.md`, `notes-list.md`, `editor.md`,
  `sync.md` (the schedule's instants), `mobile/doc/architecture.md`
  and `mobile/doc/slices/settings/`.

(Sharpened 2026-10-07 in preparation: the pictures criterion follows
`B182`, which landed after this task was written — a note's picture
deletes now wait on its delete; `TrashWindow`, the shells' one read of
the window, stays and answers the constant.)

# Evidence

- `F126`'s `30-plan.md`, Risks, second, 2026-09-27
- `F126`'s `50-result.md`, Findings, 2, and `40-log.md`, Round 2
  (the quarantine read in the sweep), 2026-09-27
- `B182` — the owed-delete gap the in-flight case rides on
- `ADR-0013`, revision 2026-08-13 (the window became a setting; the
  disagreement accepted "for the minutes")
- `ADR-0024` — a record that cannot be applied is quarantined, not
  skipped
- not read at the line: which rows of the settings record the
  quarantine can hold, and what `Settings::trash_window_days` reads
  while one is held (moot once the setting is gone)
- the setting's reach, 2026-09-29: `core/crates/keepclone-core/src/
  account.rs:224-237`, `application/notes.rs:158-168`,
  `account/notes.rs` (`sweep_trash`, `sweep_window_days`);
  `mobile/lib/settings/settings_screen.dart:44-116`,
  `mobile/lib/core/core_notes.dart:58`, `core_sync.dart:129`,
  `notes/list/trash_actions.dart:54`, `notes_list_screen.dart:621`,
  `notes/editor/note_editor_screen.dart:857`,
  `editor/widgets/confirm_trash.dart`
- the maintainer's decision session, 2026-09-29
