# Requirements

This is the only place where versions and hardware needs are listed. Other documents link here.

"Tested" means the version was installed and used in the sandbox check of version 0.1.0 (see [changelogs.md](changelogs.md)). Items marked "not tested" are verified in [implementation-plan-phase1.md](implementation-plan-phase1.md).

## Hardware

| Item | Minimum | Recommended | Notes |
| --- | --- | --- | --- |
| CPU | 2 cores, x86-64 or ARM64 | 4 or more cores | Transcription speed scales with cores. |
| RAM | 4 GB | 8 GB | faster-whisper `small` with int8 on CPU used about 1.5 GB in the upstream benchmark. Larger models need more. |
| Disk | 5 GB free | 20 GB free | Models, uploads while processing, database. Add several GB if Argos (PyTorch) is installed. |
| GPU | Not required | NVIDIA GPU with CUDA 12 support | Optional. See [GPU](#gpu-optional). |

The minimum and recommended values are estimates, except the RAM figure from the benchmark. They are confirmed in Phase 1 and Phase 3.

The upstream benchmark (faster-whisper README) transcribed 13 minutes of audio with the `small` model, int8, on an 8-thread Intel Core i7-12700K in 1 min 42 s. Expect slower times on fewer cores. Times on your hardware are not measured yet.

## Operating system

| OS | Status |
| --- | --- |
| Windows 10/11 x64 | Target for local use. Not tested. |
| Linux x86-64 (Ubuntu/Debian) | Tested with Python 3.13 (sandbox). Target for the Google Cloud VM. |
| macOS | Not tested. |

## Software

| Software | Version | Status |
| --- | --- | --- |
| Python | 3.10 to 3.13. Recommended: 3.12 | 3.13.18 tested. The Docker image uses 3.12. |
| FFmpeg | Not required | PyAV bundles the FFmpeg libraries. |
| Docker | Any current version | Only for the VM deployment. |
| Web browser | Current Chrome, Edge, Firefox or Safari | The UI uses CSS `color-mix()`, which older browsers do not support. |

## Python libraries

Pinned ranges are in `requirements.txt` and `requirements-argos.txt`. The table shows the range and the version that was tested.

| Library | Required range | Tested | Purpose |
| --- | --- | --- | --- |
| fastapi | >=0.115 | 0.165.2 | Web framework |
| uvicorn[standard] | >=0.30 | 0.55.0 | Web server |
| jinja2 | >=3.1 | 3.1.6 | HTML templates |
| python-multipart | >=0.0.9 | 0.0.34 | File upload parsing |
| faster-whisper | >=1.2.1 | 1.2.1 | Speech to text |
| ctranslate2 | installed by faster-whisper (>=4.0,<5) | 4.9.2 | Inference engine for Whisper and Argos |
| av (PyAV) | >=15,<19 | 18.1.1 | Audio/video decoding. Version 19 removed an argument that faster-whisper 1.2.1 passes, so decoding fails with it. |
| deepl | >=1.20 | 2.0.0 | DeepL client |
| argostranslate (optional) | >=1.9 | 1.11.0 (installed; translation not tested) | Local translation. Pulls in PyTorch, spaCy and Stanza. |
| torch (optional, with Argos) | CPU build recommended | 2.15.0 (default build) | Required by Argos dependencies. |

### Test tools (`requirements-dev.txt`)

| Library | Required range | Tested | Purpose |
| --- | --- | --- | --- |
| pytest | >=8 | 9.2.0 | Test runner |
| pytest-cov | >=5 | 7.1.0 | Coverage and the 90% threshold |
| httpx | >=0.27 | 0.29.0 | Needed by FastAPI's test client |
| playwright | >=1.45 | 1.65.3 | Drives Chrome in the e2e tests |
| numpy | any | 2.5.5 | Builds test media |

The e2e tests need Google Chrome installed (tested with Chrome for Testing 158 on Linux).

The visual checks use the Chrome DevTools MCP server (`.mcp.json`, package `chrome-devtools-mcp`). It needs Node.js LTS with npm, and current stable Chrome. These requirements come from the package README.

Front end: htmx 2.0.11, bundled in `app/static/htmx.min.js`.

## GPU (optional)

The app uses the GPU automatically when `WHISPER_DEVICE=auto` and CUDA libraries are found. From the faster-whisper README, current CTranslate2 versions need:

- NVIDIA driver that supports CUDA 12
- cuBLAS for CUDA 12
- cuDNN 9 for CUDA 12

The NVIDIA display driver (Game Ready or Studio) does not include cuBLAS or cuDNN. They are installed separately. Ways to install them, from the faster-whisper README:

| Method | Platforms | Notes |
| --- | --- | --- |
| NVIDIA's official installers: CUDA Toolkit 12.x (includes cuBLAS) and cuDNN 9 for CUDA 12 | Windows, Linux | Recommended by faster-whisper. The installers add the libraries to `PATH`. |
| `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12==9.*` and set `LD_LIBRARY_PATH` | Linux | The faster-whisper README describes this method for Linux only. |
| Purfview's library archive (whisper-standalone-win, "libs" release), unpacked into a folder on `PATH` | Windows, Linux | Third-party download. |

To check a machine, run the GPU check (see [testing-guides.md](guides/testing-guides.md#gpu-check)). It reports the GPU, the driver version, the highest CUDA version the driver supports, whether the libraries load, and whether Whisper actually runs on the GPU.

GPU mode is not tested in this project yet. Without these libraries the app falls back to the CPU (see [architecture.md](architecture.md#transcription-flow)). With a GPU, `WHISPER_COMPUTE_TYPE=float16` or `int8_float16` is the usual choice.

## Network access

| Host | Needed for | When |
| --- | --- | --- |
| pypi.org, files.pythonhosted.org | Installing Python packages | Install time |
| download.pytorch.org | CPU build of PyTorch (Argos only) | Install time |
| huggingface.co | Downloading the Whisper model | First transcription for each model |
| raw.githubusercontent.com, argos-net.com | Argos package index and language packs | First translation for each language pair |
| api.deepl.com or api-free.deepl.com | DeepL translation | Every DeepL translation |
| translation.googleapis.com | Google translation | Every Google translation |

After the model and language packs are downloaded, transcription and Argos translation work offline.

## Accounts and keys (optional)

| Service | Setting | Where to get it |
| --- | --- | --- |
| DeepL API | `DEEPL_API_KEY` | DeepL account, API keys page |
| Google Cloud Translation | `GOOGLE_TRANSLATE_API_KEY` | Google Cloud console: enable the Cloud Translation API and create an API key |

Pricing and free tiers are set by each provider and are not documented here.
