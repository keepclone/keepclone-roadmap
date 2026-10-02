# List what a Flutter upgrade has to re-check

# Abstract

Which processor types the APK carries rests on a setting Flutter's build
plugin reads by name (`disable-abi-filtering`); an upgrade that renames
or drops it builds without an error and ships the stray 32-bit library
again, and a phone that installs it crashes at start. Nothing says what
a bump of the Flutter version in `mobile/.fvmrc` has to re-check: this
setting, the lowest Android version Flutter supports (24 today), and the
Dart version `flutter_rust_bridge` needs are each written down only on
the page where each causes trouble.

# Context

Found in `B180`'s preparation, 2026-09-27 (its plan, Risks: "A Flutter
upgrade could rename or drop the property, and the union comes back
without a build error"). No task covers Flutter upgrades, and no page
lists what one re-checks.

```yaml
facts tied to Flutter's version, at ff4cfbc8 (+ B180):
  disable-abi-filtering (B180, mobile/android/gradle.properties):
    Flutter 3.41.9's FlutterPlugin skips its every-build-type
    abiFilters (armeabi-v7a, arm64-v8a, x86_64) when the project has
    the property; renamed or dropped, AGP unions them with the app's
    filter again and jni's libdartjni.so ships alone in
    lib/armeabi-v7a/ - a phone installs it and crashes at start.
    The tell is the release row's listing, at the next build only
  minSdk (mobile/doc/architecture/android-build.md:112-122):
    flutter.minSdkVersion is 24 on 3.41.9 and a build migration
    rewrites a literal 16-23; a new Flutter may move the floor
  flutter_rust_bridge (doc/toolbox.md:418-426):
    2.13.0's Dart constraint ties it to the Flutter pin; "a bump here
    follows a bump of mobile/.fvmrc, never precedes it"
where the pin is: mobile/doc/architecture/android-build.md, "What is
  pinned, and where" (flutter: mobile/.fvmrc - 3.41.9); ADR-0010 is
  the rule that the toolchain travels with the repository
```

Each fact is written where it bites, which is right for the person who
hits it and useless for the person about to cause it: a bump of
`.fvmrc` is one line, and nothing points from it to the three places.

## Open questions

- **Where the list lives.** The default: a line under the `flutter:`
  entry of android-build.md's pin table ("a bump re-checks: ..."),
  naming each fact's page. The alternative is a toolbox row for the
  bump itself, which the toolbox's own rule would want if the bump has
  a command of its own.
- Whether a check can make the first one loud (a grep of Flutter's
  plugin source for the property's name, run at a bump) rather than
  leaving it to a person reading the listing.

# Goal

Someone bumping Flutter's pin finds, from the pin, every fact that the
bump can silently break.

# Acceptance Criteria

- The place that names Flutter's pin also names what a bump re-checks:
  at least `disable-abi-filtering` still being read by the plugin (and
  the `unzip` listing that shows it), `flutter.minSdkVersion`'s floor,
  and the `flutter_rust_bridge` constraint — each by a link to the page
  that explains it.
- The rewritten `B180` trap in android-build.md names the upgrade risk
  in its own prose, if `B180` did not already.
- No other page changes.

# Evidence

- `B180`'s `30-plan.md`, Risks, 2026-09-27
- `mobile/doc/architecture/android-build.md:26-40` (the pin table),
  `:112-122` (minSdk), at ff4cfbc8
- `doc/toolbox.md:418-426` (the codegen pin follows `.fvmrc`)
