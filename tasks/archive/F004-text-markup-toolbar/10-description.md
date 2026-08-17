# Text markup toolbar over AppFlowy's built-ins

# Abstract

No way to format text from the UI

# Context

There is no way to format text from the UI. appflowy_editor already supports
the transforms; nothing exposes them, and ADR-0006 keeps the editor, so this
is styling and command wiring rather than editor work.

# Goal

The underlined-A button replaces the bottom bar with a horizontally
scrollable markup row - H1, H2, Aa, then bold, italic, underline and
clear-formatting - with a fixed X on the right that closes it. Scope is
exactly what appflowy_editor already supports through its own transforms;
anything needing a new node type waits for its own item.

# Acceptance Criteria

- The markup row opens over the bottom bar and the fixed X restores the bar.
- H1, H2, Aa, bold, italic, underline and clear formatting all work through
  appflowy_editor's own APIs.
- Button states reflect the current selection's styles.
- Applying bold to a selection changes the document and survives a save and
  reopen, proven by a widget test.
- Nothing in the item introduces a new node type.

# Evidence

- ADR-0006
- pubspec.yaml appflowy_editor ^6.2.0
