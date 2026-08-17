# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Two pieces. Render the note's labels at the bottom of the editor's scroll
container, directly under the body, with tapping one opening the
label-selection screen - the same route the more menu uses - and no
add-label field by default. Then the inline picker: typing # opens an
in-place card listing existing labels, filtered case-insensitively as the
user keeps typing (use T011's namesMatch and compareNames), tapping one
completes the text and attaches the label, and when nothing matches the
first row is a create entry carrying the typed text verbatim. Handle #
mid-word and dismissal. Run `fvm flutter analyze` and `fvm flutter test`.
