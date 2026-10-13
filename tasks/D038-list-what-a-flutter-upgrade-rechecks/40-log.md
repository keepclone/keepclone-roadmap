# Log — D038

Executed under a lead, on `doc/D038-list-what-a-flutter-upgrade-rechecks`
cut from cac8f57f (main; the plan was written at d7080225, and B170 and
T096 landed between, touching none of the three files).

## Assumptions, checked before the first edit

```yaml
pin table at android-build.md:26-47; upgrade sentence at :167-168:
  held
cairn context mobile/.fvmrc names no trap:
  held ("traps  none bind this path"; ADR-0010 only)
doc/toolbox.md has no fvm install row:
  held; the one hit is the codegen row's prose (:746)
local.properties and the .fvm/flutter_sdk link point at the pinned SDK:
  held; both resolve to ~/fvm/versions/<the pinned version>
plugin sources hold PROP_DISABLE_ABI_FILTERING, minSdkVersion,
  ndkVersion; DependencyVersionChecker.kt the two prefixes:
  held (FlutterPluginUtils.kt:39, FlutterExtension.kt:26 and :42,
  DependencyVersionChecker.kt:192 and :204)
the pinned version is quoted only in the Analysis pages plus design notes:
  held; one design note (2026-09-20-working-over-the-bridge.md)
toolbox line numbers:
  moved by 7 lines since d7080225 (the generator's install row is :694,
  the codegen row :718); no effect on the plan
.fvmrc has no trailing newline: held (od -c ends in "}")
```

## Choices inside the plan

- **The `minSdk` row names its trap as "the `minSdk` trap below", not as
  a link.** The trap's anchor carries the floor's number, and the
  Boundaries forbid writing it; a link would also be one more place a
  moved floor has to change. The trap sits on the same page, under the
  list. The other three pages are linked, two traps by anchor.
- **The minSdk and NDK greps match the declaration, `val minSdkVersion:`
  and `val ndkVersion:`**, not the bare name. The bare name over
  `gradle/src/` also prints `DependencyVersionChecker.kt`'s local
  variable and `FlutterPluginUtils.kt`'s fallback NDK
  (`ndkVersionIfUnspecified`), so the reader would have to know which
  line is the default. The declaration form prints exactly the two
  defaults at the current pin.
- **The quoted-version grep is `grep -rFln`**, fixed-string, so the dots
  in a version do not match any character.
- `cd mobile && fvm install` at the current pin printed "already
  installed" and left `git status` clean (no newline added to
  `.fvmrc`); the toolbox row says so.
- 2026-10-13 review round 1 at d2f45ce4: exit back, 4 findings, all in the table rows the plan added (row 1: the property grep misses the change from hasProperty to a read value and matches a doc comment on newer SDKs; row 8: the version grep misses a test fake that restates an engine rule and a trap that names no version; row 7: git status over mobile/ can never be clean during a bump, narrow to mobile/android/; row 4: the newline clause cannot fail as a check), no RFC; the reviewer ran every check on the pinned SDK and two others. Noticed: toolbox.md:836 "changes nothing" (it rewrites the ignored .fvm/ files).

## Review round 1

All four findings and the Noticed line fixed as the lead's message
said; the commit is folded onto 4a0acbfe as e30998e2. The rebase had
no conflict: D028's toolbox edit is in the live-test row, far from the
new `fvm install` row.

- Row 1: grep `PROP_DISABLE_ABI_FILTERING` over `gradle/src/main/`;
  prints the constant and its reader (`hasProperty`, :209 on the pin).
  A later SDK under `~/fvm/versions/` showed the reader as
  `findProperty(...)?.toString()?.toBoolean() ?: false`, so the row says
  that when the reader stops asking `hasProperty`, the `abiFilters`
  trap's sentence about `false` changes in the bump's commit.
- Rows 2 and 5: their greps moved to `gradle/src/main/` too, so the
  page's one sentence on where the greps search holds for every row;
  each prints the same two lines as before.
- Row 4: the newline clause is now a fact ("committed as the generator
  leaves it"), not a check.
- Row 7: `git status --short mobile/android/`; the row says `.fvmrc`
  and both lockfiles do change and go into the bump's commit.
- Row 8: the reviewer's `git grep -lF … -- ':!doc/design-notes'
  ':!frontend'`. It also prints `.vscode/settings.json` and
  `mobile/.fvmrc`, both of which a bump changes anyway.
- Toolbox row: "says so and changes nothing" became "rewrites fvm's
  own files under `mobile/.fvm/`, which are ignored, and no tracked
  file" (`git check-ignore`: `mobile/.gitignore:48 .fvm/`).
- 2026-10-13 review round 2 at e30998e2: exit accept, 0 findings, no RFC; the reviewer ran each corrected check on the pinned SDK and a newer one. Notes: row 1's grep also prints a doc comment on newer SDKs; row 8 also matches .vscode/settings.json; both harmless.
