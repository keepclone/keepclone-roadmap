# Plan — D038

Prepared 2026-10-13 at d7080225, with the maintainer away. No question
was put to the maintainer; the defaults taken are under **Open to
veto**, and none touches an ADR. ADR-0010 (toolchains pinned in the
repository) is the rule the list serves.

## Open to veto

| # | Default taken | Why | Alternative |
|---|---|---|---|
| 1 | The list is a heading of its own in `mobile/doc/architecture/android-build.md`, right under "What is pinned, and where", with a `trap:` block bound to `mobile/.fvmrc`; the pin table's `flutter:` line points at it | The pin is named there; a trap bound to `.fvmrc` makes `cairn context mobile/.fvmrc` print it, which is "from the pin" | (a) one line in the pin table only — a yaml block holds no links and no checks; (b) a page of its own, indexed from `mobile/doc/architecture.md` — splits build facts from the page that has them |
| 2 | The trap binds `mobile/.fvmrc` only | The bump is an edit of that file; the Gradle files already carry their own traps | Also bind `settings.gradle.kts`, the Gradle wrapper and both pubspecs — shows the list to edits that are not a bump |
| 3 | A new toolbox row, `cd mobile && fvm install`: fetch the Flutter `.fvmrc` names; a bump is a hand edit of `.fvmrc` (no trailing newline), then this row, then the list | The toolbox's rule: a toolchain command without a row is not shipped; a fresh machine needs the same line | (a) no row, the list says "the first `fvm` command fetches it" — a command with no row; (b) a `fvm use <version>` row — it may write more than `.fvmrc` (not verified); a hand edit is one line |
| 4 | No new gate, script or hook. The grep of the plugin's source for `disable-abi-filtering` is a line in the list, run by hand at a bump | Bumps are rare; B180 rejected an APK gate for the same reason | File a task (`--milestone none`) for a build-time Gradle check that fails when a variant's ABI filter holds anything beyond `arm64-v8a` and `x86_64` — loud on every build, but code |
| 5 | Version numbers already in docs stay (the pin table, the minSdk trap, `auth.md`, `editor.md`, `notes-list.md`, `bindings.md`); the list writes none, and its last item greps for the old number so each quote is re-read at a bump | The quotes date line citations in the SDK; the memory rule allows numbers the repository pins | Drop the number from the pin table now — the brief's stricter reading; a second page edit for no reader |
| 6 | `mobile/doc/architecture.md`'s row for `android-build.md` gains "and what a bump of the Flutter pin re-checks" | An index row says what its page covers | Leave the row — the index then hides the list |
| 7 | Acceptance Criteria reworded: the second ("the rewritten B180 trap names the upgrade risk, if B180 did not") is met by B180 (`android-build.md:167-168`) and is replaced by "`cairn context mobile/.fvmrc` names the list"; "No other page changes" widens to the index row and the toolbox row | The old second criterion has nothing left to show; rows 3 and 6 need the third widened | Keep the original criteria and drop rows 3 and 6 |
| 8 | The list carries nine items, not three: the three the task named, and the NDK, R8, Flutter's Gradle warnings and migrations, the generator's formatter, the framework facts cited by line, and the device run | Each was read in the pinned SDK and two (R8, NDK) fail at run time or silently | The three named only — shorter, misses the run-time ones |
| 9 | The executor runs the list's greps and `fvm install` at the current pin; it builds no APK | The build checks are existing toolbox rows this change does not touch | Run the release build to prove the listing and the warning grep — a full `cargo ndk` and release build for a doc change |

## Analysis

