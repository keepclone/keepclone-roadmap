# B183 — log

Executed under a lead, in a worktree, on
`fix/B183-fixed-seven-day-trash-even-offline` cut from main `4c3c7f6b`.

## The lead's decisions

- V1 to V9 of the plan's veto table stand as written.
- This task holds the message slot: bindings regenerated as the plan's
  gate says (twice, md5 compared, the "randomly pick one" row); no
  generated file merged by hand.
- The ADR-0013 revision is written as drafted, last in its Revisions;
  every earlier entry stands. ADR-0027, ADR-0014 and ADR-0038 not
  edited.
- The device check is not run on the emulator: both claims are pinned
  by widget tests, and the two device steps are written under "Device
  check" in the result for the next APK batch.
- Commit permission passed on for the task branch only; no `roady task`
  status command, nothing committed in the store.

## The plan's assumptions, at 4c3c7f6b

```yaml
sweep_trash's one caller is record.rs:213:      held; at :225 (B114 moved it)
trash_window_start called in application.rs, settings.rs, account/notes.rs:
                                                 held (:595, :190, :866)
Settings::trash_window_days read only in account.rs, account/notes.rs,
  application/notes.rs and the document tests:  held (account/notes.rs
                                                 reads stored_trash_window_days)
restate() after every write, Edit included; CloseNote raises nothing:
                                                 held (application.rs:263,
                                                 dispatch answers Vec::new())
sync_clock.dart's _earliestOn lists the instants in one place: held
B114, B124, B187 landed first:                  held (all on 4c3c7f6b)
B206's note (from the lead): blob_deletes.waits_on is now the
  blob_delete_waits table:                       read; nothing here touches
                                                 picture deletes
```

## How the plan was followed, and where it moved

- **The instant lives in a module of its own**, `application/trash.rs`,
  which `schedule_over` asks. The plan put it "in `schedule_over`"; the
  state (the named instant, the mark, two floors) and the naming rule
  were too much for `sync.rs`. ADR-0013 already binds
  `application/**`.
- **V6 is lazy.** The listed places mark the instant; the next schedule
  built — a restate, or a `Schedule` read — does the one walk. Marked
  as the plan lists, plus the exit flush (`pulled()`), which pulls too.
  An `Application` starts marked.
- **V3's floor is the last emptying, not the last instant named.** The
  first build floored on the last instant named. A pass marks the
  instant at every step, so two reads in one millisecond named `now`
  and then `now + 1`, and would have kept alternating, each one a
  `StatusChanged`. Found by `a_note_pulled_past_its_days_...`, which
  asserts the instant is not later than now. The shell skips an instant
  no later than the one it last fired, and the one it fired is no later
  than the moment its `EmptyDueTrash` arrived, so the floor is that
  moment plus one millisecond. A walk that fails also floors the next
  instant a pass's interval out, as an emptying that fails does.
- **K5's open-note test first could not fail** with the floor removed:
  the instant it fired was named before the clock moved, so the next one
  was later anyway. It now makes a write after the clock moves, so the
  instant named, fired and emptied at is one millisecond; with the floor
  removed it fails (`B183-mutation-floor-2.txt`).
- **K10's keystroke test first could not fail**: a note written by a
  second account over the same file is already in the index, so a walk
  on a keystroke decoded nothing more. It now asks the schedule: a note
  past its days written under the application is not named after a
  keystroke and is named after a pin; with every write marking, it fails
  (`B183-mutation-keystroke-2.txt`).
- **The sync clock logs a refusal** (`Logger('SyncClock')`). It caught
  every failure silently; an emptying the core refuses now says so in
  logcat, and the core's schedule names the next try.
- **`TRASH_KEEPS_DAYS` is a `u32`**, the type `Reply::TrashWindow`
  carries; the seconds constant widens it.
- Code comments that said "the account's window" (`confirm_trash.dart`,
  `trash_actions.dart`, `trash_view.dart`, `note_editor_screen.dart`,
  `views.rs`) were made true; not in the plan's file list.

## Dead ends

- `cargo test` of the keystroke cost first read 2, then 1 decodes: the
  first keystroke of a session and a write by a second account under it
  each read the open note's row once. That is the session, not the
  trash, and the decode count could not tell a walk apart anyway (see
  above).
