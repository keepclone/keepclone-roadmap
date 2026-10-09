- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V14 are the lead's defaults, not reviewed; the sentences (V1, V4, V5, V9) are drawn by a widget test for the maintainer to pick from at the accept. H1 (ADR-0032's built_note): allowed as B114 did it, named for the maintainer at the accept. H2, in the preparer's words: "A picture that never reaches the account keeps every other device off Everything is synced, for good": a written rule (ADR-0032 r2026-10-06) is broken under every default, so it is RFC008, which does not block F153 (the plan builds option a whatever the answer). Message change: lands alone in the slot after B172 and B149.

## Execution (2026-10-09)

Branch `feat/F153-sync-screen-says-what-is-missing`, cut detached from
main's `378ec21f` (B149's merge on 47b4f5ec). The lead took over: the
status commands, the commits (permission passed for the task branch),
`roady task review` (not run), and the reading list.

### The lead's decisions, as given

```yaml
V1-V14: stand as written; the sentences (V1, V4, V5, V9) are drawn for
  the maintainer to pick at the accept
H1: ADR-0032's built/built_note and its README row move as B114 and
  B149 moved them; named for the maintainer at the accept
H2 / RFC008: build option a; a host test keeps a 404'd address counted
  after several longest waits; the gap gets a heading in
  core/doc/architecture/attachments.md
message slot: this task holds it; regenerate per doc/toolbox.md
emulator: last; stop and report before it; never touch emulator-5554
  or the shared :8080 stack
```

### Assumptions, checked at 378ec21f

```yaml
A1 held: B149's C1 (application_transfer.rs) pins a stalled transfer
  Completed, neither offline nor failed, Healthy
A2 held: the mark is still stalled_blobs (engine.rs); no new field
A3 held: download_start answers a stall's put-off with stall_answer()
  and no request; B149's C4 pins Refused { Offline }
A4 held: built_note no longer named B149's stall
A5 held: B149's tests sit where the plan says; this task's go beside
B1 held: not_on_device takes deleted_not_held out of the finished set
  after the query and read_apart
B2 held: refused_blobs and 404s were still counted at the base
B3 held: the Waiting::Bytes arm restates after deletion_learnt
B4 held: B172's tests are in application_sync.rs ("the count of
  pictures not on this device leaves it out too") and the pin test
tree: not_on_device is the count's only source and reads record_id;
  stalled_blobs written only by put_off_stalled, cleared on a landed
  or deleted download; a drawing raised only deletion_learnt's events
  (plus B172's restate); nothing outside lib/sync read
  attachmentsNotOnDevice; golden_path_check.py's step_sync settles on
  the button and "Everything is synced" with its own pictures;
  golden-path.json carries no Status
line numbers: every one the plan cites moved (transfer.rs
  put_off_stalled 870, end_picture_waits 897; engine.rs 449-456,
  989); none changed a step
```

### Where the work went off the plan's wording

- **`read_apart` answers a note with its addresses** instead of one
  set: the notes list needs which note named what. The same reads, the
  same `CROSS JOIN` query and B172's one filter on the finished set;
  only the shape of the answer moved (Boundary: "read_apart as T092
  measured them").
- **Names**: the sync crate's answer is `BlobsNotOnDevice`
  (`SyncEngine::blobs_not_on_device`), the facade's
  `AttachmentsNotOnDevice` (`Account::missing_attachments`), as
  `Undelivered`/`UndeliveredAttachments` are. `attachments_not_on_device`
  stays as the count of that answer, so every existing caller reads the
  same rule. The stall's instant is a `Stall { wait, stalled_at }` in
  `stalled_blobs` (V13).
- **`isMoving` in `sync_words.dart`** is the one rule the app bar's
  pulse and the busy button read (V11), rather than the button
  restating it.
- **The tile settles from its own load's answer**, not from the
  status: a try that failed with no new stall (no headers) moves no
  status field, and a glyph waiting on one would stay away for good.
- **A tile whose picture already drew does not load again on an
  arrival** (`RedrawnOnArrival` reads the image cache first): the
  plan's Risk "the tile's own image flashes", handled in the task.
- **`fake_core_client.dart` is unchanged**: it answers every unscripted
  command `Done`, which is `TryPictureAgain`'s answer. The pictures
  fixture (`picture_fixture.dart`) gained the stalled list and a
  refusal for the retry instead.
- **H1, the shape**: `built` stays `partial`. Everything the note named
  is built; what the record still asks and the app does not draw is
  the 2026-09-14 revision's storage figure (F123, mobile sync.md says
  so). That was unbuilt before 2026-10-06 too, while the record said
  `full`. The note now names it alone.
