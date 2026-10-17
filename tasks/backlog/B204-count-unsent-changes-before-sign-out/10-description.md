# Say how many changes signing out would lose, and only when there are some

# Abstract

Before signing out from the account screen, the app always says
"Changes that have not reached the server yet are lost.", whether three
edits are waiting or none. A person signing out cannot tell whether
anything will be lost, so the warning is either ignored or makes them
wait for nothing. The count belongs after v2.1, because this dialog
warns every time; signing out from the opening screen after a failed
open warns of nothing, and that is `B205`'s, in v2.1.

# Context

Found while executing `D013` (2026-10-07), whose plan (V5) files it
rather than folding it in, because it is code and `D013` is a docs task.

```yaml
mobile/lib/auth/account_screen.dart:178-189 (main 6107205a):
  the sign-out dialog's message carries one fixed sentence,
  "Changes that have not reached the server yet are lost.", and reads
  no sync status
the old client (frontend/lib/auth/presentation/account_screen.dart,
  _SignOutDialog, 260-313):
  counted changes, deletes and uploads not on the server and said
  "<n> change(s) have not reached the server yet. Signing out now
  loses them for good." in the error colour, only when there were
  some; and said "Some recent changes could not be saved and will be
  lost." when writes were still settling
F111 (30-plan.md, veto 6): the dialog warns in words and counts
  nothing; the count needs the sync surface, left to F115
F115: built the sync surface and did not add the count
ADR-0032, Cost accepted: the sign-out dialog says what signing out
  costs; it is not a report of sync, so the account screen still says
  nothing else about sync (ADR-0032 §6, account_screen.dart:19-22)
```

What the status offers today: the number of queued rows (the badge's
number) and `has_undelivered_work` (set for an edit no pass has sealed,
or a picture not uploaded). That is enough for "some changes" against
"none", and a number only where rows hold the work.

Open questions:

- Whether to give a number at all, or say "some changes" where no row
  holds them, as the sync badge does (ADR-0032, 2026-10-07 revision).
- Whether the count is read when the dialog opens, or the dialog
  follows the status while it is open.
- Decided by `RFC011` (2026-10-17): a picture not uploaded yet is named
  apart from an edit and said to be lost, as the sync screen names them
  under *Pictures waiting to go out*. The count comes from
  `notes_with_pictures_owed`, which under `F155` still counts a picture
  handed to the phone's upload job until its answer arrives. A sign-out
  removes every owed picture on the device for privacy, so the dialog
  has to say so before the person confirms.
- Whether sign-out first tries one sync, which would make the count
  smaller; `B033` stops sync before the device is emptied.

# Goal

The sign-out dialog tells the person whether signing out now loses
anything that has not reached the server, and does not warn of a loss
when nothing waits.

# Acceptance Criteria

- With changes waiting, the dialog says that they are lost, with their
  number where rows hold them.
- With nothing waiting, the dialog says nothing about lost changes.
- A widget test drives both cases through the fake core.

# Evidence

- `mobile/lib/auth/account_screen.dart:178-189` at 6107205a
- `frontend/lib/auth/presentation/account_screen.dart:260-313`
- `F111`'s `30-plan.md`, veto 6
- `D013`'s `30-plan.md`, V5
