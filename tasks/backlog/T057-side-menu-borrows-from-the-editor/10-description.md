# Stop the side menu borrowing a widget from inside the editor

# Abstract

The notes list's side menu draws its not-yet-built entries with a small
widget that lives inside the editor's code, and the list's declared
dependencies were widened to allow that import. The rule written one
line below says the editor may be reached only through its screen, so
the architecture check passes while that rule is broken. The widget only
says why a control is disabled and has nothing of the editor's; it sits
there because the editor needed it first.

# Context

```yaml
mobile/lib/notes/list/widgets/notes_drawer.dart:5
  import '../../editor/widgets/say_why_disabled.dart';
mobile/doc/slices/list/meta.yml:20-23
  the editor dependency's via: note_editor_screen.dart, and
  say_why_disabled.dart added beside it
mobile/doc/slices/list/meta.yml:26
mobile/doc/slices/app/meta.yml:14
  "the port is the screen and nothing under it" - the same sentence in
  both registries
```

`cairn arch check` passes, because the registry was widened rather than
the import removed. That is the failure mode a declared port has: the
declaration is the check, so a second entry turns a violation into a
rule.

The widget itself is small and says why a control is disabled. Nothing
about it is the editor's; it ended up there because the editor needed
it first.

# Goal

The drawer draws its disabled tiles without importing anything from
under another slice's screen, and the registry says only what the rule
allows.

# Acceptance Criteria

- `say_why_disabled.dart` lives somewhere both slices may reach, or
  each slice has what it needs.
- `mobile/doc/slices/list/meta.yml` lists one port for the editor
  again: the screen.
- `cairn arch check` is clean, and passes for the right reason.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — the editor's `say_why_disabled` widget is reached
  across slices
- `mobile/lib/notes/list/widgets/notes_drawer.dart:5`
- `mobile/doc/slices/list/meta.yml:20-26`
- `mobile/doc/slices/app/meta.yml:14`