- **No wasm build**: `core/doc/architecture/bindings.md` names no
  message change as the wasm build's question, and the vocabulary is
  behind the native `cfg`.

### Dead ends

- A sync test advanced the clock 60 s per stall to date two stalls;
  two stalls then outran the 30 s transfer budget and the second was
  never asked. 10 s per stall keeps both in one pass.
- The first commit of the shell's tests was not run through
  `dart format`, and `containsSemantics` is deprecated in the pinned
  Flutter; both caught by the tip's gate and fixed in `d050130c`.

### Mutations (each red, then reverted with git checkout)

```yaml
core, outputs F153-m*.txt in the session scratchpad:
  m1 refused_blobs not filtered: a_picture_whose_bytes_did_not_hash_is_not_missing_for_the_process,
     a_drawing_handed_bytes_that_did_not_hash_leaves_the_picture_uncounted
  m2 a note read apart names nothing: the_status_answers_what_a_walk_of_every_note_answers
     (left 1 note, right 3)
  m2b notes kept for a deleted-only picture (count filtered alone):
     a_note_naming_only_a_deleted_picture_is_not_listed, the pin test
  m3a Sync now resets the stall's instant: a_second_stall_moves_the_time_and_ending_the_waits_does_not
  m3b min for max: the_time_said_is_the_latest_stall_among_the_pictures_still_missing
  m3c instant = ask_again_at: a_stall_names_its_picture_and_the_time_the_call_gave_up,
     a_missing_picture_names_its_note_and_its_stall_and_moves_no_axis
  m3e stalled read from every entry and not cleared on landing:
     a_landed_download_takes_its_picture_off_the_stalled_list (either
     guard alone keeps it green: the list is the entries still missing)
  m4 one retry ends every wait: ending_one_pictures_wait_asks_for_it_and_leaves_the_others_put_off,
     trying_one_picture_again_lets_its_drawing_ask_and_leaves_the_others
  m5 one retry leaves a 404's wait: ending_one_pictures_wait_ends_a_not_yet_wait_too
  m6 no arrival on a drawing: a_drawing_that_lands_a_picture_raises_one_arrival_naming_it
  m7 arrival on every answer: a_drawing_that_lands_nothing_raises_no_arrival
  m8 a 404 dropped at the longest wait (RFC008's condition):
     a_picture_never_stored_stays_counted_after_the_longest_waits
  m9 has_undelivered_work reads the missing pictures:
     a_missing_picture_names_its_note_and_its_stall_and_moves_no_axis
  m10 no address check on a retry: trying_again_answers_as_a_drawing_and_does_nothing_without_a_wait,
     ending_the_wait_of_a_string_that_is_not_an_address_is_refused
  decode: the status reads each listed note: a_steady_keystroke_with_pictures_missing_decodes_no_note_row
mobile, outputs F153-mm*.txt:
  mm1 headline ignores missing pictures: the words, the app bar and the
      screen tests
  mm2 glyph ignores them: the app bar's down-arrow test
  mm3 failure lines offline: the words and the screen's offline test
  mm4 section drawn on the wrong condition: five section tests
  mm5 button ignores activity: the busy test
  mm6 glyph shown during a try: "while the try is out the tile is the
      plain box"
  mm7 a tap opens the viewer: four retry tests
  mm8 a card's tile retries: "on a card the box stays plain"
  mm9 a drawn tile loads again on an arrival: "a tile that already drew"
  mm10 the try never settles: "a try that fails again wears the glyph"
```

Twenty runs of the five touched core test binaries (random ids): 100
of 100 green (F153-repeat20.txt).

### Frames

Drawn at `0f3e9842` by a throwaway widget test over the real
`SyncScreen`, `SyncStatusAction` and `NoteEditorScreen` on the fake
core, `AppTheme` light and dark, Roboto and Material Icons loaded from
the pinned SDK's cache; the test was deleted and never committed.
`d050130c` changed only test formatting. The frames are in
`artifacts-0f3e9842/` in this task's directory (ignored by its new
`.gitignore`).

### Stopped before the emulator step

