# Iroha observer store for Makoto

This Kamotsu library persists the original sync frames and reconstructed block payload for an Iroha 3 nonvoting observer. The caller supplies its trusted anchor, checks the certificate and signed availability evidence for each successor, and calls `publish` only after successful verification. On restart the caller replays each record and passes the reconstructed payload to `finish_read`, which requires an exact match through end of file.

Each published height has a twenty-digit decimal filename ending in `.sync`. A record contains a little-endian four-byte length before each original frame, followed by the payload. The verifier determines when the transcript ends. The store syncs each newly created directory entry in its parent, holds a single-writer lock, syncs an exclusive staging file, publishes by a hard link that cannot replace a committed height, and syncs the directory. Reopening checks for a contiguous history above the supplied anchor and removes an interrupted staging file under the writer lock.

The checked native Makoto toolchain provides the `io` capability. Run these checks from the package root with that toolchain on the path.

```sh
kamotsu test --native
kamotsu --package conformance build
python3 conformance/check.py
```

The last command drives the native test executable through publication, replay, lock contention, incomplete writes and malformed histories. The library itself contains Makoto source and uses no Python runtime.

Licensed under Apache-2.0. See [LICENSE](LICENSE).
