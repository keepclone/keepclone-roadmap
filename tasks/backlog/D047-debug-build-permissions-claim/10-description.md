# Correct the toolbox's claim that a debug build asks for more permissions

# Abstract

The toolbox's release APK row says "the debug manifest declares
permissions the release one does not". It does not: both APKs ask for
the same two permissions, because the app declares `INTERNET` for every
build. A developer who reads the sentence may doubt a debug walk for a
reason that does not exist, or look for a difference that is not there.

# Context

Found in `D021`'s execution (its `40-log.md`, "What the runs showed
that the plan did not expect", and `50-result.md`, Follow-up, second
item); its review confirmed it (the lead's line in `40-log.md`, review
round 1). `D021`'s criterion 5 forbade editing other rows, so it was
left.

```yaml
doc/toolbox.md at main 80e25787:
  840 '### cd mobile && fvm flutter build apk --release'
  847-849: "**The release build is the one that proves anything**: a
    debug core library is ten times slower and nineteen times larger,
    and the debug manifest declares permissions the release one does
    not."
mobile/android/app/src/{main,debug,profile}/AndroidManifest.xml:
  each declares android.permission.INTERNET
aapt dump permissions (D021's run, both APKs): INTERNET and the app's
  receiver permission, the same on both
aapt dump badging: only the debug APK prints application-debuggable
mobile/doc/architecture/android-build.md:67-78: already right — a stock
  `flutter create` app has INTERNET in debug and profile only; this app
  declares it in src/main/
```

The sentence was true of a stock Flutter app, which is what
`android-build.md` explains; it stopped being true of this app once
`INTERNET` moved to `src/main/`.

Decided (default, open to veto): replace the clause with what does
differ and is already on the page — only the release APK's manifest is
the shipped one, and the debug one adds the debuggable flag (the debug
row's own words, lines 892-900) — rather than only deleting it.

# Goal

The release row says nothing about the debug manifest that `aapt` does
not show.

# Acceptance Criteria

- `doc/toolbox.md`'s release row no longer says the debug manifest
  declares more permissions; what it says instead agrees with
  `aapt dump permissions` and `aapt dump badging` on both APKs and
  with `android-build.md`.
- No other sentence of the page changes.

# Evidence

- `D021`'s `40-log.md` and `50-result.md` (Tests: "dump permissions:
  INTERNET and the receiver permission, as the release build").
- `doc/toolbox.md:847-849` at `80e25787`.
- `mobile/android/app/src/main/AndroidManifest.xml:11`,
  `src/debug/AndroidManifest.xml:6`,
  `src/profile/AndroidManifest.xml:6` at `99862a2d`.

## Placement

None for now. It is a one-sentence fix that v2.1's documentation goal
would admit, but it loses nothing, so entry is the maintainer's call;
otherwise whoever next edits the release row folds it in.
