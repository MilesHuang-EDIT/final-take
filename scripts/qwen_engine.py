"""Offline Qwen3-TTS adapter. Only prepare() may contact the model registry.

The workflow entrypoint owns authorization. This module has no synthesis CLI.
"""
from array import array
from contextlib import redirect_stdout
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import wave

_MODES = {"custom": ("CustomVoice", "custom_voice"), "design": ("VoiceDesign", "voice_design"),
          "clone": ("Base", "base")}
_CORE_FILES = ("config.json", "model.safetensors", "tokenizer_config.json", "vocab.json", "merges.txt",
               "generation_config.json", "preprocessor_config.json", "speech_tokenizer/config.json",
               "speech_tokenizer/preprocessor_config.json", "speech_tokenizer/model.safetensors")


def _version(package):
    try:
        return version(package)
    except PackageNotFoundError:
        return None


def _hardware(path):
    """Advisory only: physical RAM doesn't tell us how much is available during editing."""
    ram = free = None
    try:
        if sys.platform == "darwin":
            ram = int(subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.memsize"],
                                              stderr=subprocess.DEVNULL, timeout=2))
        elif sys.platform == "win32":
            import ctypes
            kb = ctypes.c_ulonglong()
            if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(kb)):
                ram = kb.value * 1024
        elif hasattr(os, "sysconf"):
            ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (ImportError, OSError, AttributeError, ValueError, subprocess.SubprocessError):
        pass
    try:
        while not path.exists() and path != path.parent:
            path = path.parent
        free = round(shutil.disk_usage(path).free / 1e9, 2)
    except OSError:
        pass
    return dict(system=platform.system(), architecture=platform.machine(), cpu_count=os.cpu_count(),
                ram_gib=round(ram / (1 << 30), 1) if ram and ram > 0 else None, disk_free_gb=free)


def _local(repo):
    """Resolve a managed offline folder or the default cached HF revision, without a network probe."""
    root = os.environ.get("FINAL_TAKE_QWEN_ROOT")
    if root:
        return Path(root).expanduser().resolve() / repo.split("/")[-1]
    home = Path(os.getenv("HF_HOME", Path(os.getenv("XDG_CACHE_HOME", "~/.cache")) / "huggingface"))
    cache = Path(os.getenv("HF_HUB_CACHE", os.getenv("HUGGINGFACE_HUB_CACHE", home / "hub")))
    folder = cache.expanduser().resolve() / ("models--" + repo.replace("/", "--"))
    ref = folder / "refs" / "main"
    if ref.is_file():
        commit = ref.read_text().strip()
        if len(commit) == 40 and all(c in "0123456789abcdef" for c in commit):
            return folder / "snapshots" / commit
    return folder


def engine_info(model, backend, mode="custom"):
    """Return JSON-safe, low-cost diagnostics without importing MLX or Torch."""
    if backend not in ("mlx", "torch") or model not in ("0.6B", "1.7B") or mode not in _MODES:
        raise ValueError("请选择 mlx/torch、0.6B/1.7B 和 custom/design/clone")
    if mode == "design" and model != "1.7B":
        raise ValueError("VoiceDesign 仅支持 1.7B")
    mlx = backend == "mlx"
    owner, suffix = ("mlx-community", "-4bit") if mlx else ("Qwen", "")
    repo = f"{owner}/Qwen3-TTS-12Hz-{model}-{_MODES[mode][0]}{suffix}"
    packages = ("mlx-audio", "mlx") if mlx else ("qwen-tts", "torch")
    versions = {p: _version(p) for p in (*packages, "transformers", "huggingface-hub", "numpy")}
    install = "python -m pip install " + ("mlx-audio==0.6.12" if mlx else "qwen-tts==0.1.1")
    platform_ok = not mlx or (platform.system() == "Darwin" and platform.machine() == "arm64")
    path = _local(repo)
    complete = all((path / p).is_file() and (path / p).stat().st_size for p in _CORE_FILES)
    revision = None
    if complete:
        if os.environ.get("FINAL_TAKE_QWEN_ROOT"):
            # Distinguish replaced files in manually managed folders without scanning GB per sentence.
            stats = [(p, (path / p).stat().st_size, (path / p).stat().st_mtime_ns) for p in _CORE_FILES]
            revision = "local-" + hashlib.sha256(repr(stats).encode()).hexdigest()
        else:
            revision = path.name
    size = (1.69 if model == "0.6B" else 2.31) if mlx else (2.50 if model == "0.6B" else 4.52)
    if mode == "clone":
        size += 0.03 if mlx and model == "1.7B" else 0.02
    return dict(model=model, mode=mode, backend=backend, repo=repo, revision=revision, path=str(path),
                cached=complete, packages=versions, install=install, download_gb=round(size, 2),
                python=platform.python_version(), platform_ok=platform_ok,
                hardware=_hardware(path), missing=[p for p in versions if not versions[p]])


def prepare(model, backend, mode="custom"):
    """Explicit download into the shared HF cache. Respect user-managed offline folders."""
    info = engine_info(model, backend, mode)
    if info["cached"]:
        return info
    if os.environ.get("FINAL_TAKE_QWEN_ROOT"):
        raise RuntimeError(f"自管模型目录缺少文件，请补齐 {info['path']} 或取消 FINAL_TAKE_QWEN_ROOT")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as e:
        raise RuntimeError(f"请先在独立 Python 3.12 环境运行 {info['install']}") from e
    try:
        snapshot_download(repo_id=info["repo"], max_workers=2,
                          allow_patterns=["*.safetensors", "*.json", "*.txt", "speech_tokenizer/*"])
    except Exception as e:
        raise RuntimeError(f"下载 {info['repo']} 失败，检查网络与可用空间后重试。{e}") from e
    current = engine_info(model, backend, mode)
    if not current["cached"]:
        raise RuntimeError(f"下载结果不完整，请检查 {current['path']}")
    return current


