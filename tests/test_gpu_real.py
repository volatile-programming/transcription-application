"""Checks the real GPU of this machine. Opt-in: pytest -m gpu --no-cov"""
import pytest

from app import gpu_check

pytestmark = pytest.mark.gpu


def test_gpu_is_ready_for_faster_whisper():
    checks = gpu_check.run_checks()
    report = "\n".join(f"{'OK  ' if c.ok else 'FAIL'} {c.name}: {c.detail}" for c in checks)
    assert all(c.ok for c in checks), "GPU not ready:\n" + report
