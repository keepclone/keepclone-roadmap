# Spend less battery refreshing note lists while pictures sync

# Abstract

In an account with 10,000 notes, each picture this device uploads, and
each picture it learns the account deleted, rebuilds every open note
list from all 10,000 notes: 45-50 ms of work per list on a development
computer, though only the notes showing that picture can change. A
first sync on a new phone of an account where, for example, 200
pictures were deleted rebuilds two open lists 200 times, an estimated
20 s of work, and an action pressed during such a step waits behind it.
The cost grows with the account, so only the largest feel it.

# Context

## What this task was, and what T092 settled (2026-10-09)

T095 was filed from `F151` about the record pass: every page a first
sync pulled rebuilt each open list from every note, so with two lists
open a first sync of 10,000 notes took 9.9 s instead of 5.6 s (F151's
branch, `what_a_command_waits_behind_a_record_pass`). It listed four
options for the maintainer, never asked: as built, once at the drain,
throttled, or only the page's notes through `T092`'s projection from
what changed.
The figures it was filed on:

```yaml
a first sync, release, host, ms, median of 3 (fake server, no network),
F151's branch, tip 2e0e72f8:
                          the whole pass   its longest step   steps
  N = 1,000,  two views        496               54              12
  N = 1,000,  no view          436               43              12
  N = 10,000, two views       9857              162             102
  N = 10,000, no view         5563              101             102
```

`T092` (done 2026-10-09, main `4fcbb59f`) built the fourth option for
every write and every record step: migration step 0011 numbers each
written record (`changed_records`), and a view re-places only the
notes written since it was drawn. The list still follows each page,
and two open lists now add little to a first sync:

```yaml
a first sync, release, host, ms, median of 3 (load 2-5), T092's tip:
                          the whole pass   its longest step   steps
  N = 10,000, two views    7697-8062          136               102
  N = 10,000, no view      7407-8489          121-137           102
source: core/doc/architecture/application-api.md, "A command waits
  behind one step of a record pass, never behind the pass"
```

So the per-page part is done, with the behaviour "as built" (the list
fills page by page) and the cost of "only the page's notes". The
maintainer's choice is no longer needed: no option left trades the
list's behaviour for cost. `application-api.md` no longer carries "a
behaviour this page does not choose".

## What is left: a moved picture standing still walks every note

The other half of this task, folded in from `B171` on 2026-09-26, is
untouched: T092 left the transfer's walks as they were (its result,
"Changes", `blobs.rs`). A view still walks every note whenever the
pictures' standing moved — what this device owes the account, and
which pictures the account deleted that it holds no bytes for.

```yaml
core/crates/keepclone-core/src/application.rs (main 4fcbb59f):
  328-336  reproject's doc: "It walks every note instead when what it
           cannot place moved — a record that is not a note, the
           pictures' standing"
  768-772  Reading::serves: false when self.pictures != current.pictures
core/crates/keepclone-core/src/application/transfer.rs (main 4fcbb59f):
  63, 80   before = attachment_standing(), read ahead of each step
  176-179  pictures_moved: before != after
  199-203  transferred: reproject(Origin::Remote) when pictures_moved
core/doc/architecture/application-api.md (main 4fcbb59f):
  742-763  "What a reprojection costs": a walk is 45-50 ms a view at
           10,000; "a label's rename and an upload therefore cost a
           walk of each open view"
```

The steps that move the standing, each a walk of every note in every
open view:

```yaml
a_download_answered_deleted: >-
  a first sync of an account with deleted pictures: each download step
  the server answers 410 moves the standing, one walk per deleted
  picture the device learns about. Unmeasured; grows with the
  account's deleted pictures.
an_upload: >-
  each picture stored on the account leaves what the device owes, one
  walk per uploaded picture; a refusal (too large) the same.
a_free_of_an_unnamed_deleted_marker: >-
  when the edit that removed a picture arrives, the next transfer's
  free forgets its deleted_on_account row; the standing moves and the
  views are walked although no card changes. One walk per such free.
an_attach_or_a_delete: >-
  the commands that move the standing walk too; one walk per command,
  which a person does not repeat a hundred times.
```

Only the notes naming a picture whose standing changed can draw
differently. `note_index_addresses` (the note index's table of the
addresses each note names) already answers which notes those are, and
`T092`'s re-placement already places a given set of notes; the
standing before and after says which addresses moved.

## Out of scope

- A label's rename, trash or purge, and a settings write: they walk
  because the labels a card draws may have moved. Rare, one per
  command.
- The trash's next instant read after a list command and after a pass
  by a walk of every note: `B210`.
- The first view after an empty note index: `T093`.

## Placement

A first sync of 10,000 notes is beyond the accounts version 1 serves,
and this remainder is smaller than `B210`, which was filed with no
milestone on 2026-10-09. The default is to take it out of v2.1 the
same way; the milestone field stays v2.1 until that is done
(`roady task place T095 --milestone none`).

## Neighbours

- `T092` (done): the re-placement this builds on.
- `B210` (backlog, no milestone): the trash's due time read by a walk
  of every note after a list command or a pass; the same pattern, a
  walk where only what changed can move the answer, on another input.
- `T093` (in progress): the wait for the note index's rebuild, the
  one walk that decodes every note; untouched here.

# Goal

A transfer step, or a command, that moves the pictures' standing
re-places in each open view only the notes naming a picture whose
standing changed, and walks every note only where it walks now for
another reason.

# Acceptance Criteria

- A step that moved the standing, with views open, reads only the
  notes naming a moved address: a test holds a closed note naming no
  moved picture unread (as `application_index.rs`
  `a_keystroke_reads_no_closed_note` does for a keystroke) across an
  upload, a download answered deleted and a free of an unnamed deleted
  marker. Mutation: the step walking every note fails it.
- `application_view_follows.rs` compares each open view with a view
  opened afresh after each of those steps and after an attach and a
  delete of a picture, and each `ViewChanged` range with an
  independent scan.
- A read of the standing that failed still walks every note, so a view
  never keeps a picture drawn against a standing it could not read.
- A measurement at 10,000 notes, two views, release, host, of one
  transfer step that moved the standing, before and after, in
  `application-api.md`'s cost section; the line "a label's rename and
  an upload therefore cost a walk" says what an upload costs now.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `T092`'s `50-result.md`, "Summary" and "Follow-up" (the fourth
  option built; the transfer's walks untouched)
- `B171`'s `50-result.md`, "Findings to file", 2 and 3
- `F151`'s `50-result.md`, "Measurement", `reprojection_per_page` (the
  original figures)
- `core/crates/keepclone-core/src/application.rs:328-336, 768-772`,
  `application/transfer.rs:63, 80, 176-179, 199-203`,
  `core/doc/architecture/application-api.md:742-763`, at main
  `4fcbb59f`
