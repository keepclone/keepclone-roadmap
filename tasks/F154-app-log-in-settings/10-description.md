# Keep a log on the phone the person can read and share from Settings

# Abstract

When sync fails for days, the app will tell the person to report it to
whoever runs their server (RFC013), but nothing on the phone says what
went wrong. Whoever receives the report — the maintainer, or someone
running their own server — has nothing to go on. A log kept on the
phone, opened from Settings, with a choice of how much it records, gives
every report its details and lets a developer look into a problem on a
real phone without a cable.

# Context

What is there today:

- The shell logs through `package:logging`, and
  `mobile/lib/app_logging.dart` writes every record to logcat only:
  every level in debug, `INFO` and above in release. A person cannot
  read logcat without a computer and `adb`.
- **The core logs nothing.** No crate depends on `log` or `tracing`,
  and `mobile/CLAUDE.md` says the core writes nothing to logcat. Most
  failures a person would report happen in the core: a push answered
  429 or 5xx, a status the build does not read, a storage error.
- `mobile/CLAUDE.md` already sets the privacy rule for log lines: no
  note text, title, label name, key material, recovery phrase or device
  token. That rule matters more once a person can send the log to
  someone. ADR-0001 (the server never reads note content) is why.

The reference is another app of the maintainer,
`{other-project}`, Dart only, which
has worked well in use:

- one log file of JSON lines under the app's documents directory;
- a level the person picks: all, debug, info, warning, error, fatal
  only, off;
- size capped at 5 MB and entries older than 7 days dropped;
- a viewer page, newest first, read a page at a time, with a way to
  clear the log;
- written behind a lock so concurrent writes do not interleave.

That app uses `package:logger`; this app uses `package:logging`. The
shape carries over, the package does not.

Google Keep, from memory and not checked on a device: no log a person
can open. Its "Help & feedback", in the drawer, can attach system logs
to a feedback message, sent to Google. This app has no such channel, so
the log has to reach the person. Android apps that sync with a server
the person chose do it this way, also from memory: DAVx⁵ has a
debug-info screen and a verbose-logging switch, and shares the text
through Android's share sheet; Signal shows its debug log before the
person sends it.

Why now: RFC013 option a has the sync screen say "report it to whoever
runs your server" for a failure the person cannot fix. Without a log
that report has no details. The log is also needed on its own, to look
into any problem on a phone.

Decided (2026-10-10, preparation, open to the lead's veto in
`30-plan.md`):

1. **The core says what it logs, as an event.** A new `CoreEvent`
   carries a level and a line; the shell writes it into the same log
   as its own records. No logging crate in the core and no second file.
   The core decides which sync endings are worth a line, because that
   rule is the same on every platform (P001).
2. **The log leaves the phone as a text file through Android's share
   sheet.** No clipboard copy of the whole log.
3. **The default level is "Information"**, in release and debug alike;
   the choice is this device's, kept like the theme.
4. **Limits: 5 MB and 30 days.** A failure that repeats on every pass
   is one line when it starts and one when it ends, not a line per
   pass. 30 days, not 7, because RFC013 turns the icon red after a week,
   and the line that says what started it must still be there then.
5. **What a line may carry is written down once**, in `30-plan.md` and
   in the docs the plan names: status codes, error kinds, counts,
   record ids, versions. Never note content, label or device names, the
   server's address, or secrets.

# Goal

A person can open Settings, read what the app has recorded, choose how
much it records, and share it with whoever they report a problem to.
The records include the core's sync and storage failures with enough
detail to tell them apart, and no note content.

# Acceptance Criteria

- Settings has an entry that opens the log, newest record first.
- The person can choose the level the log records; the choice survives
  a restart.
- A push answered 5xx, a push answered 429, a status this build does
  not read and a storage error in the core each appear in the log with
  what tells them apart (the status code, the error kind).
- A failure that repeats on every pass appears once when it starts, and
  once more when it ends, with how many passes it lasted.
- The person can share the log off the phone as a text file, and can
  clear it.
- The log stays within 5 MB and 30 days.
- No line carries note text, a title, a label name, a device name, the
  server's address, key material, a recovery phrase or a device token;
  a test holds this for the core's sync failures.

# Evidence

- `mobile/lib/app_logging.dart`: logcat is the only destination.
- No `log` or `tracing` dependency under `core/`.
- RFC013's option a: the "report it" sentence this log backs.
