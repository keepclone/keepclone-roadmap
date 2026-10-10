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
can open. Its "Send feedback" can attach system logs, sent to Google.
This app has no such channel, so the log has to reach the person.

Why now: RFC013 option a has the sync screen say "report it" for a
failure only the server's operator can fix. Without a log that report
has no details. The log is also needed on its own, to look into any
problem on a phone.

# Open questions

1. **How the core's failures reach the log.** The core would need a
   logging facade (`log` or `tracing`) and a way to hand records to the
   shell over the binding, or it writes its own file beside the
   shell's. One file read by one viewer is simpler for the person; how
   records cross the binding is the core's design. This moves the
   scope most.
2. **How the log leaves the phone.** Share it as a file through
   Android's share sheet, copy it to the clipboard, or both. Copying
   puts the whole log in clipboard history (compare B059).
3. **The default level in a release build**, and whether the person's
   choice is kept per device (like the theme, in device preferences) —
   it is a device setting, not an account one.
4. **Limits.** Whether that app's 5 MB and 7 days fit a phone that syncs
   every few seconds while open: a line per pass at debug fills a file
   quickly.
5. **What a line may name beyond the existing privacy rule:** the
   server's address, record ids and HTTP status codes are useful in a
   report. Record ids are not content (`sync_words.dart` already shows
   their head), but the list should be written down once.

# Goal

A person can open Settings, read what the app has recorded, choose how
much it records, and share it with whoever they report a problem to.
The records include the core's sync and storage failures with enough
detail to tell them apart, and no note content.

# Acceptance Criteria

- Settings has an entry that opens the log, newest record first.
- The person can choose the level the log records; the choice survives
  a restart.
- A push answered 5xx, a push answered 429 and a storage error in the
  core each appear in the log with what tells them apart (the status
  code, the error kind).
- The person can share the log off the phone and can clear it.
- The log stays within a fixed size and age.
- No line carries note text, a title, a label name, key material, a
  recovery phrase or a device token; a test holds this for the core's
  sync failures.

# Evidence

- `mobile/lib/app_logging.dart`: logcat is the only destination.
- No `log` or `tracing` dependency under `core/`.
- RFC013's option a: the "report it" sentence this log backs.
