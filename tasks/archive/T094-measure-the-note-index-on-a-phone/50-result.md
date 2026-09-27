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

Raw output and the per-run table:
`screenshots/phone-checks-dcb097b.md`, section "T094 result", and
`screenshots/dcb097b/T094-phone*.txt` (a sibling of the checkouts).
