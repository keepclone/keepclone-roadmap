# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Add the markup toolbar: the underlined-A button replaces the bottom bar with
a horizontally scrollable row - H1, H2, Aa, bold, italic, underline, clear
formatting - with a fixed X on the right that closes it and restores the
bar. Use appflowy_editor's own transforms and toggled-style APIs; the scope
is strictly what the editor already supports, and anything needing a new
node type is out of this item. Reflect the current selection's styles in the
button states. Widget-test that applying bold to a selection changes the
document and survives a save and reopen. Run `fvm flutter analyze` and `fvm
flutter test`.
