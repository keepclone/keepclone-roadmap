# Log

## 2026-09-24 — step 1, the reproduction (lead, before execution)

Run on emulator-5554 with the debug APK of main 044e912, the build
the maintainer walked. The device already held the reported state:
label `ug` read "Nothing in ug" while Archive held one note carrying
the `ug` chip. Every way of attaching a label was then tried; the
table and the two empty paths' steps are in
`screenshots/B102-reproduction-044e912.md`, the frames in
`screenshots/B102-044e912/`.

Result: the view is empty exactly when the labelled note is archived,
whichever came first. Every path on a live note shows the note. H1
holds; H2 to H6 are ruled out. The core admits only live, unarchived
notes to a label view (`views.rs` `admits`), as the old client did:
not a regression. Branch A of the plan applies, and it is a product
decision (what Keep shows in a label view) with a message change, so
the task is held at backlog for the maintainer's answer.

## 2026-09-24 — the maintainer's answer (task-update, before execution)

The maintainer decided Branch A with titled sections: a label's view
shows archived notes, under an `Archive` heading below `Pinned` and
`Others`. V1 and V3 stand, V2's default and V4 are vetoed. The
description and the plan were rewritten for it; Branches B and C are
dropped. Reading `mobile/lib/notes/list/` showed the Pinned section's
end is the core's `pinned_count`, never a scan of `Card.pinned`
(`open_notes_view.dart`, `application-api.md` "Filters and orders"),
so the plan counts the Archive section in the core as well (D1) and
keeps the scan as the alternative.
