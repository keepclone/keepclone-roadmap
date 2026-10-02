# Result

Measured on the Galaxy S23 at main dcb097be, five runs, medians; each
run's Edit is itself a median of 5, the cold fill one sample per run.

| Figure (N = 1,000) | nothing owed | one picture owed | Threshold | Verdict |
|---|---|---|---|---|
| steady Edit, open note | 8.48 ms | 11.15 ms | 16.7 ms | PASS |
| first OpenView (cold) | 104.68 ms | 91.49 ms | 1 s | PASS |

At N = 10,000 (no threshold): Edit 100.28 / 138.44 ms, cold fill
929 / 889 ms. The phone is faster than the host on this path (host
9.0 / 10.5 ms and 140-151 ms), not the 3-5x slower U017 guessed.

Both thresholds hold, so T092 (an incremental projection) and T093
(fill in pages) stay in v2.1.

The per-run table and the raw output: *Device check* below.

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
binary:  the core's keystroke_over_a_session test at main dcb097b,
         built for arm64 (release), in the batch of the debug APK
         with sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1;
         the APK plays no part here
file:    {keepclone}/screenshots
         t094-keystroke_over_a_session-dcb097b-arm64
sha256:  95e8f66f30fcfa4a7ab2b1252f1c33904724685e7aed20f1360bb94be647bb46,
         checked on the phone
device:  Galaxy S23, on USB power at 55 %, 28.5 °C
run:     adb push to /data/local/tmp/t094; five runs of
         `env TMPDIR=/data/local/tmp /data/local/tmp/t094
         what_a_view_costs_at_scale --ignored --exact --nocapture
         --test-threads=1`, one after another (file times show no
         overlap); nothing else ran from adb; the app was not touched
```

The test prints N = 1,000 and N = 10,000 only, not N = 1/20/100.

Per run, N = 1,000 (nothing owed / one picture owed):

| Run | steady Edit | first OpenView (cold) |
|---|---|---|
| 1 | 8.48 / 11.04 ms | 104.68 / 80.62 ms |
| 2 | 8.43 / 11.15 ms | 94.24 / 98.21 ms |
| 3 | 9.92 / 12.01 ms | 94.75 / 107.86 ms |
| 4 | 8.48 / 11.09 ms | 113.22 / 82.98 ms |
| 5 | 8.57 / 11.30 ms | 107.90 / 91.49 ms |

On emulator-5554 (x86_64 under KVM, not a phone) the same test gave
10.8 / 13.4 ms and 190 / 193 ms in one run.

Raw output, in `{keepclone}/screenshots/dcb097b`:

```text
T094-phone.txt         run 1
T094-phone-run2.txt    run 2
T094-phone-run3.txt    run 3
T094-phone-run4.txt    run 4
T094-phone-run5.txt    run 5
T094-emulator-trial.txt  the emulator's run
```

After: `/data/local/tmp/t094` and all twenty
`keystroke-over-a-session-*.sqlite` files removed; `ls /data/local/tmp`
shows only `dalvik-cache` and three `sky.*.sha1` files that were there
before.
