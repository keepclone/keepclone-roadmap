# Result

Done with the maintainer on 2026-10-02, in the session that closed F100,
against amended criteria.

## What changed from the description

v2.0 was never a version that ships: it was cut out of the growing v2
to keep the working milestone small. So no milestone title or goal says
"version" (it reads as the milestone prefix too), and v2.0's goal says
what it delivered rather than a placement rule. v2.1's goal, which this
task took as already right, was rewritten too.

```yaml
v2.0:
  title: "the note model, the core and the Android shell"
  goal:  what it delivered - Keep's note model, the Rust core under it,
         the Flutter shell on Android, the first web client frozen
v2.1:
  title: "harden what is built"
  goal:  the core and the shell made to hold where v2.0 left them;
         nothing new a person can do; closed to a finding that neither
         loses data nor blocks one of its tasks
v2.2:    new, "the web shell catches up with Android"; F099 moved there
directories: kept as they are
```

`roady task check`: no findings.