```yaml
where the pin is named: mobile/doc/architecture/android-build.md
  :26-47  "What is pinned, and where", a yaml block; `flutter:` line
          names mobile/.fvmrc and the version
what binds mobile/.fvmrc today (cairn context): ADR-0010 only, no trap
the facts, each where it bites (all at d7080225):
  abiFilters trap  android-build.md:131-179; :167-168 already say "A
                   Flutter upgrade that renames it brings the union
                   back without a build error" (B180)
  minSdk trap      android-build.md:108-129; doc/prototype.md:74-80
                   (the Android line, links the trap's anchor, which
                   carries the floor's number)
  R8 trap          android-build.md:80-106; one-line check at :99
  generator pin    doc/toolbox.md:687-701 (install row),
                   core/doc/architecture/bindings.md:138-158 (trap)
  codegen row      doc/toolbox.md:711-751: hash check, `fvm install`
                   and `dart format` through fvm, strips .fvmrc's
                   trailing newline
  cargo ndk row    doc/toolbox.md:1048-1072: ANDROID_NDK_HOME follows
                   flutter.ndkVersion
  release row      doc/toolbox.md:1091-1134: the `unzip -Z1 … 'lib/*'`
                   listing
read in the pinned SDK, packages/flutter_tools/gradle/src/main/kotlin/:
  FlutterPluginUtils.kt:39   PROP_DISABLE_ABI_FILTERING =
                             "disable-abi-filtering"
  FlutterExtension.kt:26,42  minSdkVersion, ndkVersion
  FlutterPlugin.kt:264       isMinifyEnabled = true (release)
  DependencyVersionChecker.kt:192-205, 93-116
                             "Error: Your project's … is lower" and
                             "Warning: Flutter support for your
                             project's … will soon be dropped", for
                             Gradle, AGP, Kotlin, minSdk
packages/flutter_tools/lib/src/android/migrations/: rewrite Gradle
  files on disk, printing only "Upgrading <file>"
pages that quote the pinned version, outside doc/design-notes/:
  android-build.md:29,123; auth.md:97; editor.md:155;
  notes-list.md:962,987; core/doc/architecture/bindings.md:155
where the SDK is on disk: `flutter.sdk` in
  mobile/android/local.properties (written by the build) and the
  mobile/.fvm/flutter_sdk link (fvm's); both point at the pinned SDK
toolbox: no row for `fvm install`; the codegen row mentions it
```

## Implementation Strategy

One new heading in `android-build.md`, placed after "What is pinned,
and where". Its heading states the claim (a default: "A bump of the
Flutter pin builds clean and can still break the app"). A `trap:`
block binds `mobile/.fvmrc`. The body is a short sentence on why, then
a table: what the bump can change, the page that explains it (a link,
to an anchor where there is one), and the check that shows it still
holds. The pin table's `flutter:` line gains "a bump re-checks the
list below".

The list, as items and claims. The executor words the rows; `<sdk>`
is the SDK the build used (`flutter.sdk` in
`mobile/android/local.properties`), `<old>` the version being left.

```yaml
1 ABI filter:
  claim: the plugin still reads disable-abi-filtering by that name
  page:  the abiFilters trap
  check: grep -rn '"disable-abi-filtering"'
           <sdk>/packages/flutter_tools/gradle/src/   (early warning)
         the release row's `unzip -Z1 … 'lib/*'` listing (the proof:
           a constant can stay while nothing reads it)
2 minSdk floor:
  claim: flutter.minSdkVersion has not moved, or every place that
         states the floor moved with it
  page:  the minSdk trap, doc/prototype.md's Android line
  check: grep for minSdkVersion in the plugin's Kotlin sources
  if moved: the trap's heading (and so its anchor), its prose,
         prototype.md's line and its link change in the bump's commit
3 Dart version:
  claim: the new Dart satisfies `environment: sdk` in mobile/pubspec.yaml
         and mobile/packages/keepclone_core/pubspec.yaml, and
         flutter_rust_bridge's constraint; the generator's pin stays
  page:  the bindings.md three-sides trap, the generator's install row
  check: `cd mobile && fvm flutter pub get`; the package's three lines
         (`cd mobile/packages/keepclone_core && fvm flutter test` …)
4 generated binding:
  claim: regenerating with the new Dart's formatter changes nothing,
         and .fvmrc is committed without a trailing newline
  page:  the codegen row
  check: that row's generate line; `git status` then shows no
         generated file changed (no regeneration is pending at a bump)
5 NDK:
  claim: ANDROID_NDK_HOME names the NDK flutter.ndkVersion now names,
         and jniLibs/ was rebuilt with it
  page:  the cargo ndk row
  check: grep for ndkVersion in the plugin's Kotlin sources; the
         cargo ndk row; the cargo ndk clippy row
6 R8:
  claim: the release build type still ends with R8 off
  page:  the R8 trap
  check: the trap's `unzip -p … classes.dex | strings | grep
         platformverifier` line on the release APK
7 Gradle, AGP, Kotlin, migrations:
  claim: the build prints no "Warning: Flutter support for your
         project's" or "Error: Your project's" line, and leaves no
         tracked file changed
  page:  none beyond the list itself
  check: the release row's build output, grepped for both strings;
         `git status --short mobile/` after the build
8 framework facts cited by line:
  claim: each fact a page read in the pinned SDK still holds, and the
         page names the new version
  page:  each page the grep finds
  check: grep -rln '<old>' doc mobile/doc core/doc, minus
         doc/design-notes/ (a design note records its moment)
9 the app:
  claim: the app still works on a device
  check: the standard gates (`fvm flutter analyze`, `fvm flutter test`,
         `fvm flutter test tool/measure`) and the golden path
```

