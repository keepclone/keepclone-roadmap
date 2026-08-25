# Log

## Baseline, before the first edit

```
cd frontend && fvm flutter analyze   # No issues found!
cd frontend && fvm flutter test      # 01:18 +1676: All tests passed!
grep -rn "tooltip:" lib --include="*.dart" | wc -l      # 37
grep -rn "semanticLabel\|semanticsLabel" lib            # 4, in 3 files
```

The plan's inventory was accurate apart from line numbers, which had moved
by two commits.

## The plan's shape for the sync icon was the trap it warns about

The plan says the sync icon's name and sentence "move onto one `Semantics`
over the button". They cannot: a `Semantics` wrapped *around* an
`IconButton` is a node of its own, and the button underneath keeps only
what its own subtree contributes. Probed before writing anything, on
Flutter 3.32.0, with a throwaway widget test that dumped the tree for four
shapes:

```
Semantics(label:…, value:…, child: IconButton(icon: Badge(Icon)))
  label="Sync status" value="Everything is up to date" button=false
    label="3"          value=""                        button=true   <- the button
IconButton(icon: Semantics(label:…, value:…, child: Badge(Icon)))
  label="Sync status\n3" value="Everything is up to date" button=true <- one node
```

So the annotation goes *inside* the `icon:` slot, where it merges into the
button's own node — the same place `Icon(semanticLabel:)` already lands.
This is Risk 1 in the plan, reached from the other side: the shape the plan
proposed is the one that reads correctly in a tree dump and is still
anonymous to `uiautomator`. `sync_status_icon.dart`, `sync-status.md` and
`frontend/CLAUDE.md` now say which slot and why.

## `Icons.adaptive.more_vert` does not exist

The plan's second risk names it as the glyph the two `PopupMenuButton`s
must be given. `PlatformAdaptiveIcons` has no `more_vert`;
`popup_menu.dart:1699` builds `Icon(Icons.adaptive.more)`, which is what
both call sites now pass.

## Where the guard nearly said nothing

The first version of the guard walked the semantics tree reading each
node's own flags, and skipped nodes merged into an ancestor. The floating
action button is exactly that case — `FloatingActionButton` ends in a
`MergeSemantics`, so the outer node carries no `isButton` of its own and
the named child is marked merged — and the guard walked straight past the
one control the task exists to fix. It now reads
`SemanticsNode.getSemanticsData()`, which is the merged view and the one
Android is handed.

Demonstrated failing twice, each time against a single label removed:

```
- semanticLabel: 'Formatting' on the editor bottom bar's markup button
  → 2 tests fail: ['button at Rect.fromLTRB(0.0,0.0,48.0,48.0)
                    tooltip="Formatting"']
- semanticLabel: 'New note' on the notes list's FAB
  → 1 test fails:  ['button at Rect.fromLTRB(0.0,0.0,56.0,56.0)
                    tooltip="New note"']
```

## Corrections to the plan, and why

- **The passphrase screen's show/hide is per-row, not verbatim.** The plan
  files it under "takes its tooltip verbatim" on the ground that every
  control outside the named per-row list "appears once on its screen".
  `_SecretField` is built up to three times on `PassphraseScreen`
  (`passphrase_screen.dart:227,238,245`), so a screen reader would hear
  "Show" three times with nothing saying which field. It names its field,
  which is the rule the task settled and the third acceptance criterion.
- **`tap_bar_until` is replaced, not simply deleted.** Its three callers
  each need the same retry-and-require contract, minus the geometry.
  `tap_control_until` takes a `locate` callable and is the same function
  with the bar and the index taken out; the plan's "a lambda over
  `find_labelled`, not new machinery" is honoured in that no lookup
  machinery is new.
- **`HEADING_1 = "H1"` in `golden_path_check.py` had to change too.** The
  plan does not mention it. The check finds the markup strip's H1 button by
  that name and asserts on its `selected` state; giving the button the name
  the acceptance criteria ask for ("Heading 1") would have left that lookup
  finding nothing. The constant now holds what the control announces.
- **Three sync-icon tests were reaching into `Icon.semanticLabel`.** With
  the sentence on the button's semantics value there is no `Icon` field to
  read, so they now assert against the tree — which is the contract, and
  what the repository's own testing rule asks for.

## The on-device run was possible after all

The plan lists "`adb devices` currently lists none on this machine" as the
executor's first blocker. An emulator was attached and the stack was
answering on `:8080`, so the run was made rather than the task being
blocked at step 12. It passed end to end, and a `uiautomator dump` of four
screens shows no button with an empty `content-desc` and no `NAF` flag —
the numbers are in `50-result.md`.

## The guard belongs to a slice, and the pre-commit hook said so

`cairn arch check` refused the commit: `frontend/test/button_names_test.dart`
sat at the top of `test/`, which no frontend slice owns — only
`app_test.dart` and `account_bootstrap_test.dart` are named there, and both
are the composition root's. Every screen the guard walks is a `notes`
screen, and it imports nothing outside what that slice may reach, so it
moved to `frontend/test/notes/button_names_test.dart` rather than the
registry being widened for it. `frontend/CLAUDE.md` names the new path.

The plan wrote the guard's home as `frontend/test/…` and left the path
open, so this is filling that in rather than a correction.

## The mechanism was in the wrong file, and review said so

The first version put the whole finding — the `setTooltipText` mechanism,
the shape that splits the node, the per-row rule — into
`frontend/CLAUDE.md`'s accessibility section: fifteen lines, about 1 KB, on
an 11 KB file that is loaded into every frontend session whether or not the
work touches a control.

That is the case `doc/architecture/traps/schema.yml` was written against —
"prose collected per component, in a file every agent loaded and almost none
needed" — and the root `CLAUDE.md` says a surprise goes in a `trap:` block
that `cairn context <path>` hands to the next reader. So the rule stayed in
`CLAUDE.md` as one bullet and the mechanism became a trap on
`frontend/doc/architecture/layers.md`, beside the two other client-wide
traps that belong to no feature page.

**`**` in a trap's `binds` matches more than it looks like it does.**
`frontend/lib/**/presentation/**` came back on
`frontend/lib/notes/data/label_repository.dart`, which is neither a
presentation file nor a path that glob should reach. The binding is the four
`presentation/` roots written out, which is what every ADR in this
repository does and what `cairn context` then answers precisely: 1 on a
presentation file, 0 on a `data/` or `domain/` one.
