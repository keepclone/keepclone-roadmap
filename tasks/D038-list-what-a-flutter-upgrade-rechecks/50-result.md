# Result — D038

## Commit

Committed on `doc/D038-list-what-a-flutter-upgrade-rechecks` as
e30998e2, one commit on base 4a0acbfe, with the permission the lead
passed on:

```text
doc(mobile): say what a bump of the flutter pin has to re-check

Facts tied to the Flutter version were each written only on the page
where they cause trouble: the name of the ABI filter switch, the
minSdk floor, the Dart version the bridge needs, the NDK, R8 and the
lines pages cite from the SDK. Nothing pointed at them from
mobile/.fvmrc, and most of them break without a build error.

A trap bound to mobile/.fvmrc now lists each, with the page that
explains it and the check that shows it still holds; the toolbox gains
the bump's one command, fvm install.

Closes D038
```

Steps the lead's brief took over from the skill: the status changes
(`roady task start` and `roady task review` were not run; the lead
moves the task), the store commit (none made), and the commit above.

## Summary

`mobile/doc/architecture/android-build.md` has a new heading under the
pin table, "A bump of the Flutter pin builds clean and can still break
the app", with a `trap:` block binding `mobile/.fvmrc`. Under it, one
paragraph of why, one of how a bump runs, and a nine-row table: what
the bump can change, the page that explains it, and the check that
shows it still holds. The pin table's `flutter:` line points at it.
`doc/toolbox.md` gains a row for `cd mobile && fvm install`, and the
index row in `mobile/doc/architecture.md` names the list.

## Acceptance Criteria

1. **The place naming the pin names what a bump re-checks, each by a
   link and a check.** Shown.
   - `git grep -n -c -e 'PROP_DISABLE_ABI_FILTERING' -e 'val
     minSdkVersion:' -e 'environment: sdk' HEAD 4a0acbfe --
     mobile/doc/architecture/android-build.md` counts 3 at HEAD (the
     table rows :78, :79, :80) and prints nothing for 4a0acbfe.
   - Row :78 links the `abiFilters` trap by anchor; its check is the
     grep (early warning: the constant and the line reading it; a reader
     other than `hasProperty` changes the trap's sentence about `false`)
     and the release row's `unzip -Z1 … 'lib/*'` listing (proof).
     Row :79 links `doc/prototype.md` and names the
     `minSdk` trap below it on the same page, unlinked (log, "Choices");
     check `grep -rn 'val minSdkVersion:' …`. Row :80 links the
     bindings page's three-sides trap by anchor and names the
     generator's install row; check `cd mobile && fvm flutter pub get`
     plus the package's three lines.
   - Each grep the list names, run at the current pin, answers today:

     ```text
     grep -rn 'PROP_DISABLE_ABI_FILTERING' <sdk>/packages/flutter_tools/gradle/src/main/
       FlutterPluginUtils.kt:39:  internal const val PROP_DISABLE_ABI_FILTERING = "disable-abi-filtering"
       FlutterPluginUtils.kt:209: internal fun shouldProjectDisableAbiFiltering(project: Project): Boolean = project.hasProperty(PROP_DISABLE_ABI_FILTERING)
     grep -rn -e 'val minSdkVersion:' -e 'val ndkVersion:' <sdk>/…/gradle/src/main/
       FlutterExtension.kt:26: val minSdkVersion: Int = <the floor>
       FlutterExtension.kt:42: val ndkVersion: String = "<the NDK>"
     git status --short mobile/android/     (row 7, at rest)
       prints nothing
     git grep -lF -e '<the current pin>' -e 'pinned SDK' -e 'pinned Flutter'
         -- ':!doc/design-notes' ':!frontend'
       .vscode/settings.json
       core/doc/architecture/bindings.md
       mobile/.fvmrc
       mobile/doc/architecture/android-build.md
       mobile/doc/architecture/auth.md
       mobile/doc/architecture/editor.md
       mobile/doc/architecture/notes-list.md
       mobile/doc/slices/app/app.md
       mobile/test/auth/largest_font_sideways_test.dart
       mobile/test/notes/editor/note_editor_screen_test.dart
     ```

     Row 7's two strings, for the record, are Flutter's own:
     `grep` over `<sdk>/…/gradle/src/main/` finds them at
     `DependencyVersionChecker.kt:192` and `:204`. The same row-1 grep
     on a later SDK installed beside the pin prints a `findProperty(…)
     ?.toString()?.toBoolean() ?: false` reader, which is the change the
     row now names.

     (`<sdk>` is `~/fvm/versions/<the pin>`; the numbers are left
     out here only to keep this file in step with the doc's rule.)
2. **`cairn context mobile/.fvmrc` names the list.** Shown. On the base
   it printed `traps  none bind this path`; at HEAD it prints
   `traps  A bump of the Flutter pin builds clean and can still break
   the app` and `read next  mobile/doc/architecture/android-build.md#a-bump-of-the-flutter-pin-builds-clean-and-can-still-break-the-app`.
3. **The list writes no Flutter, Dart or NDK version number.** Shown.
   Over the diff against 4a0acbfe, added lines matching a dotted number
   (`^\+.*[0-9]+\.[0-9]+`): one, the pin table's `flutter:` line, whose
   number was already there (veto 5) and gained only the pointer.
   Added lines matching a two-digit number `2x`/`3x` (an API level):
   none.
4. **Only android-build.md, its index row and a new toolbox row
   change.** Shown. `git diff --stat 4a0acbfe HEAD`: `doc/toolbox.md`
   (+19, the new row alone), `mobile/doc/architecture.md` (one line),
   `mobile/doc/architecture/android-build.md` (+37 −1).

## Changes

```yaml
mobile/doc/architecture/android-build.md:
  new heading and trap on mobile/.fvmrc after "What is pinned, and
  where"; nine rows; the pin table's flutter: line points at it
mobile/doc/architecture.md:
  the android-build.md index row names the list
doc/toolbox.md:
  new row `cd mobile && fvm install`, before `fvm flutter pub get`:
  what it fetches, that it touches only fvm's ignored files under
  mobile/.fvm/ and no tracked file, and the order of a bump (hand
  edit, this row, the list)
```

## Tests

```yaml
cairn arch check:          no findings
cairn adr check:           no findings
roady task check:          no findings
cairn context mobile/.fvmrc: names the new trap (criterion 2)
cd mobile && fvm install:  "SDK Version : <pin> is already installed",
                           "Project now uses Flutter SDK"; git status
                           clean afterwards
pre-commit hook:           three "no findings" lines
rebase onto 4a0acbfe:      no conflict
all four rerun at e30998e2: same answers; context prints the trap
not run:                   no APK, no cargo ndk, no fvm flutter gates
                           (veto 9; no code changed)
```

The links were read beside their targets: the two in-page anchors
match the R8 and `abiFilters` headings, `../../../doc/prototype.md`
and `../../../core/doc/architecture/bindings.md#flutter_rust_bridge-is-one-exact-version-on-three-sides`
resolve from `mobile/doc/architecture/`.

## Documentation

Changed: the three pages above. Left alone, as the Boundaries say: the
existing traps in `android-build.md`, the pin table's other lines and
its version number, `auth.md`, `editor.md`, `notes-list.md`,
`bindings.md`, `doc/prototype.md`, the design notes, and the toolbox's
release, debug, codegen and `cargo ndk` rows.

## Follow-up

None.