A new toolbox row, `cd mobile && fvm install`, sits before
`cd mobile && fvm flutter pub get`: it fetches the version `.fvmrc`
names, once per version, with the network. Its prose says a bump is a
hand edit of `.fvmrc` without a trailing newline, then this row, then
the list in `android-build.md` (its reference link).

Shapes rejected on the way: the veto alternatives above, and a list
in `mobile/CLAUDE.md` — loaded on every mobile edit, read at none of
the few that bump the pin.

## Files to Modify

```yaml
mobile/doc/architecture/android-build.md:
  the new heading, trap block and list after the pin section; the pin
  table's `flutter:` line gains a pointer to it
mobile/doc/architecture.md:
  the index row for android-build.md names the list (veto 6)
doc/toolbox.md:
  one new row, `cd mobile && fvm install` (veto 3)
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Run each grep the list will name, at the current pin, and keep what
   it printed for the result: the list's checks must be lines that
   answer today.
3. Run `cd mobile && fvm install` at the current pin, to prove the new
   row's spelling.
4. Write the heading, the trap block and the list; point the pin table
   at it.
5. Add the toolbox row; update the index row.
6. Read the new section beside the traps it links: every link resolves
   to a heading that exists, and no Flutter, Dart or NDK version number
   is written in what this task added.
7. Run the done gate.

## Boundaries

- **No code and no configuration.** `mobile/.fvmrc`,
  `mobile/android/gradle.properties`, `app/build.gradle.kts`,
  `settings.gradle.kts`, the Gradle wrapper, both `pubspec.yaml` and
  `pubspec.lock` stay as they are. No Flutter bump.
- **The existing traps do not change.** The R8, minSdk, abiFilters,
  verifier and emulator traps in `android-build.md` are linked, not
  edited: T025 (R8), T028 (verifier) and T029 (signing, citing the
  abiFilters trap) are waiting on them.
- **The pin table changes in one line**, the `flutter:` line's
  pointer; its version number stays (veto 5). No other line of it
  moves.
- **No version number written.** Nothing this task adds names a
  Flutter, Dart, NDK, AGP, Gradle or Kotlin version, or the minSdk
  floor's number; it names where each is pinned or read.
- **Other pages stay**: `auth.md`, `editor.md`, `notes-list.md`,
  `core/doc/architecture/bindings.md`, `doc/prototype.md` and every
  design note, though the list names them.
- **In `doc/toolbox.md`, one new row and nothing else.** The release,
  debug, codegen and `cargo ndk` rows are referenced, not edited; D047
  is rewording the debug row.
- **The trap binds `mobile/.fvmrc` only** (veto 2).
- No script, gate or hook (veto 4); no ADR change; `frontend/` is not
  read or touched.

## Definition of done

Product checks, from the repository root unless the line starts with
`cd`:

```sh
cairn arch check
cairn adr check
roady task check
cairn context mobile/.fvmrc
cd mobile && fvm install
```

And each grep the list names, run once at the current pin (shell
tools, no toolbox row needed). No APK is built (veto 9).

Assumptions about the tree, to check before the first edit:

- The pin table is at `android-build.md:26-47`, and the abiFilters
  trap's sentence naming the upgrade risk at `:167-168`.
- `cairn context mobile/.fvmrc` names no trap.
- `doc/toolbox.md` has no `fvm install` row.
- `flutter.sdk` in `mobile/android/local.properties` and the
  `mobile/.fvm/flutter_sdk` link both point at the SDK `.fvmrc` names.
- The pinned SDK's `packages/flutter_tools/gradle/src/main/kotlin/`
  holds `PROP_DISABLE_ABI_FILTERING`, `minSdkVersion` and
  `ndkVersion`, and `DependencyVersionChecker.kt` the two message
  prefixes the list greps for.
- The pinned version is quoted in exactly the pages listed under
  Analysis, plus design notes.

## Risks

- **The grep can pass while the plugin ignores the property**: a
  constant can stay after its reader is gone. The list must say the
  `unzip` listing is the proof and the grep only the early warning.
- **The SDK path the greps read may not follow a bump.**
  `local.properties` is rewritten by every Android build; fvm's link
  may lag a hand edit. The list names the one the build writes, and
  says to read it after the first build at the new pin.
- **Source paths inside the SDK move.** The checks grep the
  `gradle/src/` directory for a quoted string, never a file and line.
- **The list goes stale** when a later task makes the app read a new
  Flutter name. The trap on `.fvmrc` is what puts the list in front of
  that task's author only if they edit the pin; nothing else would.
- **Item 7's strings are Flutter's own wording** and can change with
  the bump they are meant to catch; the `git status` half does not
  depend on wording.
