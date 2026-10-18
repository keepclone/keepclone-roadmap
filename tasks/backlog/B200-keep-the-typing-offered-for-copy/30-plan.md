# B200 plan

Prepared 2026-10-18 at main `24386b0e` (the files named here are the
same at `08e5928e`). Mobile only: no core, message or binding change.
Every open question is closed by a default below; none carries a
signal. ADR-0043 r6 ("A character a person typed is never silently
lost") is what this task makes true; no ADR changes.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | The offer becomes a banner on the app's messenger (`showMaterialBanner`): the same sentence, with Copy and Dismiss. It stays until one of the two is pressed. | No code in the app shows or removes a messenger banner. So none of the 16 `removeCurrentSnackBar` call sites, in 8 files across 4 slices, has to change, and a future sentence cannot take the offer either. A banner is Material's form for a message that waits for the person. | Keep the snack bar and make every other sentence wait while it stands: 16 call sites in the editor, list, labels and sync slices, each one a place to forget. Or draw the offer inside the editor: see 2. |
| 2 | The offer follows the person after the editor closes, onto the list, the copy review or another editor, as the snack bar does today. | Leaving is not dismissing. After a fork reset, the place to paste is often the copy the core kept, which is on another screen. | The offer is drawn inside the editor and goes with it. Back would then drop the typing without a word, and so would a gone note or the open phase ending. |
| 3 | Copy hands over one line per place: a place is a run of inserts each starting where the one before it ended. The title's places come before the body's, as today. | A paste shows the person each piece apart, with no invented marker. A single run comes back exactly as today. | A blank line between places, so a typed return and a new place look different. Or one string, as today (`!!`). |
| 4 | Deletions in the burst are still not applied to what is handed over. A corrected typo comes back with the typo, and the text typed after it starts a line of its own. | How much a backspace removes is the core's decision (P001). A shell guess could cut a character in half. More is handed over, never less. | Apply a backspace at a place's end by dropping its last character. Exact for plain letters, wrong for an emoji made of several characters. |
| 5 | A burst that only deleted is said as today: a snack bar, no Copy. | There is nothing to lose, and a banner that stays for nothing to copy would be a nuisance. | The banner with Dismiss only. |
| 6 | A second offer while one stands waits behind it, and shows once the first is copied or dismissed. Each banner keeps its own typing. | Showing a banner queues it, so nothing is lost and no merge rule is needed. | Merge the two into one offer: needs a rule for the order of two bursts. |
| 7 | Copy closes its banner only once the clipboard took the typing. A clipboard that refuses is logged, without the text, and the banner stays. | Today a failed copy loses the typing ("the sentence is already gone with its action"). The banner still standing tells the person to try again. | Close at the tap and say the failure in a sentence. That is a new sentence in a v2.1 fix. |
| 8 | The banner's words: the sentence unchanged; buttons "Copy" and "Dismiss". | Copy is today's word. Dismiss is Material's word for a banner's way out. | "Got it" (the copy review's word), or a close icon. |

## Analysis

### What the code does today (24386b0e)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  1127-1162 _burstSentAgain: a moved burst (or the bound) sets
            _unplaced = [_typedIn(title), _typedIn(body)], the empty ones
            dropped, joined by '\n'
  1187-1195 _typedIn: every InsertText / TitleInsert text, and '\n' per
            SplitLine, concatenated in the order sent; any other
            operation hands over ''
  422-426   takeUnplacedTyping: hands it over once
  30        _Sent = (operation, decidesCaret); the operations' offsets
            (`at`) are Unicode scalars (input/scalar_offsets.dart)
mobile/lib/notes/editor/note_editor_screen.dart:
  188       _sayWhatCouldNotBePlaced listens to the editor
  413-418   takes the typing once and calls sayTypingCouldNotBePlaced
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  182-199   sayTypingCouldNotBePlaced: removeCurrentSnackBar, then a
            SnackBar; Copy when typed is not empty (persists: it has an
            action)
  201-208   _copy: Clipboard.setData; a failure is logged
```

So the snack bar holds the only copy of the typing. Every other sentence
in the app removes the current snack bar before it shows its own, and
the typing goes with it (the Context's call-site list).

Two places in one burst: rows `milk`, `bread`, `eggs`, a "!" typed at
the end of row 0 and one at the end of row 2. The refused operations are
`[Insert 4 "!", Insert 16 "!"]`, and `_typedIn` gives `"!!"`. Under
default 3: Insert 4 opens a place that ends at 5; Insert 16 does not
start at 5, so it opens a second place. The hand-over is `"!\n!"`. A run
`[Insert 8 " ", Insert 9 "a", Insert 10 "n"]` is one place, `" an"`.

### What the person sees after the change

```text
SD  a moved burst, then the note trashed on another device

 person            editor screen                    app messenger
  types "!"  ──▶   read: the note moved
                   sayTypingCouldNotBePlaced ─────▶ banner: sentence,
                                                     Copy · Dismiss
                   trash elsewhere: sayItWasMoved─▶ snack bar replaced
                   ToTrash                           (the banner stands)
  back       ──▶   route pops                       banner over the list
  Copy       ──────────────────────────────────────▶ clipboard "!",
                                                     banner goes
```

### Flutter's messenger banner (3.41.9, the pin in `mobile/.fvmrc`)

- `showMaterialBanner` queues a banner behind the current one. It never
  times out, and is announced as a live region with a dismiss action
  (`material/banner.dart:443-450`).
- **The controller's `close()` asserts that its banner is the current
  one** (`material/scaffold.dart:520-521`), and `removeCurrentMaterial
  Banner` after an await can remove a different, queued banner. Which
  banner a Copy or a Dismiss takes away is a claim to prove (default 6).
- The banner is drawn by every root `Scaffold` under the messenger, as a
  snack bar is. It is placed above the body, so on a locked note the
  `Listener` in `_takingTaps` does not catch taps on it.

## Implementation Strategy

1. `say_why_disabled.dart`: `sayTypingCouldNotBePlaced` shows a
   `MaterialBanner` on the messenger when `typed` is not empty, with
   Copy and Dismiss. It keeps today's snack bar when `typed` is empty.
   Take the messenger when the banner is shown: Copy and Dismiss are
   pressed after the editor's context is gone. Copy closes its own
   banner only after `Clipboard.setData` answers (default 7). The
   sentence's words do not change.
2. `open_note_editor.dart`: `_typedIn` returns one line per place
   (default 3), counting `at` against the end of the place so far in
   scalars (`scalarLength` from `input/scalar_offsets.dart`), never in
   UTF-16 units. A `SplitLine` at the end of a place continues it, as
   `'\n'`. Deletions and other operations open no place and end none
   (default 4). `_burstSentAgain` keeps joining the title's lines before
   the body's.
3. Doc comments: `takeUnplacedTyping`, `_typedIn`, `_burstSentAgain`'s
   "kept for the screen to hand over", `_sayWhatCouldNotBePlaced` and
   `sayTypingCouldNotBePlaced`. Each says what is true now, with no
   narration.
4. `mobile/doc/architecture/editor.md`: the "it is not:" entry
   (~361-368: Copy and what it hands over) and the paragraph "The
   sentence is the only copy once the field is drawn" (~409-412). The
   heading becomes a claim that is now true, for example "The typing
   stays offered until the person copies or dismisses it". Say why a
   banner and not a snack bar: no sentence removes a messenger banner.

Shapes rejected on the way: see the veto table's last column. One more:
re-showing the snack bar whenever another sentence removes it, read off
its `closed` reason. It changes no call site, but the offer then sits
hidden behind each later sentence, and the code is a loop that relies
on the order in which a future completes.

## Files to Modify

```yaml
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayTypingCouldNotBePlaced and _copy: the banner, Copy, Dismiss
mobile/lib/notes/editor/open_note_editor.dart:
  _typedIn: one line per place; the doc comments in step 3
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayWhatCouldNotBePlaced's doc comment only, if its words no longer
  hold
mobile/test/notes/editor/note_editor_screen_test.dart:
  the group "typing the note moved under is said, and handed over"
mobile/test/notes/editor/open_note_editor_test.dart:
  the group "a keystroke refused for a view the core no longer holds is
  kept": the places claims
mobile/doc/architecture/editor.md:
  the two passages in step 4
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the claims below as tests; run them at the base and record
   which are red.
3. Steps 1-2 of the strategy.
4. Steps 3-4.
5. The gate; record each red claim's mutation in `40-log.md`.

Claims each test must prove. The executor picks the mutation. Widget
claims drive the real `NoteEditorScreen` over the shared fake core
(`test/support/`, T117); the fake refuses a retired view as the core
does (T083), as the existing group already stages it.

```yaml
screen (note_editor_screen_test.dart):
  a later sentence leaves the offer: after the moved-burst offer, the
    note is trashed on another device (the trash's sentence), and Copy
    still puts the typing on the clipboard. Red at the base
  a greyed control's reason or the lock's sentence leaves it too (at
    least one of the two). Red at the base
  the offer outlives the editor: back from a pushed editor, and the
    screen beneath still offers Copy, which still hands over the typing
  Copy hands it over and the offer goes; Dismiss takes the offer away
    and the clipboard gets nothing
  a second moved burst while the first offer stands: both typings are
    reachable, one after the other; neither Copy nor Dismiss of the
    first takes the second
  a clipboard that refuses (the platform channel throws) leaves the
    offer, and a second Copy still hands the typing over
  kept as they are: the delete-only burst is said without Copy; the
    trash's sentence instead of this one for a note now in the trash;
    the first test's ' an'
editor (open_note_editor_test.dart):
  two places in one field come back one line each: the checklist rows
    0 and 2 burst, moved, hands over "!\n!". Red at the base ("!!")
  two places in the body, the second before the first ("!" at the end,
    then "X" at 0), moved: "!\nX", in the order typed
  a run is one line: today's ' an' and 'he' expectations still hold
  the title's places come before the body's: today's '!\n?' still holds
  a run with a character of more than one UTF-16 unit (an emoji) is
    still one place
```

## Boundaries

- **No other sentence changes.** None of the 16 `removeCurrentSnackBar`
  call sites in `mobile/lib/` is edited, and no sentence's words change:
  the offer leaves the snack bar instead.
- **The sentence's words stay** as they are. The bound's case, where
  the note did not move, is `B201`'s (backlog, v2.1, the same function).
  Do not split that case here.
- **`_burstSentAgain`'s decisions do not change**: which bursts are sent
  again, which are handed over, the bound (`_resentAgainst`), the lock
  and gone guards. Only what `_typedIn` returns changes.
- **`takeUnplacedTyping` stays take-once.** The banner holds the typing;
  the editor's state does not grow a second copy.
- **No core, message or binding change**: nothing under `core/`,
  `mobile/packages/`, `mobile/lib/core/`.
- **No other slice is touched**: `mobile/lib/sync/`,
  `mobile/lib/notes/list/`, `mobile/lib/notes/labels/`. The banner is
  shown from the editor slice, on the app's messenger.
- **No log line carries the typing** (mobile/CLAUDE.md, Logging). The
  clipboard failure is logged by its case, as today.
- **Nothing new a person can do** (v2.1). Copy exists today, and
  Dismiss replaces the swipe that dismisses today's snack bar.

## Definition of done

Product checks (doc/toolbox.md, mobile/CLAUDE.md):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree at 24386b0e. The executor checks them before
the first edit:

- `sayTypingCouldNotBePlaced` has one caller,
  `note_editor_screen.dart`'s `_sayWhatCouldNotBePlaced`.
- Nothing under `mobile/lib/` calls `showMaterialBanner`,
  `removeCurrentMaterialBanner`, `hideCurrentMaterialBanner` or
  `clearMaterialBanners`. Every `MaterialBanner` there is a widget drawn
  in a screen's own body.
- `_typedIn` is called only from `_burstSentAgain`. It reads only
  `InsertText`, `TitleInsert` and `SplitLine` as typing; every other
  refused operation it is given hands over nothing.
- An operation's `at` is counted in Unicode scalars.
- The screen test's helpers `_clipboardOf`, `_trashElsewhere`,
  `_lockElsewhere` and `_pumpPushed` exist, and `_Host` is a `Scaffold`.
- `B201` has not landed. If it has, the sentence it chose stays as it
  is, and only its form moves to the banner.

## Risks

- **A stale offer on a later screen.** The banner says "This note
  changed while you typed" over the list or another note until it is
  dismissed. That is true of today's snack bar too. What would show it:
  a report that the sentence confused someone on another screen.
- **The open phase ending** (signed out, the account closed) leaves the
  banner over the connect screen. The typing is the person's own, on
  their own device, and is not shown, only offered. Recorded, not
  handled.
- **Closing the wrong banner** (Flutter's `close()` assert, above). The
  second-offer claim is what shows it.
- **A merge with `B201`** in `sayTypingCouldNotBePlaced` and the
  editor.md trap. The conflict is in the text only.
- **More is handed over than stands** (default 4): a corrected typo
  comes back with the typo. Nothing is lost.
