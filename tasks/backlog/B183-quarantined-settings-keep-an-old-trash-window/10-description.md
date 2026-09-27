# Keep a device holding the settings record in quarantine from sweeping the trash on a window the account no longer has

# Abstract

A device that cannot apply the settings record's newer row holds it in
the quarantine and goes on reading the trash window from the row it
last applied, so it shows and sweeps the trash on the old window until
the app is updated — not for the minutes ADR-0013 accepts.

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

# Goal

A device that cannot read the account's current trash window purges
nothing on a window the account may no longer have.

# Acceptance Criteria

- With the settings record's newer row held in the quarantine, a
  completed pass sweeps no note; with the row applied, the next
  completed pass sweeps on the new window.
- The Trash view's behaviour under the quarantine is stated (unchanged,
  or changed as decided) and pinned by a test.
- `ADR-0013` gains a revision only if the maintainer reads it as the
  accepted disagreement; otherwise the architecture page that describes
  the sweep says why a held settings row stops it.

# Evidence

- `F126`'s `30-plan.md`, Risks, second, 2026-09-27
- `ADR-0013`, revision 2026-08-13 (the window became a setting; the
  disagreement accepted "for the minutes")
- `ADR-0024` — a record that cannot be applied is quarantined, not
  skipped
- not read at the line: which rows of the settings record the
  quarantine can hold, and what `Settings::trash_window_days` reads
  while one is held
