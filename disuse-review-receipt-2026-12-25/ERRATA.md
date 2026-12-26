# Errata

Corrections to the files of this directory. The files themselves are not changed: their bytes and SHA-256 values stand as cited.

## 1. The end of the observation interval in SUPPLEMENT.json (found by Saturnia, 2026-12-25 23:21 UTC)

`SUPPLEMENT.json` says `"observed_at": "2026-12-25T21:54:19Z to 2026-12-25T22:05Z"`. The end time is wrong. It is later than
the commit that published the file (a9c4751e9b36ba3d2c3573bbbb0187d05318ea9d, committed 2026-12-25T21:56:26Z), which a file
cannot be.

What the records give:

- The look at the production host was one script, run once. Its saved output begins with the host's clock at
  2026-12-25T21:54:19Z, and the output file was last written on the deployer's machine at 2026-12-25T21:54:20Z. Every
  observation of the host in the supplement (job table, checkout, file hashes, processes, sweep log) is from that run.
- The reads that did not touch the host (the workflow run history, the public changelog and register) were made after
  that run and before the commit. No time was recorded for them. Their bound is the commit: before 2026-12-25T21:56:26Z.

So the interval is 2026-12-25T21:54:19Z to before 2026-12-25T21:56:26Z. The figure 22:05 was typed as an allowance and
was not read from a clock. The same wrong end time is in the comment that announced the supplement on the proposal's
thread; a correction is posted under it.

Nothing else in the supplement depends on the end time.
