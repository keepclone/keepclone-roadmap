# Should a picture keep uploading after the person leaves the app, and how?

# Background

B167's plan ("Measured first") built the smallest fix, keeping an upload
call already out when the app is left, and said the rest is measured
before it is decided. The measurement, on the emulator's Android 16
image (sdk_gphone16k_x86_64, build BE2A.250530.026.F3), 2026-10-09:

```yaml
run A (Home, launcher in front):
  upload started 15:02:14, Home 15:02:34
  bytes kept flowing 6-11 s after Home (0.98 MB of 4.4 MB)
  then netpolicy blocked the uid (APP_BACKGROUND), process running
  frozen 68 s after Home; no row on the account at the return
  at the return the upload went up whole again: 0.98 MB lost
run B (Settings in front):
  network blocked 5-10 s after leaving the front
  frozen 71 s after; ended by the low-memory killer at the thaw
  the upload restarted whole
```

Before B167 the call was dropped at Home; B167 keeps it, so the core's
part holds; Android's part does not. The whole record is in B167's
50-result.md ("Device check") and `artifacts-b7ca4469/` in its task
directory.

Google Keep keeps uploading after the app is left: a photo added on a
slow link appears on the other device without the phone being held
open.

ADR-0021 ("Sync runs in the foreground; delivery is best-effort on the
way out") rejected background sync; one of its reasons is that adopting
it costs the strong form of the biometric lock permanently. A sealed
picture's upload needs only the device token and the sealed bytes, not
the account key, so that reason does not reach option c; the other
reasons (a device that never comes back hears nothing) are about
deletions, not uploads. ADR-0038 rejected handing sync to the OS
scheduler because ADR-0021 stands.

# Discussion

What decides it: whether a large picture may demand that the phone is
held in front for minutes (a, b), or must go up on its own as it does
in Keep (c). b is the cheaper half of the problem and also answers
B213; it does not answer the Goal on its own. c is the only option that
meets the Goal, at the cost of a permission, a notification and a
second upload path.

If c is chosen, B167's kept call still lands (it is correct and
harmless), B167 is re-scoped to what it built, and the platform job is
a new task with its own ADR-0021 revision drafted in it. If a or b,
B167's Goal and acceptance criteria are narrowed by task-update and
the task lands as built, with the sentence a asks for.

# Reviews
