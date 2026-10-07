# Plan — D012: record the Android floor

Read at main 37bf1931. Docs only: two Markdown files, no code, no
record in `doc/adr/`.

## Open to veto

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | The fact goes in `doc/prototype.md`, not a new ADR | It is product scope, which is what that page holds (root `CLAUDE.md`: "product scope, and what is deliberately out of it"). Nothing was decided: the floor is a consequence of Flutter (ADR-0038) and its pin (ADR-0010). An ADR would need a `preference` claim ("Android 6 is not worth keeping") the maintainer never made, and `00-RULES.md` asks for a decision that was argued, not assumed | A short ADR refining ADR-0010, `area: build`, with an index row in `doc/adr/README.md` |
| V2 | The page says "Android 7.0 (API 24)" by number, and names where the number is set: `minSdk = flutter.minSdkVersion` in `mobile/android/app/build.gradle.kts`, which follows the Flutter that `mobile/.fvmrc` pins | The criteria ask for the floor itself; API 24 is a product fact, not a machine version. Naming the setting tells the reader the number moves with a Flutter bump | Write no number, only the pointer (the first criterion would change) |
| V3 | No Flutter version number is written in either file | A hand-written tool version goes stale on the next bump; `.fvmrc` is the pin | — |
| V4 | The existing "Flutter 3.41.9" in `android-build.md` (line 123) and its pin table stay as they are | `D038` (v2.1) owns what a Flutter bump re-checks, the minSdk floor among them | Fold the rewording in here |

## Analysis

```yaml
mobile/android/app/build.gradle.kts:90  minSdk = flutter.minSdkVersion
mobile/.fvmrc                            the Flutter pin (ADR-0010 binds it)
mobile/doc/architecture/android-build.md:
  42    pin table: "minSdk: 24, which is Flutter's own floor — see the
        trap below; a lower one cannot be held in this file"
  108   heading "The Flutter tool rewrites a `minSdk` below 24 in this
        file", a trap bound to build.gradle.kts: the mechanism, and
        "If this product ever wants Android 6, it needs a way of
        setting the floor the migration does not match"
doc/prototype.md:
  73    "- [x] Android, from `mobile/`, verified on a device" — the only
        line that names the platform; no version
  92-95 "Explicitly out of scope": deliberate exclusions only
frontend/android/app/build.gradle:27-31  minSdk 23, "a product decision
        and not a toolchain one" — frozen tree, read only
ADR-0010: pins toolchains; says nothing of a floor; binds mobile/.fvmrc
cairn context: no record and no trap binds either doc page
```

## Implementation Strategy

Put the floor and its reason on `prototype.md`'s Android line, where
someone looking for "which phones does this run on" looks. It says:
Android 7.0 (API 24) and later; Android 6 is out; the floor is the
Flutter tool's, not a preference, because the tool rewrites any lower
`minSdk` on every build; it is `flutter.minSdkVersion` for the pinned
Flutter, so a Flutter upgrade can raise it. It links the trap in
`android-build.md` for the mechanism. Then add one sentence under that
trap's heading linking the `prototype.md` line as where the product
floor is recorded.

Rejected on the way: an "Explicitly out of scope" bullet (that list is
for deliberate exclusions, and this one is not deliberate); restating
the mechanism on `prototype.md` (the trap holds it).

## Files to Modify

```yaml
doc/prototype.md: line 73 — the floor, the reason, where it is set
mobile/doc/architecture/android-build.md: one linking sentence under
  "The Flutter tool rewrites a `minSdk` below 24 in this file"
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Edit `doc/prototype.md` line 73 (keep the `[x]` item; a second line
   under it is fine, 80 columns).
3. Add the link sentence under the trap heading in `android-build.md`.
4. Grep both diffs for history narration ("used to", "no longer",
   "now") and for any `frontend/` path in the new text.
5. Run the checks below.

## Boundaries

- No file under `frontend/`: it is a frozen reference
  (`mobile/CLAUDE.md`); its comment is left alone.
- No edit to `mobile/android/app/build.gradle.kts` or `.fvmrc`: the
  task records the floor and changes nothing that sets it.
- No new ADR and no edit to ADR-0010 or ADR-0038 (V1).
- In `android-build.md`, only the one sentence: not the trap's
  `binds`, not its heading (the heading is a claim cairn shows), not the
  pin table, not "Flutter 3.41.9" (V4, `D038`).
- In `doc/prototype.md`, only the Android line: the roadmap link (line
  90) is `D027`'s.

## Definition of done

Checks the paths imply (docs only, so no toolchain row in
`doc/toolbox.md` applies):

```sh
cairn adr check
cairn arch check
cairn context mobile/doc/architecture/android-build.md
```

Assumptions about the tree at 37bf1931, to check before the first edit:

- `doc/prototype.md:73` is the Android line, and no other line of the
  page names an Android version.
- `build.gradle.kts` carries `minSdk = flutter.minSdkVersion`, no
  literal.
- The trap heading in `android-build.md` reads as quoted above.

## Risks

- **The number goes stale on a Flutter bump.** The page names the
  setting so the reader knows it moves; `D038` lists the floor among
  what a bump re-checks. A bump that raises it and leaves the page at
  7.0 is the failure; the link from the trap is what puts the page in
  front of whoever reads that trap.
- **The line reads as a choice.** If the wording sounds like "we chose
  to drop Android 6", it claims a product decision nobody made; it must
  say the tool sets it.
