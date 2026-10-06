# U020 log

## 2026-10-06, the decision

Put to the maintainer in one session, with `U022` and `B148`.

```yaml
first round:  recommended "one more pass after", unconditional, as part
              of one rule for Sync now (start everything now; end when a
              pass that started after the tap ends)
maintainer:   keep it simple but correct; the button skips the 5 s wait;
              while a sync runs the button is not available and the
              screen shows it
second round: the cadence is 5 s with no back-off (sync.rs:26), so the
              button saves at most 5 s; following every pass in flight
              would flicker every 5 s, so the button follows the
              activity that pulses the icon; the core unchanged
maintainer:   the right direction; write it down
```
