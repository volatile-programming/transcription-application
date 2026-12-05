"""Checks whether this machine's NVIDIA GPU can run faster-whisper.

Run:  python -m app.gpu_check [--model tiny]
Exit code 0 when the GPU is ready, 1 otherwise.
"""
import argparse
import ctypes
import re
import subprocess
import sys
from dataclasses import dataclass

# Current CTranslate2 (used by faster-whisper) needs CUDA 12 cuBLAS and cuDNN 9.
_LIBRARIES = {
    "win32": ["cublas64_12.dll", "cublasLt64_12.dll", "cudnn64_9.dll"],
    "linux": ["libcublas.so.12", "libcublasLt.so.12", "libcudnn.so.9"],
}

ADVICE = (
    "The app still works: with WHISPER_DEVICE=auto it falls back to the CPU, or set WHISPER_DEVICE=cpu. "
    "To use the GPU, install cuBLAS for CUDA 12 and cuDNN 9 for CUDA 12 (see docs/REQUIREMENTS.md)."
)


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


def nvidia_smi():
    """GPU names, driver version and the highest CUDA version the driver supports, or None."""
    try:
        query = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, check=True, timeout=30,
        ).stdout
        plain = subprocess.run(["nvidia-smi"], capture_output=True, text=True, check=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    gpus = []
    for line in query.strip().splitlines():
        name, driver, memory = [part.strip() for part in line.split(",")]
        gpus.append({"name": name, "driver": driver, "memory": memory})
    match = re.search(r"CUDA Version:\s*([\d.]+)", plain)
    return {"gpus": gpus, "cuda_version": match.group(1) if match else None}


def driver_supports_cuda12(cuda_version) -> bool:
    if not cuda_version:
        return False
    return int(cuda_version.split(".")[0]) >= 12


def required_libraries(platform: str = sys.platform) -> list:
    return _LIBRARIES["win32" if platform.startswith("win") else "linux"]


def check_libraries(platform: str = sys.platform, loader=ctypes.CDLL) -> list:
    """Try to load each required library the same way the system will: from PATH / the loader path."""
    results = []
    for name in required_libraries(platform):
        try:
            loader(name)
            results.append((name, True, ""))
        except OSError as exc:
            results.append((name, False, str(exc)))
    return results


def cuda_device_count() -> int:
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count()
    except Exception:
        return 0


def whisper_on_gpu(model: str = "tiny"):
    """Transcribe 2 seconds of silence on the GPU with the real model. Downloads the model once."""
    try:
        import numpy as np
        from faster_whisper import WhisperModel

        whisper = WhisperModel(model, device="cuda", compute_type="float16")
        segments, _ = whisper.transcribe(np.zeros(16000 * 2, dtype=np.float32), beam_size=1)
        list(segments)  # the GPU is only used while iterating
        return True, ""
    except Exception as exc:
        return False, str(exc)


def run_checks(model: str = "tiny") -> list:
    smi = nvidia_smi()
    if not smi or not smi["gpus"]:
        return [Check("NVIDIA GPU and driver", False, "No NVIDIA GPU or driver found (nvidia-smi is not available).")]
    gpus = "; ".join(f"{g['name']} ({g['memory']}), driver {g['driver']}" for g in smi["gpus"])
    checks = [
        Check("NVIDIA GPU and driver", True, gpus),
        Check(
            "Driver supports CUDA 12",
            driver_supports_cuda12(smi["cuda_version"]),
            f"driver supports CUDA up to {smi['cuda_version'] or 'unknown'}",
        ),
    ]
    count = cuda_device_count()
    checks.append(Check("CTranslate2 sees the GPU", count > 0, f"{count} CUDA device(s)"))
    libs = check_libraries()
    missing = [f"{name} ({err})" for name, ok, err in libs if not ok]
    checks.append(
        Check("CUDA libraries load", not missing, "missing: " + ", ".join(missing) if missing else "all found")
    )
    ok, error = whisper_on_gpu(model)
    checks.append(Check("Whisper runs on the GPU", ok, error or f"model '{model}' transcribed on the GPU"))
    return checks


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check whether the NVIDIA GPU can run faster-whisper.")
    parser.add_argument("--model", default="tiny", help="Whisper model for the test run (default: tiny)")
    args = parser.parse_args(argv)
    checks = run_checks(args.model)
    for c in checks:
        print(f"[{'OK  ' if c.ok else 'FAIL'}] {c.name}: {c.detail}")
    ready = all(c.ok for c in checks)
    print("\nGPU is ready for transcription." if ready else f"\nGPU is not ready. {ADVICE}")
    return 0 if ready else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
