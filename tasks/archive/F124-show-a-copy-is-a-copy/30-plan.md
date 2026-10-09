# Plan: mark a kept copy on its card and in its editor

Core and `mobile/`. **The core's messages change**, so the Flutter
binding is regenerated. `T043` changes `messages.rs` too and is in
review: branch from a `main` that carries it, or rebase onto it before
regenerating. `api.rs` and the generated halves are a serial merge
point (`core/doc/architecture/bindings.md`). **No stored shape
changes**: no document field, no table, no wire field. The server sees
nothing new.

## Open to veto

| # | Decision | Default | Why |
|---|---|---|---|
| V1 | What the mark follows | The notice ledger: marked while a notice names the note as its `copy_id` | ADR-0027 (2026-09-24): the marking is the notice, and every outcome ends it. Rejected: `forked_from`/`copy_cause` in the document. They are permanent and synced, so the mark would stay after *Keep both*, and clearing them is a write that revision declined |
| V2 | Which devices | Only the one holding the notice | Only it has one. ADR-0027 §4: the person who was there is told |
| V3 | Which card | Both: the copy's card says it is a kept copy, the original's that a kept copy exists (lead's override of the preparer's "copy only"; the words are the executor's, the look negotiable, the frames show both) | The old client marked both cards, and the rule is that an old client feature is never dropped; the look may change, the fact shown may not. While the notice stands the original's card is the one the person goes looking for |
| V4 | The card's look | A chip reading `Kept copy`, first in the label strip, filled with the scheme's `secondaryContainer`, its outline the fill's colour at the label chip's width, so its box is a label chip's box. It sits outside the three-entry label budget | Keep shows facts about a note as chips at the card's foot (reminders, labels). The fill tells it from an outlined label chip. The strip is already measured run by run, and `labelChipSize` already predicts this box. Rejected (drawn in the frames as the alternative): one line under the title |
| V5 | Is the card's mark a control | No. A tap on the card opens the editor, as on any card | The editor is where the way to the original is. A second tap target on a card is what the old client had and what `F050` took off cards |
| V6 | The editor's look | One line under the title, in `bodySmall`, `onSurfaceVariant`, with a text button `Open the note` at its end when there is a note to open | The old client's strip, made smaller. Under the title is where it is read before the body |
| V7 | Where `Open the note` goes | The original's editor, pushed over the copy's; back returns to the copy | The editor may not reach `sync/` (B134), so not the review. Reaching the original is the missing half of the review, not a new ability: the note is in the list and in the review already |
| V8 | The wire shape | `Card.copy_notice: Option<CardCopyNotice>` with two variants, `KeptCopy` and `HasKeptCopy` (or a shape of the same meaning the executor finds cleaner; a bool no longer carries V3); `Note.copy_notice: Option<CopyNotice>`, `CopyNotice { cause: NoticeCause, note_id: Option<String> }`. `note_id` is set while the account holds that note, the trash included | ADR-0031: a card carries only what a shell draws, and the card draws one word for both causes. The editor needs the cause for its words and the id for its button. `note_id` and `cause` keep the names `Notice` gives them |
| V9 | Where the mark is drawn | Everywhere the card or the editor is: every list view, the trash, a locked (trashed) editor | One rule. Reading the other note is not writing either |
| V10 | The words | Card: `Kept copy`. Editor, `horizon`: "A copy kept because this device was away too long to merge its edit." Editor, `deletedElsewhere`: "Kept because the note was deleted on another device while this one had changes." Button: `Open the note` | Plain, one sentence each, true of each cause. `The note` is the review's own name for the original |

## Analysis

```yaml
core/crates/keepclone-core/src/application/cards.rs:
  card_of: the one place a Card is built; reads the note and the
    pictures' standing handed in, once per answer
core/crates/keepclone-core/src/application/editor.rs:
  read_note / note_of: the one place a Note is built; already reads the
    pictures' standing per read
core/crates/keepclone-core/src/application.rs:
  reproject / follow: a view re-places only notes written since it was
    drawn. Reading::serves walks every note instead when the pictures'
    standing moved. AcknowledgeNotice writes no note, so today a card
    would keep a stale mark after Keep both, Got it or Dismiss
  notes_written: which notes raise NoteChanged per command
core/crates/keepclone-core/src/application/rows.rs:
  notices / acknowledge_notice / notice(): the ledger as messages;
    a cause this build does not know is in no list
mobile/lib/notes/list/widgets/note_card.dart: NoteCardGeometry,
  _TextRows, _LabelStrip (play icon first, then up to three entries)
mobile/lib/notes/list/layout/note_card_metrics.dart: _textHeight,
  _stripHeight (RenderWrap's own arithmetic), memo keyed by Card
  instance
mobile/lib/notes/editor/note_editor_screen.dart: NoteTitleField
  (~743), NoteLabelChips under the body (~778)
mobile/test/support/fake_core_client.dart: the one fake of the core;
  it must answer the mark from its own notices
```

## Phases

1. **Core.** Add the V8 shape and its doc comments. Read the ledger
   once per answer, as the pictures' standing is read. Make an open
   view re-answer when the ledger moves. A lead, not an order:
   `Reading::serves` already compares the pictures' standing.
2. **Binding.** Rebase onto `T043`. Regenerate (`doc/toolbox.md`).
   Fix the Dart call sites. The fake core answers `copy_notice` from
   the notices it holds.
3. **Card.** Geometry constant(s), the chip, the metric. Extend the
   exact-height matrix (ADR-0031 §5).
4. **Editor.** The line and `Open the note`. The words live in the
   editor slice; the card's word lives beside `NoteCardGeometry`.
5. **Frames** (below). Write their path in `40-log.md`.
6. **Docs.** `core/doc/architecture/application-api.md` (the card,
   the note, the notices), `mobile/doc/architecture/notes-list.md` (the
   strip's first entry), `mobile/doc/architecture/editor.md`,
   `mobile/doc/architecture/sync.md` (the mark ends with the notice),
   ADR-0027's `built_note` (a fact, no decision text).

## Claims the tests must prove

The executor picks the mechanism and the mutation for each.

```yaml
core:
  - a view's card for a copy whose notice stands carries the mark; the
    original's card and an ordinary note's carry none
  - after AcknowledgeNotice an open view raises a ViewChanged covering
    the copy, and the card read after it carries no mark
  - after KeepNote and a restore of the copy from the trash, no mark
  - Note for a horizon copy carries its cause and the original's id;
    with the original deleted for good, no id; a deleted_elsewhere
    copy carries its cause and no id; an ordinary note carries none
mobile:
  - the predicted height equals the drawn height with the mark, at the
    matrix's widths and text scales, with and without labels and the
    play icon
  - the list shows the mark on the copy and not on the original; after
    Not now it is still there; after Keep both it is gone
  - the copy's editor says its cause's sentence; Open the note opens
    the original and back returns to the copy; no button without an id;
    an ordinary note shows no line
```

## Frames for the maintainer

A throwaway widget test renders, at a two-column phone width, light
and dark:

- the list: a copy above its original, an ordinary note, a coloured
  copy, a copy with three labels and a play icon. Once with V4's chip
  and once with the line under the title.
- the editor: a horizon copy with its original, a deleted-elsewhere
  copy, a trashed copy.

```yaml
out:   artifacts-<sha>/   # sha: short commit the frames are drawn from
files: list-light.png, list-dark.png, editor-light.png,
       editor-dark.png, and the scratch test beside them, prefixed F124-
never: a golden file, a font, or the scratch test left under mobile/
```

`artifacts-*/` is in the task's `.gitignore`. A veto from a frame is a
follow-up task, not a reopening.

## Boundaries

- **No write to a note.** `forked_from` and `copy_cause` are neither
  read nor changed. `keepclone-sync` and `keepclone-document` do not
  change. The ledger's table does not change.
- **The editor reaches nothing under `mobile/lib/sync/`** (B134). It
  pushes its own screen.
- **The banner, the copy review and *Not now* do not change.** *Not
  now* still acknowledges nothing.
- **No other card row moves.** The title, the preview, the three-label
  budget and the play icon keep their rules.
- **`frontend/` is read only. `backend/` is not touched.**

## Definition of done

Product checks:

```bash
cd core   && cargo fmt --check
cd core   && cargo clippy --all-targets -- -D warnings
cd core   && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Plus the wasm build's row in `doc/toolbox.md` if
`core/doc/architecture/bindings.md` says a message change needs it.

Assumptions about the tree, to check before the first edit:

- `Card` is built only in `cards.rs::card_of`, and `Note` only in
  `editor.rs::note_of`.
- The ledger is read only through `Account::fork_notices`.
- `NoteCard` is built only in `masonry_section.dart` (twice) and
  `trash_view.dart`.
- The copy review builds no `NoteCard`.
- `T043` changes `messages.rs` and lands before this task's binding.

## Risks

- **A stale mark.** A view that does not re-answer after an
  acknowledgement leaves the chip up. The ViewChanged claim shows it.
- **The chip on a coloured note.** A filled chip may read poorly on
  some colours (see `B197`, `B198`). The coloured-copy frame shows it.
- **The prediction drifts.** The chip is measured as a label chip; a
  style that changes its box breaks that. The exact matrix shows it.
