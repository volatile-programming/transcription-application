import subprocess
import sys
import types

import pytest

from app import gpu_check

SMI_QUERY = "NVIDIA GeForce RTX 4070, 591.44, 12282 MiB\n"
SMI_PLAIN = "| NVIDIA-SMI 591.44   Driver Version: 591.44   CUDA Version: 13.1 |\n"


def fake_run(outputs):
    def run(cmd, **kwargs):
        key = "query" if any(a.startswith("--query-gpu") for a in cmd) else "plain"
        out = outputs[key]
        if isinstance(out, Exception):
            raise out
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    return run


# ---------------- nvidia-smi ----------------
def test_nvidia_smi_reports_gpu_driver_and_cuda(monkeypatch):
    monkeypatch.setattr(gpu_check.subprocess, "run", fake_run({"query": SMI_QUERY, "plain": SMI_PLAIN}))
    info = gpu_check.nvidia_smi()
    assert info == {
        "gpus": [{"name": "NVIDIA GeForce RTX 4070", "driver": "591.44", "memory": "12282 MiB"}],
        "cuda_version": "13.1",
    }


def test_nvidia_smi_missing(monkeypatch):
    monkeypatch.setattr(gpu_check.subprocess, "run", fake_run({"query": FileNotFoundError(), "plain": ""}))
    assert gpu_check.nvidia_smi() is None


def test_nvidia_smi_without_cuda_line(monkeypatch):
    monkeypatch.setattr(gpu_check.subprocess, "run", fake_run({"query": SMI_QUERY, "plain": "no version here"}))
    assert gpu_check.nvidia_smi()["cuda_version"] is None


@pytest.mark.parametrize("version,ok", [("13.1", True), ("12.0", True), ("11.8", False), (None, False)])
def test_driver_supports_cuda12(version, ok):
    assert gpu_check.driver_supports_cuda12(version) is ok


# ---------------- libraries ----------------
def test_required_libraries_per_platform():
    assert gpu_check.required_libraries("win32") == ["cublas64_12.dll", "cublasLt64_12.dll", "cudnn64_9.dll"]
    assert gpu_check.required_libraries("linux") == ["libcublas.so.12", "libcublasLt.so.12", "libcudnn.so.9"]


def test_check_libraries_reports_each(monkeypatch):
    def loader(name):
        if name == "cudnn64_9.dll":
            raise OSError("not found")
        return object()

    result = gpu_check.check_libraries("win32", loader=loader)
    assert result == [
        ("cublas64_12.dll", True, ""),
        ("cublasLt64_12.dll", True, ""),
        ("cudnn64_9.dll", False, "not found"),
    ]


# ---------------- CTranslate2 and real model ----------------
def test_cuda_device_count(monkeypatch):
    monkeypatch.setitem(sys.modules, "ctranslate2", types.SimpleNamespace(get_cuda_device_count=lambda: 2))
    assert gpu_check.cuda_device_count() == 2


def test_cuda_device_count_error(monkeypatch):
    def boom():
        raise RuntimeError("driver too old")

    monkeypatch.setitem(sys.modules, "ctranslate2", types.SimpleNamespace(get_cuda_device_count=boom))
    assert gpu_check.cuda_device_count() == 0


def test_whisper_on_gpu_success_and_failure(monkeypatch):
    calls = []

    class Model:
        def __init__(self, name, device, compute_type):
            calls.append((name, device, compute_type))

        def transcribe(self, audio, **kw):
            assert len(audio) == 16000 * 2
            return iter([types.SimpleNamespace(text="x")]), None

    monkeypatch.setattr("faster_whisper.WhisperModel", Model)
    assert gpu_check.whisper_on_gpu("tiny") == (True, "")
    assert calls == [("tiny", "cuda", "float16")]

    class Broken(Model):
        def transcribe(self, audio, **kw):
            def gen():
                raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
                yield

            return gen(), None

    monkeypatch.setattr("faster_whisper.WhisperModel", Broken)
    ok, msg = gpu_check.whisper_on_gpu("tiny")
    assert ok is False and "cublas64_12.dll" in msg


# ---------------- report ----------------
@pytest.fixture
def all_good(monkeypatch):
    monkeypatch.setattr(gpu_check, "nvidia_smi", lambda: {"gpus": [{"name": "RTX", "driver": "591.44", "memory": "8 GiB"}], "cuda_version": "13.1"})
    monkeypatch.setattr(gpu_check, "cuda_device_count", lambda: 1)
    monkeypatch.setattr(gpu_check, "check_libraries", lambda platform=None, loader=None: [("cublas64_12.dll", True, "")])
    monkeypatch.setattr(gpu_check, "whisper_on_gpu", lambda model="tiny": (True, ""))


def test_run_checks_all_ok(all_good):
    checks = gpu_check.run_checks()
    assert [c.name for c in checks] == [
        "NVIDIA GPU and driver",
        "Driver supports CUDA 12",
        "CTranslate2 sees the GPU",
        "CUDA libraries load",
        "Whisper runs on the GPU",
    ]
    assert all(c.ok for c in checks)


def test_main_prints_report_and_exit_codes(all_good, monkeypatch, capsys):
    assert gpu_check.main([]) == 0
    out = capsys.readouterr().out
    assert "RTX" in out and "591.44" in out and "GPU is ready" in out

    monkeypatch.setattr(gpu_check, "check_libraries", lambda platform=None, loader=None: [("cublas64_12.dll", False, "not found")])
    monkeypatch.setattr(gpu_check, "whisper_on_gpu", lambda model="tiny": (False, "cublas missing"))
    assert gpu_check.main(["--model", "base"]) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "cublas64_12.dll" in out and "WHISPER_DEVICE=cpu" in out


def test_no_gpu_skips_later_checks(monkeypatch, capsys):
    monkeypatch.setattr(gpu_check, "nvidia_smi", lambda: None)
    checks = gpu_check.run_checks()
    assert len(checks) == 1 and not checks[0].ok
    assert gpu_check.main([]) == 1
    assert "No NVIDIA GPU" in capsys.readouterr().out