Every host step is done. The emulator run on a shaped link is owed;
the lead holds the lock.
- 2026-10-09 lead: the executor handed back at tip d050130c with every host gate green (core 1648 passed; flutter 1909; bindings regenerated twice, equal; frames under artifacts-0f3e9842/ in this directory). The emulator step on a shaped link is still owed; the emulator lock is free. The maintainer stopped this lead before a reviewer was launched: the task stays in-progress, its worktree (agent-a5920a4075e959416) and branch kept, for the next lead to resume the executor for the emulator step (D048 says what the toolbox's shaping step gets wrong), then roady task review and a fresh reviewer. Named for the maintainer at the accept: H1 (built stays partial, the note names only F123's storage figure), the sentences in the frames, and the executor's note that the result names the frames by absolute store paths.
- 2026-10-09 lead: RFC008 accepted, option a, with what the user review found wrong under it folded into this task (R1-R6 in 30-plan.md, "RFC008's answer"; a new criterion and the attachments.md heading in 10-description.md). The resumed work builds R1-R6 before the emulator step; the emulator step then shows R2's line too, and R2's words join the frames.

## RFC008's answer (2026-10-09, resumed in a new worktree)

Worked in `{keepclone}/agent3` on the task branch at
`d050130c`; `core/target` there was cold and was built there.

### Where the work went off R1's wording

- **The status carries notes, not addresses** (plan, R-a). R2's line
  is per card, and the status carries no link from a note to its
  pictures, so addresses alone could not say which card. The engine's
  answer keeps the addresses (`BlobsNotOnDevice::not_stored`), which
  the sync tests read.
- **"A note with a stalled picture keeps the stall's line"** (R2) read
  as: no card has a stall line of its own, so such a note keeps "Not
  downloaded yet."; the core leaves it out of the list (R-b). A picture
  told 404 that later stalls is not "not stored" either: the stall
  shows the server holds it.
- **R3 needed no fix**: the viewer opens on a picture with no bytes and
  its Delete works. The existing collage test already ran on pictures
  the fake answers `blobNotYetStored`; a new test names the case with a
  status that lists the note as not stored, and pins that the tile is
  the plain box, wears no retry glyph and opens the viewer.
- **The too-large test** was already true at the base: it pins that the
  attaching device's headline inputs stay clear, so a later change
  that counts a refused upload turns it red.

### Mutations (each red, then reverted with git checkout)

```yaml
core, outputs F153-m11..m14.txt in the session scratchpad:
  m11 a stalled picture counted as not stored:
      a_stall_outranks_not_stored_for_its_picture_and_its_note
  m12 a note naming a stalled picture kept in the list:
      a_stall_outranks_not_stored_for_its_picture_and_its_note
  m13 any wait counts (waited_millis >= 0):
      a_download_that_found_no_route_names_nothing_not_stored
  m14 the status lists every missing picture's note as not stored:
      a_note_whose_picture_stalls_is_not_listed_as_not_stored
mobile, outputs F153-mm11.txt, F153-mm12.txt:
  mm11 every card says "Not downloaded yet.": the words test and the
       screen's two not-stored tests
  mm12 a tile retries whenever any note is not stored: "a picture the
       server does not hold is a grey box that opens the viewer…"
```

### Dead ends

- The first frames carried the debug banner; drawn again without it.
- A test asserted `[theirs.clone()]`; clippy's
  `cloned_ref_to_slice_refs` refused it, fixed with `from_ref`.

## Round 2: the emulator step (2026-10-09)

- Lead: R-a and R-c stand as the lead's decision, not reviewed; marked
  in the plan's table.
- The plan's `tc` lines were refused: `flowid :1` is not a u32 option
  there ("What is ":1"?"), and a clsact qdisc already sat on `wlan0`
  and `eth0`. `tc filter add dev wlan0 ingress ... action police rate
  16kbit burst 16k drop` took, and its counters moved.
- A UI helper matched "Connect this device" against the connect
  screen's subtitle first and tapped it; the button was tapped by its
  bounds.
- Two back presses from a note with the keyboard closed left the app;
  the note was kept and synced.
- The retry tap's own request could not be told from the schedule's:
  the core logs nothing, and the backend logs no blob path. The glyph
  left the tapped tile at once, which is what the tile's state shows.

