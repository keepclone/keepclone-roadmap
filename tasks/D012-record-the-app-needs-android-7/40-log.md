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
