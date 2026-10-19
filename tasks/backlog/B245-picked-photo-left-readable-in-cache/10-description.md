# Stop a photo the person attached staying readable in the phone's cache

# Abstract

When the person adds a photo to a note on Android, the image picker
writes readable JPEG copies of it into the app's `cache/` directory.
The app reads the bytes, seals them into its database, and never
deletes the copies. They stay after the picture is removed from the
note, after the note is deleted for good and after sign-out, until
Android clears the cache on its own, which it does only when storage
runs low.

Example: a person photographs a passport with *Take photo*, attaches
it to a note, and later deletes the note and empties the trash. The
note and the sealed picture are gone from the app's store. A file
`cache/scaled_<name>.jpg` with the passport photo is still on the
phone, readable by anyone who can read the app's files: a rooted
phone, a forensic tool, a debug build's `run-as`.

# Context

Found in `F157`'s device checks (its `50-result.md`, "Noticed"): after
attaching from the gallery, the app's `cache/` held `91.jpg` and
`scaled_91.jpg`.

What the tree says (main `53de9053`):

```yaml
mobile/pubspec.yaml:19-24:
  image_picker ^1.2.3 (image_picker_android 0.8.13+17 in pubspec.lock)
mobile/lib/notes/pictures/picking/device_picture_picker.dart:34-55:
  pickMultiImage and pickImage(camera), both with maxWidth/maxHeight
  2560 and imageQuality 88; _measured reads file.readAsBytes() and
  keeps no reference to the file. The only file naming image_picker
nothing in mobile/lib deletes a picked file, calls deleteOnExit or
  retrieveLostData, or clears getTemporaryDirectory(); the one use of
  the temporary directory is the log share, which deletes its own copy
```

What the plugin does, read in its Android source
(`image_picker_android` 0.8.13+17):

```yaml
gallery: FileUtils.getPathFromUri copies the picked content into
  cacheDir/<uuid>/<name> and marks it deleteOnExit, which its own
  TODO says does not work on Android. ImageResizer then writes
  cacheDir/scaled_<name>. Both stay
camera: ImagePickerDelegate creates the capture file in cacheDir;
  after scaling it deletes the original and returns the scaled copy,
  which stays
```

Why it matters beyond the database: the database holds pictures sealed
(`blob_contents`, ADR-0014); the cache copy is the only readable copy
of a picture on the phone. A camera photo has no other copy outside the
app (`B234`'s context). The copy is not tied to the picture's life: it
outlives removal, the trash, a purge and sign-out. `F157` (in review)
adds to `doc/security.md`'s "On the device" that a picture on its way
up is a sealed copy, removed once its answer is read and all at
sign-out; the picker's copy breaks that picture.

What protects the copy today is what protects the database: Android's
per-app isolation and file-based encryption (`doc/security.md`, "On the
device"). Note text in the database is readable too until `F036`
(SQLCipher) lands; after it, these files would be the readable trace
left.

Related, without overlap:

- `U025` decides whether Android's backup may carry the database and
  the log. It does not cover this: Auto Backup skips `cacheDir`
  (Android's documentation, quoted in U025), so these copies stay on
  the phone and are not backed up.
- `F079` (backlog) recovers a camera photo after Android killed the app
  mid-capture, through `retrieveLostData`, which hands back a file in
  the same cache. A cleanup must not delete that file before F079 can
  claim it.

Google Keep, the reference: its photos go to Google's servers in the
clear, so it makes no promise this copy would break.

# Open questions

1. **Whether a sweep at start is wanted beside deleting after each
   attach.** Deleting each picked file once its bytes are read covers a
   normal attach. A copy left by a crash between the pick and the read,
   or by a pick abandoned with back (`B132`), needs a sweep of the
   plugin's files at start. That sweep must not run before `F079`'s
   recovery reads its file. Which of the two, or both, the maintainer
   decides; the order against F079 is part of it.

2. **What `doc/security.md` promises.** "On the device" could say that
   the app keeps no readable copy of a picture outside its sealed store,
   or only that the picker's copies are deleted after an attach. Which
   wording is the maintainer's.

# Goal

A photo the person picks or takes leaves no readable copy in the app's
storage once it is attached, and `doc/security.md` says so.

# Acceptance Criteria

- After a gallery pick of several photos and after *Take photo*, the
  app's `cache/` holds none of the picked files once each is attached;
  checked on an emulator with `run-as` on a debug build, as `F157` did.
- A pick that ends without an attach (back, a refusal, a note that no
  longer takes pictures) leaves none either, by the rule question 1
  settles.
- `F079`'s recovery is not broken by the cleanup, or the order is
  written down for F079 to follow.
- The cleanup lives behind `PicturePicker` (`DevicePicturePicker`), so
  the rest of the shell still names no plugin; a test with a fake picker
  shows each picked file is released.
- `doc/security.md`, "On the device", says what becomes of a picked
  photo's files, by the answer to question 2.

# Evidence

- `F157`'s `50-result.md`, "Noticed": `91.jpg` and `scaled_91.jpg` in
  the app's `cache/` after an attach
- `mobile/lib/notes/pictures/picking/device_picture_picker.dart:34-55`
- `mobile/pubspec.yaml:19-24`; `mobile/pubspec.lock`, image_picker_android
  0.8.13+17
- image_picker_android's `FileUtils.java` (`getPathFromUri`),
  `ImageResizer.java` (writes to `getCacheDir()`),
  `ImagePickerDelegate.java` (`handleImageResult`, deletes only a
  camera original after scaling)
- `doc/security.md`, "On the device"; `U025`'s description, on what
  Auto Backup skips

Proposed home: no milestone, next to `U025`, for the maintainer's
security decision.
