# Say in the editor page that a read-only note's text stays selectable

# Abstract

`doc/differences-from-keep.md` records that a trashed or frozen note's
text can be selected, where Keep's cannot, and cites
`mobile/doc/architecture/editor.md` for it. The editor page says the
fields turn read-only; it never says they stay selectable, and no
widget test pins that they do. A change to the fields could take the
selection away with nothing failing and no page saying it was meant.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 4:
"A sentence and a widget test"). The behaviour is shipped; the gap is
the page and the pin, so v2.1.

```yaml
the claim, on F117's branch (845a04b4):
  doc/differences-from-keep.md:103-110 "A trashed or frozen note's text
    can be selected": this app can have a conflict copy whose text is
    worth rescuing; "The editor's fields turn read-only there, not
    unselectable ([editor.md](../mobile/doc/architecture/editor.md))"
the page, at 0607bb0f:
  mobile/doc/architecture/editor.md:556-611 "A note in the trash is
    locked by the read that says so": "the fields' readOnly is its
    negation"; "live to trashed takes the focus off every field"; no
    word on selection
  editor.md:478-489 (the finishing way out): "the fields and rows turn
    read-only" - the same silence
the code, at 0607bb0f:
  mobile/lib/notes/editor/note_editor_screen.dart:579 readOnly =
    !_editable; passed at :604-633
  mobile/lib/notes/editor/note_body_field.dart:30,
  note_title_field.dart:79, widgets/checklist_row.dart:92-214 readOnly
the tests: mobile/test/notes/editor/note_editor_screen_test.dart reads
  selection on a live note only
```

# Goal

The editor page says a read-only note's fields keep their selection,
and why (a conflict copy's text is worth copying off the device), and
a widget test fails if they stop.

# Acceptance Criteria

- `mobile/doc/architecture/editor.md`'s lock section says the fields
  turn read-only but stay selectable, with the reason, where
  `differences-from-keep.md`'s link lands.
- A widget test opens a trashed note, selects a range of its body (and
  title, and a checklist row's text if the fields differ) and finds
  the selection held, and nothing sent to the fake core.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 4
- `doc/differences-from-keep.md:103-110` at 845a04b4
- `mobile/doc/architecture/editor.md:478-489, 556-611`
- `mobile/lib/notes/editor/note_editor_screen.dart:579-633`
