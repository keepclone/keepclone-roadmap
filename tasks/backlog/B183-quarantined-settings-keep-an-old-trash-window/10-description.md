# Keep a device from sweeping the trash on a window the account no longer has, whether it holds the new one in quarantine or has not pulled it

# Abstract

A device that cannot apply the settings record's newer row holds it in
the quarantine and goes on reading the trash window from the row it
last applied, so it shows and sweeps the trash on the old window until
the app is updated — not for the minutes ADR-0013 accepts. A device
that has not yet pulled a lengthened window sweeps on the old one too,
and a sweep makes the minutes' disagreement a purge (widened
2026-09-27, below).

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

Open, added: **whether the offline case is a bug at all.** The default
reading is that it is ADR-0013's accepted disagreement, and the ADR's
revision gains a sentence saying a lengthening made offline does not
save notes another device sweeps first; the alternative is a margin on
the sweep (sweep only notes past the window by more than some grace),
which narrows it and never closes it. The in-flight case is closed by
whatever closes `B182`, if `B182` adopts the cancel rule; otherwise it
is this task's.

# Goal

A device that cannot read, or has not yet read, the account's current
trash window purges nothing on a window the account no longer has —
or the architecture records why that is accepted.

# Acceptance Criteria

- With the settings record's newer row held in the quarantine, a
  completed pass sweeps no note; with the row applied, the next
  completed pass sweeps on the new window (`F126`'s round-2 test, once
  accepted).
- A two-device test: device B lengthens the window and pushes after
  device A's last pull, with a note on A past the old window but inside
  the new one; after A's next two passes the note is on the account
  (or, if the maintainer accepts it, the ADR-0013 sentence says so and
  the test pins the purge).
- The offline lengthening's answer is written where the sweep is
  described (or in ADR-0013's revision).
- The Trash view's behaviour under the quarantine is stated (unchanged,
  or changed as decided) and pinned by a test.
- `ADR-0013` gains a revision only if the maintainer reads it as the
  accepted disagreement; otherwise the architecture page that describes
  the sweep says why a held settings row stops it.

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
  while one is held