def _write_wav(chunks, output_path):
    """Accept one or more mono, floating-point chunks. Never publish a partial file."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    rate, peak = None, 0
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".wav", delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        with wave.open(str(temp_path), "wb") as out:
            out.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            for audio, sr in chunks:
                if not sr or (rate is not None and rate != sr):
                    raise ValueError("Qwen3-TTS 返回的采样率无效或不一致")
                if rate is None:
                    rate = int(sr)
                    out.setframerate(rate)
                if getattr(audio, "ndim", 1) != 1:
                    raise ValueError("需要单声道音频")
                samples = audio.tolist() if hasattr(audio, "tolist") else audio
                if not len(samples) or not all(map(math.isfinite, samples)):
                    raise ValueError("Qwen3-TTS 返回空片段或非有限值")
                factor = 32767 / max(1, max(map(abs, samples)))
                pcm = array("h", (round(sample * factor) for sample in samples))
                peak = max(peak, max(map(abs, pcm)))
                if sys.byteorder != "little":
                    pcm.byteswap()
                out.writeframesraw(pcm.tobytes())
            if peak == 0:
                raise ValueError("Qwen3-TTS 未生成有效语音")
        temp_path.replace(target)
    finally:
        temp_path.unlink(missing_ok=True)


class Engine:
    """One local model instance for a sequential batch of approved segments."""

    def __init__(self, model, backend, mode="custom"):
        self.info = engine_info(model, backend, mode)
        self.model, self.backend, self.mode = model, backend, mode
        self._model = None

    def _load(self):
        if self._model is not None:
            return self._model
        info = self.info
        if not info["platform_ok"]:
            raise RuntimeError("MLX 需要 Apple Silicon 原生 macOS Python，其他设备可选择 torch")
        if info["missing"]:
            raise RuntimeError(f"缺少 {', '.join(info['missing'])}，建议在独立 Python 3.12 环境运行 {info['install']}")
        if not info["cached"]:
            raise RuntimeError(f"本机缺少 {info['repo']}，请先使用 prepare 下载模型")
        path = Path(info["path"])
        config = json.loads((path / "config.json").read_text(encoding="utf-8"))
        size = {"0.6B": "0b6", "1.7B": "1b7"}[self.model]
        if config.get("tts_model_type") != _MODES[self.mode][1] or config.get("tts_model_size") != size:
            raise ValueError(f"本机模型规格与 {info['repo']} 不一致")
        try:
            if self.backend == "mlx":
                from mlx_audio.tts.utils import load_model
                net = load_model(path)
                if net.tokenizer is None or net.speech_tokenizer is None:
                    raise RuntimeError("MLX 文本或语音分词器未加载，请核对模型完整性和 transformers 版本")
                if self.mode == "clone" and not net.speech_tokenizer.has_encoder:
                    raise RuntimeError("Base 模型缺少参考音频编码器，无法按指定参考音色生成")
            else:
                import torch
                from qwen_tts import Qwen3TTSModel
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
                dtype = torch.float32
                if device != "cpu":
                    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
                net = Qwen3TTSModel.from_pretrained(str(path), device_map=device, dtype=dtype,
                                                     local_files_only=True, attn_implementation="sdpa")
        except (ImportError, OSError) as exc:
            raise RuntimeError(f"无法加载 {info['repo']}，请检查依赖和缓存。{info['install']}。{exc}") from exc
        self._model = net
        return net

    def _audio(self, args, language):
        net = self._load()
        if self.backend == "mlx":
            for part in net.generate(lang_code=language.lower(), **args):
                yield part.audio, part.sample_rate
        else:
            if self.mode == "custom":
                args["speaker"] = args.pop("voice")
                generate = net.generate_custom_voice
            elif self.mode == "design":
                generate = net.generate_voice_design
            else:
                generate = net.generate_voice_clone
            wavs, sr = generate(language=language, **args)
            for wav in wavs:
                yield wav, sr

    def synthesize(self, text, language, voice, instruct, output_path, ref_audio=None, ref_text=None):
        if language not in ("Chinese", "English") or not text.strip():
            raise ValueError("请指定 Chinese 或 English 并提供朗读文本")
        args = dict(text=text)
        if self.mode == "clone":
            if not ref_audio or not Path(ref_audio).is_file() or not (ref_text or "").strip():
                raise ValueError("克隆需要已获授权的本地参考音频与对应原文")
            args.update(ref_audio=str(Path(ref_audio).resolve()), ref_text=ref_text)
        elif ref_audio or ref_text:
            raise ValueError("仅 Base 模型支持使用参考音频")
        if self.mode == "custom":
            if not voice:
                raise ValueError("请选择预设音色")
            args["voice"] = voice
        if (instruct or "").strip():
            if self.mode == "clone" or self.model == "0.6B":
                raise ValueError("当前配置不支持语气指令")
            args["instruct"] = instruct
        elif self.mode == "design":
            raise ValueError("VoiceDesign 需要音色描述")
        # Vendor loaders print diagnostics. Keep stdout available for the CLI's JSON result.
        with redirect_stdout(sys.stderr):
            _write_wav(self._audio(args, language), output_path)
