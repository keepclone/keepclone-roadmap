# Log — D012

## Assumptions (plan, Definition of done), checked at 37bf1931

- `doc/prototype.md:73` is the Android line, and no other line names an
  Android version: held. `grep -n -i android doc/prototype.md` shows
  line 8 (the motivation) and line 73 only.
- `build.gradle.kts` carries `minSdk = flutter.minSdkVersion`, no
  literal: held (line 90).
- The trap heading in `android-build.md` reads as quoted: held (line 108).

## Execution

- Under the milestone v2.1 lead. The lead took over the status changes,
  `roady task review` and the store commit; it passed on the
  maintainer's permission to commit the worked repository. V1-V4 were
  read by the lead on 2026-10-07 and taken as its decision.
- The link from `doc/prototype.md` uses the heading anchor
  `#the-flutter-tool-rewrites-a-minsdk-below-24-in-this-file`; it is the
  slug `cairn context` prints under "read next" for that trap.
- The link line is 115 columns: a URL cannot wrap. Every other new line
  is within 80.
- The sentence added to `android-build.md` names no version, so the
  number lives in one place only.

Lead, review round 1: exit back, 1 finding (the Android line reads as a verified range), no RFC; the reviewer ran its own probes.

## Review round 1

- Finding 1 (the Android line read as if Android 7.0 and later had been
  verified; the commit subject claimed the same): fixed. The floor is
  its own sentence, "It needs Android 7.0 (API 24) or later", after
  "verified on a device.", so it reads as a requirement. The commit was
  amended to the subject "record that the app needs android 7 or later,
  and why". `cairn adr check` and `cairn arch check` were re-run: no
  findings.
Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its own probes.
