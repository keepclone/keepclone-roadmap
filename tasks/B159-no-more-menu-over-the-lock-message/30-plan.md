# Plan: B159 — do not open the More menu over the locked editor's message

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| The stamp read locks the editor: sheet or no sheet? | No sheet. The lock's sentence stands alone | Every sheet entry would only repeat the sentence (`_trash`, `_openLabels` check `unreadable`); B142's rule: what follows a lock does not contradict it | Open the sheet greyed, the sentence as its heading: a second way of saying the lock, used nowhere else |
| More on an editor already locked after its first draw | Greyed; a tap says the lock's sentence through `onDisabledTap`, as Pin, Archive, Add and Colour do | `editor.md` lock section: "a tap on the note or a greyed control says it again"; one rule for every control, and no stamp read is sent to a core that will refuse it | Keep More live and only skip the sheet after the read (today's extra read stays) |
| More before the first draw (`_CouldNotOpen`, or not yet read) | Unchanged | It is `B140`'s (Delete before the first read) | Grey it there too: widens into `B140` |

## Analysis (at 688e613c)

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  157      More: onPressed: finishing ? null : _openMoreSheet; onDisabledTap: null
  218-223  _openMoreSheet: heading = _heading(await readStamps(), now());
           only context.mounted is checked, then showModalBottomSheet
mobile/lib/notes/editor/note_editor_screen.dart:
  826-829  _readStamps: await _editor.readAgain() ?? _editor.note
  553-556  _onDisabledTap: _sayWhyLocked when trashed, or isOpen && unreadable
  292-304  _followTheLock: says the lock's sentence once when it lands
mobile/lib/notes/editor/open_note_editor.dart:
  1921-1933 readAgain: CoreRefused -> null (no lock); any other throw ->
            _inTrouble (locks, notifies) -> null
```

Still real: a `CoreUnavailable` on the stamp read locks the editor,
`_followTheLock` says the sentence, then the sheet opens over it. No
other task fixes it; `B139` (sheets already open when the lock lands)
and `B140` (Delete before the first read) touch neighbouring paths.

## Implementation strategy

- `EditorBottomBar` learns whether the editor is locked (a `locked`
  flag, or the same meaning under another name). More is greyed when
  `finishing || locked`; its disabled tap answers `onDisabledTap` only
  when locked (finishing stays silent, as today).
- The screen passes `locked: _editor.isOpen && _editor.unreadable`.
- `readStamps` can answer "the read locked the editor; open nothing"
  (e.g. a nullable answer). `_readStamps` answers that when
  `_editor.unreadable` is true after `readAgain`; a `CoreRefused` read
  (null, no lock) still falls back on the drawn note.
- `_trash` and `_openLabels` keep their `unreadable` guards: a sheet
  left open when a lock lands is `B139`'s.

Rejected: checking the lock inside the stateless bar after the await
(its `locked` field is the stale build's); a sheet greyed entry by entry.

## Files to modify

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart: More's enablement, readStamps' answer
mobile/lib/notes/editor/note_editor_screen.dart: pass the lock; _readStamps
mobile/test/notes/editor/note_editor_screen_test.dart: new tests; the two
  lock tests that open the sheet on a locked note change their claim
mobile/doc/architecture/editor.md: the lock section ("so do the more
  sheet's Delete and Labels") and "The more sheet says when the note last moved"
```

## Task checklist

1. Red first: the stamp read answered `CoreUnavailable` after the draw;
   a tap on More leaves no sheet and the lock's sentence on screen.
2. Grey More on a locked, drawn editor; skip the sheet after a locking read.
3. Rewrite "the more sheet's Delete says the lock…" and "…Labels says
   the lock…" (test file :267, :282) to the new claim: a tap on More
   on a locked note says the lock and opens nothing, sending no read.
4. Doc, then the toolbox rows.

Claims the tests must prove (fakes refuse what the real core refuses;
`_Note.stops` throws `CoreUnavailable(stopped)` per command):

- a stamp read that throws `CoreUnavailable` opens no sheet; the lock's
  sentence is on screen. Red at the base.
- a stamp read refused `CoreRefused` (e.g. `Internal`) opens the sheet,
  headed from the drawn note's stamp. Already partly covered; keep green.
- a drawn editor already locked: More is greyed, a tap says the lock's
  sentence, and no `Note` read is sent for it.
- a trashed, unlocked note's More still opens Restore / Delete forever.

## Boundaries

- Do not change More, `_trash` or the sheet before the first draw:
  `B140`'s.
- Do not close or guard sheets already open when a lock lands: `B139`'s.
- Do not touch `readAgain` or the lock's causes in `open_note_editor.dart`.
- No core or message change; mobile only.
- Shared files with the editor-lock tasks being prepared now (`B139`,
  `B140`, `B141`, `B153`): `note_editor_screen.dart`,
  `editor_bottom_bar.dart` (`B140`, which its preparer proposes to fold
  into `B141`, may touch More), `note_editor_screen_test.dart`, and
  `editor.md`'s lock paragraph "A tap on the note or a greyed control
  says it again …", which `B139` rewrites too. Whoever lands second
  rebases; no order is required.

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: a core that stops after the draw cannot be produced on
a device by hand.

Assumptions to check before the first edit:

- `_openMoreSheet` is the only caller of `readStamps`.
- `EditorBottomBar` is built only in `note_editor_screen.dart` `_strip`.
- Only the two tests named in step 3 open the more sheet on a note
  locked by `unreadable`.

## Risks

- A lock landing from elsewhere (a reconcile) during the stamp read
  also skips the sheet. Intended: the lock has said why.
- `_onDisabledTap` on a note both trashed and locked says the trash's
  sentence, as every other greyed control does there today.
