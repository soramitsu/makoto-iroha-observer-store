"""Exercise the checked native Makoto file API against independent record bytes."""

import argparse
import fcntl
from pathlib import Path
import struct
import subprocess
import tempfile


def check(binary, work):
    store = work / "nested" / "archive"
    height = store / "00000000000000000002.sync"
    pending = store / ".pending-makoto"
    body = b"verified test payload"
    frame = b"N" + bytes(38) + b"\xff"
    expected = (struct.pack("<I", len(frame)) + frame) * 2 + body

    def run(mode, code=0):
        result = subprocess.run([binary, mode, store], capture_output=True, timeout=10)
        if result.returncode != code:
            raise AssertionError(f"{mode}: expected exit {code}, got {result.returncode}: "
                                 f"{result.stderr.decode(errors='replace')}")
        return result.stdout

    assert run("n") == b"1\n"
    with (store / ".writer.lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run("n", 2)
    run("i")
    assert pending.exists() and not height.exists()
    assert run("n") == b"1\n" and not pending.exists()
    run("f")
    assert not pending.exists() and not height.exists()
    run("w")
    assert height.read_bytes() == expected and not pending.exists()
    run("r")
    assert run("n") == b"2\n"
    run("w")
    assert height.read_bytes() == expected and (store / "00000000000000000003.sync").read_bytes() == expected
    height.unlink()
    run("n", 2)
    height.write_bytes(expected)
    for damaged in (expected[:-1], expected + b"x", expected[:-1] + b"!",
                    b"\xff\xff\xff\xff" + expected[4:], expected[:10]):
        height.write_bytes(damaged)
        run("r", 3)
    height.unlink()
    external = work / "external"
    external.write_bytes(expected)
    height.symlink_to(external)
    run("r", 3)
    height.unlink()
    height.write_bytes(expected)
    for bad in ("0.sync", "18446744073709551616.sync", "00000000000000000001.sync"):
        invalid = store / bad
        invalid.write_bytes(expected)
        run("n", 2)
        invalid.unlink()
    run("r")
    store = work / "pooled"
    run("P")
    staged = store / "00000000000000000002.r005"
    saved = staged.read_bytes()
    assert len(saved) == 116 + 48 and not (store / height.name).exists()
    for bad in (saved[:-1], saved+b"x", b"z"+saved[1:]):
        staged.write_bytes(bad)
        run("Q", 3)
        assert not (store / height.name).exists()
    staged.write_bytes(saved)
    run("Q")
    assert not staged.exists()
    complete = (store / height.name).read_bytes()
    assert complete[4:].startswith(b"IROHA3_OBSERVER_LOCAL_ORIGINAL_ROW_SOURCES_V1") and complete.endswith(b"hello")
    store = work / "full"
    run("L")
    full = store / height.name
    assert full.stat().st_size == 128 * (4 + 262144) + 16777216
    with full.open("rb") as f:
        assert f.read(4) == struct.pack("<I", 262144)
    run("V")
    with full.open("r+b") as f:
        f.seek(-1, 2)
        f.write(b"!")
    run("V", 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default=Path(__file__).resolve().parent / "target/debug/store_conformance",
                        type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="makoto-store-") as temp:
        check(args.binary.resolve(strict=True), Path(temp))
    print("Native publication, interrupted writes, replay, locking and malformed histories passed.")


if __name__ == "__main__":
    main()