- 2026-10-09 lead: executor's hand-back at 8f3c421d, host gates green (core 1655, mobile 1913, measure 5), device check run on a 16 kbit/s policed wlan0; its two defaults (R-a note ids on the status, R-c a trashed note's way out is Delete forever) taken as the lead's decision, not reviewed. Lead rebased onto 494b8963 (no shared file, clean): tip 5f38c737. Review round 1 at 5f38c737, every suite again.
- 2026-10-09 lead, round 1: exit back at 5f38c737, 3 findings (a per-note list mutation survived its pin test; a doc comment on the wrong function in engine.rs; a 92-character Dart line) and 1 nit (a long link line in attachments.md); no signal; probes ran (7 mutations, 6 red); every suite green (core 1658, mobile 1913, measure 5, bindings regenerated twice identical). Reviewer noted R-c's gap: a trashed note's card says to delete the picture in the note, which a trashed note cannot do; lead has the executor give the trashed card its own way out, a fold-in. Executor resumed.

## Review round 1 (2026-10-09, at 5f38c737)

```yaml
finding 1 (blobs.rs, the indexed loop's per-note list): a sync test
  names one picture the account never stored from two notes, walks
  once to fill the index and asks the second walk; both notes are in
  notes and in notes_not_stored
  (two_indexed_notes_naming_one_picture_not_stored_are_both_listed).
  m15, the reviewer's mutation (or_insert_with a set of the first note
  only): red on that test alone, 81 of 82 in keepclone-sync's
  attachments.rs; keepclone-core's attachments.rs stayed green
  (F153-m15.txt); reverted with git checkout
finding 2 (engine.rs): notes_naming moved above bring_due_forward's
  doc comment; each comment sits on its own function
finding 3: picture_arrivals.dart rewrapped to 80; attachments.md's link
  put on a line of its own
fold-in (the trashed card's words): not built; reported to the lead.
  The shell cannot tell a trashed note from the status: it carries
  note ids only, and the sync screen reads no note. Telling them apart
  needs a read the plan's Boundary forbids ("the status reads no note
  it does not read today"), or a view of the trash on the sync screen,
  or one sentence for both cases, which changes the untrashed wording
  the lead asked to keep
```

Committed as `981443fb`. Gates at the tip: core 1659 passed, 0
failed, 57 ignored; dart format 0 changed; analyze clean; flutter
1913. Bindings and tool/measure not rerun: no message or library
change.
- 2026-10-09 lead, round 2 (part): findings 1-3 fixed at 981443fb (new test, mutation m15 red). The fold-in needed a choice: the sync screen cannot tell a trashed note from the status's note ids. Lead chose (a): the core marks a listed note as trashed, waiving the plan's rule that the status reads no note it does not read today, for this one read while such a note exists; a message change under F153's slot. Executor builds it.

### Review round 1, the trashed card (lead's choice a)

```yaml
core: SyncEngine::held_notes_among reads the given notes by key with
  note_index::held_among (note_index.rs unchanged); Account::trashed_among
  keeps those in the trash (the open note from its session); status.rs
  asks it only while notes_not_stored is not empty. Status gains
  trashed_notes_with_pictures_not_stored (plan row R-f)
shell: pictureMissingSentenceFor takes the trashed set; a trashed
  not-stored note's card says "Not uploaded by the device that added
  it. The note is in the trash: restore it and delete the picture, or
  delete the note forever."; the untrashed wording is unchanged
tests: a_trashed_note_whose_picture_was_not_stored_is_marked_until_restored
  (application_transfer.rs); the keystroke guard
  a_steady_keystroke_with_pictures_missing_decodes_no_note_row now has
  a not-stored note too and still decodes 0 rows; the screen's "a
  trashed note whose picture the server does not hold names the
  trash's way out…"
mutations: m16 every not-stored note marked trashed: the host test red
  (F153-m16.txt); mm13 the trashed set ignored: the widget test red
  (F153-mm13.txt); both reverted by hand
```

Committed as `e5d8095f`, with the regenerated bindings (two runs,
equal hashes, no collision). Gates: core 1660 passed, 0 failed, 57
ignored; fmt and clippy clean; dart format 0 changed; analyze clean;
flutter 1914; tool/measure 5 on keepclone-f153, removed with -v.
- 2026-10-09 lead, round 2 done: tip e5d8095f; new Status field trashed_notes_with_pictures_not_stored (row R-f), bindings regenerated twice identical; core 1660, mobile 1914, measure 5. Same reviewer re-checks at e5d8095f.
- 2026-10-09 lead, round 2: exit accept at e5d8095f, 0 findings; 4 mutations red; core 1660, mobile 1914, measure 5, bindings twice identical. Accept at e5d8095f; the maintainer reads at the accept: ADR-0032's built note, R-a, R-c, R-f and the two card sentences.
