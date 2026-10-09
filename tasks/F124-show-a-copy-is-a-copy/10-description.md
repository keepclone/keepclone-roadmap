# Show on a copy's card and in the editor that it is a copy

# Abstract

When sync keeps a copy of a note, the app says so in a banner over the
list. After *Not now* hides that banner, nothing on screen says which
of two near-identical notes is the copy: the cards look the same, and
the copy's editor says nothing either. A person can then edit or trash
the wrong one, or never find the review that would settle it.

# Context

How a copy comes about today (main at `1080c0f9`):

```yaml
made:
  horizon: this device came back further behind than the account
    keeps history (ADR-0040); its edit becomes a new note
  deleted_elsewhere: another device deleted the note for good while
    this device still owed an edit of it (ADR-0013); the edit becomes
    a new note, and the original no longer exists
  where: core/crates/keepclone-sync/src/fork.rs
the copy's own document:
  forked_from: id of the note it was copied from (synced, permanent)
  copy_cause: horizon | deleted_elsewhere (synced, permanent)
  read by: nothing - no message carries either today
the notice: one row per copy, kept only on the device that made it,
  until the person answers the review (ADR-0027, revision 2026-09-24:
  "the review's marking is the notice this device keeps, and every
  outcome ends it")
  message: Notice { note_id, copy_id, cause }
what the person sees:
  list: a banner over the notes - Review, or Not now (hides it for
    now; it comes back at the next launch, and the notice stays)
  review: compares the two and offers Keep both / Keep the copy /
    Keep the note, or Got it and Restore the note when the original is
    gone or in the trash (B123, B124, B125, B150)
  sync screen: the same banner (B134)
  card: nothing. Card has no copy field
  editor: nothing. Note has no copy field
```

The old client (`frontend/`, a frozen reference) marked a copy on its
card and in its editor while the copy waited for review: an icon before
the title on both notes' cards, and a strip in the editor with a button
to the review. This task brings that back on the new client. The look
is open; the fact on screen is not.

Google Keep has no kept copies. It merges edits from two devices
without saying anything. From memory and unverified, Keep's web app
has at times shown a note-level conflict state; nothing in Keep that we
can check marks a note as a copy of another. What Keep does show on a
card is a fact about the note as a chip at its foot (a reminder, the
labels), and the same chips under the note in the editor.

Decided (under the v2.1 lead, open to veto in `30-plan.md`):

- The mark lasts as long as the notice. Once the review is answered in
  any way, the mark goes, as the banner does. That follows ADR-0027's
  2026-09-24 revision. The copy's own `forked_from` and `copy_cause`
  are permanent and synced. A mark built on them would stay after *Keep
  both*, which says "both stay as separate notes".
- Only the device that kept the copy shows the mark, because only it
  holds the notice (ADR-0027 §4: the person who was there is the one
  told).
- Both cards are marked: the copy's says it is a kept copy, the note's
  that a kept copy exists. The old client marked both, and an old
  client feature is never dropped; the look may change, the fact shown
  may not (lead's decision of 2026-10-09, plan row V3).
- From the copy's editor the person can open the note it was copied
  from, while that note is still in the account. This is the half of
  the review the editor was missing, as the old client had it. It is
  not a new ability: the note is already reachable from the list and
  is shown in the review.
- The look is shown to the maintainer as rendered frames before it is
  settled.

# Goal

On the device that kept a copy, until the person answers its review,
the copy says it is a copy wherever it is seen: on its card and in its
editor. The editor also leads to the note it was copied from.

# Acceptance Criteria

- While a copy's notice stands, its card shows a mark that says it is a
  kept copy, and the card of the note it was copied from shows that a
  kept copy exists. This includes after *Not now*. Every other note
  shows no mark.
- Once the review is answered (*Keep both*, *Keep the copy*, *Keep the
  note*, *Got it*, *Dismiss this notice*), the copy's card shows no
  mark. An undo from the trash does not bring it back.
- The copy's editor says it is a kept copy, in words true of its cause.
  If the copy was made because this device was away too long and the
  note it was copied from is still in the account, the editor offers to
  open that note. A copy whose original is gone offers nothing to open.
- The card's predicted height still equals its drawn height exactly
  with the mark, as ADR-0031 §5 requires.
- The core answers the mark: `Card` and `Note` carry it for a copy
  whose notice stands, and nothing for any other note. No shell works
  it out on its own.
- The maintainer has frames of the mark, in light and in dark, on the
  list and in the editor.

# Evidence

- `core/crates/keepclone-core/src/application/messages.rs` — `Card`,
  `Note` (no copy field), `Notice`, `NoticeCause`
- `core/crates/keepclone-core/src/application/rows.rs` — the notices
  read from the ledger, and only there
- `core/crates/keepclone-document/src/copy.rs` — `mark_as_copy` writes
  `forked_from` and `copy_cause`, which nothing reads
- `mobile/lib/sync/sync_presence.dart` — *Not now* hides a notice for
  this run only
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart`
  (`_CopyMarker`) and `.../note_editor/note_editor_screen.dart`
  (`_CopyStrip`) — the old client's marks
- `ADR-0027` (2026-09-24 revision; r5, "a labelled copy in the notes
  list"), `ADR-0031` §1 and §5, `ADR-0040`, `ADR-0013`
