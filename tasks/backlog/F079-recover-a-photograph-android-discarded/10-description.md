# Recover a photograph Android discarded while the camera was in front

# Abstract

A low-memory kill mid-capture loses the picture silently

# Context

`F072` gives **Take photo** to the editor through `image_picker`, which on
Android hands the capture to the system camera app. While that app is in
front, Android may kill this one under memory pressure. When it does, the
photograph is not lost - it is held for exactly one call to
`ImagePicker.retrieveLostData()` - but nothing in this app makes that call,
so the picture is gone and nobody is told.

The plugin's own documentation names this as something an app must handle;
it is not an edge case discovered here.

`F072` decided this is out of its scope on the ground that the recovery
point is outside the editor session: by the time the app comes back, the
note that was open may not be, and deciding where a rescued picture lands
is a design question of its own rather than a call to add to a screen.

# Goal

Stop a photograph the user actually took from disappearing because Android
reclaimed memory while the camera was in front.

# Acceptance Criteria

- The app calls `retrieveLostData` once on the way back to the foreground,
  and a picture it hands back reaches the note it was taken for.
- The note that was open when the camera started is what a rescued picture
  lands on, whether or not that note is on screen when it arrives.
- A note that has since been trashed or purged does not silently swallow
  the picture; the user is told where it went instead.
- An error `retrieveLostData` reports, rather than a picture, is handled and
  not thrown into a zone with nobody to catch it.
- Nothing is attempted on a platform that has no such thing.

# Open Questions

- **Where a rescued picture lands** when the note it was taken for is gone,
  or when the app came back somewhere else entirely.
- **What remembers which note the capture was for** across a process death -
  a device preference, or the note's own row.

# Evidence

- `F072` - the task that introduces the camera path, and the preparation
  session on 2026-09-11 that decided this is separate
- `image_picker`'s documentation on `retrieveLostData`
