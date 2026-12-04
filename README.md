# Iroha observer store for Makoto

This Kamotsu library persists the original sync frames and reconstructed block payload for an Iroha 3 nonvoting observer. The caller supplies its trusted anchor, checks the certificate and signed availability evidence for each successor, and streams reconstructed bytes through `body_piece`. Once verification succeeds, `commit` atomically publishes a body of the exact expected length. On restart, `body_piece` compares reconstructed bytes with the archive and `finish_replay` checks the expected length and end of file. The single-slice operations are `publish` and `finish_read`.

Each published height has a twenty-digit decimal filename ending in `.sync`. A record contains a little-endian four-byte length before each original frame, followed by the payload. `frame_start` and `read_at` allow the verifier to reread authenticated rows in any order without disturbing sequential replay. After the verifier has received enough original frames to recover the signed payload, `at_body(record, expected)` checks whether exactly the authenticated payload length remains in the file. Its positional reads preserve the sequential cursor. The verifier continues checking original frames until this boundary, then compares the body and checks EOF. Each frame and reconstructed payload can span up to 16 MiB. The complete record fits within 96 MiB, including a maximum 32 MiB RS16 codeword, framing and the reconstructed payload. The store syncs each newly created directory entry in its parent, holds a single-writer lock, syncs an exclusive staging file, publishes by a hard link that cannot replace a committed height, and syncs the directory. Reopening checks for a contiguous history above the supplied anchor and removes an interrupted staging file under the writer lock.

For an acquisition from multiple authenticated sources, the caller stages each original in a private, height- and index-named file under the writer lock. Each file holds the independently supplied scope, source identity, local integrity tag and exact bounded original. Publication links a completely written and synced file without replacing an earlier original. A process restart discards the unfinished height transcript and can reauthenticate each staged row separately. A multi-source .sync record starts with an explicit local source-map declaration and includes its map before the proposal, so the originals, provenance and body publish in one link. The caller checks the map against the actual row indices and authenticated cut before accepting replay. Cached originals can be reopened in index order. The map records the first verified serving peer for each included row. The row files can be removed after publication or successful reopen.

The checked native Makoto toolchain provides the `io` capability. Run these checks from the package root with that toolchain on the path.

```sh
kamotsu test --native
kamotsu --package conformance build
python3 conformance/check.py
```

The last command drives the native test executable through publication, replay, lock contention, incomplete writes and malformed histories. The library itself contains Makoto source and uses no Python runtime.

Licensed under Apache-2.0. See [LICENSE](LICENSE).
