"""Regression: dead-port service probing must fail fast, not hang ~2s per port.

On some Windows hosts a TCP connect to an unopened loopback port is silently
dropped and only surfaces as a failure after ~2s (firewall/AV). The launcher
probes a range of candidate ports before starting the server, so a 2s timeout
per dead port turned a normal double-click into a 20+ second stall that looked
like a hung launcher.

The fix is a short LOCAL_REQUEST_TIMEOUT used by read_local. Run directly with
any Python 3.10+ (no pytest required):
    python -B tests/test_launcher_dead_port_probe.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import local_launcher as launcher  # noqa: E402


def test_local_timeout_is_short():
    assert launcher.LOCAL_REQUEST_TIMEOUT <= 0.6, (
        f"LOCAL_REQUEST_TIMEOUT={launcher.LOCAL_REQUEST_TIMEOUT} is too slow for "
        "dead-port probes on hosts that silently drop loopback connects"
    )


def test_read_local_fast_fails_on_dead_port():
    import socket
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    dead_port = probe.getsockname()[1]
    probe.close()
    original_base = launcher.BASE_URL
    try:
        launcher.BASE_URL = f"http://127.0.0.1:{dead_port}"
        started = time.monotonic()
        try:
            launcher.read_local("/healthz")
        except OSError:
            pass
        else:
            raise AssertionError("read_local should raise when port is dead")
        elapsed = time.monotonic() - started
        assert elapsed < 0.9, f"read_local hung {elapsed:.2f}s on a dead port"
    finally:
        launcher.BASE_URL = original_base


if __name__ == "__main__":
    tests = [test_local_timeout_is_short, test_read_local_fast_fails_on_dead_port]
    for fn in tests:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"All {len(tests)} tests passed.")
