"""Adapter tests use local doubles, never downloads or TTS."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
import wave

from scripts import qwen_engine as q


class EngineTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.output = self.root / "result.wav"
        env = patch.dict(os.environ, {"HF_HUB_CACHE": str(self.root), "FINAL_TAKE_QWEN_ROOT": ""})
        env.start()
        self.addCleanup(env.stop)
        versions = patch.object(q, "_version", return_value="fixture")
        versions.start()
        self.addCleanup(versions.stop)

    def seed_files(self, folder, mode="custom_voice", size="0b6"):
        for name in q._CORE_FILES:
            p = folder / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("stub")
        (folder / "config.json").write_text(json.dumps(dict(tts_model_type=mode, tts_model_size=size)))

    def test_offline_probe_and_explicit_prepare(self):
        hub = Mock()
        def populate(repo_id, **kwargs):
            self.assertEqual(repo_id, "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice")
            root = self.root / ("models--" + repo_id.replace("/", "--"))
            (root / "refs").mkdir(parents=True)
            (root / "refs/main").write_text("d"*40)
            self.seed_files(root / "snapshots" / ("d"*40))
        hub.snapshot_download.side_effect = populate
        with patch.dict(sys.modules, huggingface_hub=hub):
            engine = q.Engine("0.6B", "torch")
            self.assertFalse(engine.info["cached"])
            with self.assertRaisesRegex(RuntimeError, "prepare"):
                engine.synthesize("hello", "English", "Ryan", "", self.output)
            hub.snapshot_download.assert_not_called()
            self.assertEqual(q.prepare("0.6B", "torch")["revision"], "d"*40)
            self.assertTrue(q.prepare("0.6B", "torch")["cached"])
            hub.snapshot_download.assert_called_once()
        self.assertFalse(self.output.exists())

    def test_mlx_single_load_and_pcm_output(self):
        os.environ["FINAL_TAKE_QWEN_ROOT"] = str(self.root)
        folder = self.root / "Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit"
        self.seed_files(folder)
        model = Mock()
        model.generate.return_value = [SimpleNamespace(audio=[0, .25, -.125], sample_rate=24000)]*2
        mlx = Mock()
        mlx.load_model.return_value = model
        with patch.dict(sys.modules, {"mlx_audio.tts.utils": mlx}):
            engine = q.Engine("0.6B", "mlx")
            engine.info["platform_ok"] = True
            for _ in range(2):
                engine.synthesize("你好", "Chinese", "Serena", "", self.output)
            mlx.load_model.assert_called_once_with(folder)
            model.generate.assert_called_with(lang_code="chinese", text="你好", voice="Serena")
        with wave.open(str(self.output)) as wav:
            self.assertEqual(wav.getparams()[:4], (1, 2, 24000, 6))

    def test_torch_cpu_and_cuda(self):
        os.environ["FINAL_TAKE_QWEN_ROOT"] = str(self.root)
        self.seed_files(self.root / "Qwen3-TTS-12Hz-1.7B-CustomVoice", size="1b7")
        for cuda in (False, True):
            torch, qwen = Mock(), Mock()
            torch.cuda.is_available.return_value = cuda
            torch.cuda.is_bf16_supported.return_value = True
            loader = qwen.Qwen3TTSModel.from_pretrained
            net = loader.return_value
            net.generate_custom_voice.return_value = ([[.25, -.25]], 24000)
            with patch.dict(sys.modules, torch=torch, qwen_tts=qwen):
                engine = q.Engine("1.7B", "torch")
                engine.synthesize("Hello", "English", "Ryan", "softly", self.output)
            self.assertTrue(loader.call_args.kwargs["local_files_only"])
            self.assertEqual(loader.call_args.kwargs["device_map"], "cuda:0" if cuda else "cpu")
            self.assertEqual(loader.call_args.kwargs["dtype"], torch.bfloat16 if cuda else torch.float32)
            net.generate_custom_voice.assert_called_once_with(text="Hello", language="English",
                                                              speaker="Ryan", instruct="softly")

    def test_clone_and_design_both_backends(self):
        ref = self.root / "reference.wav"
        ref.write_bytes(b"fixture")
        for backend in ("mlx", "torch"):
            for mode in ("clone", "design"):
                engine = q.Engine("1.7B", backend, mode)
                self.assertIn("Base" if mode == "clone" else "VoiceDesign", engine.info["repo"])
                net = engine._model = Mock()
                if backend == "mlx":
                    generate = net.generate
                    generate.return_value = [SimpleNamespace(audio=[.125], sample_rate=24000)]
                    args = dict(lang_code="english")
                else:
                    generate = net.generate_voice_clone if mode == "clone" else net.generate_voice_design
                    generate.return_value = ([[.125]], 24000)
                    args = dict(language="English")
                if mode == "clone":
                    engine.synthesize("hello", "English", "", "", self.output, ref, "hi")
                    args.update(ref_audio=str(ref.resolve()), ref_text="hi")
                else:
                    engine.synthesize("hello", "English", "", "warm", self.output)
                    args.update(instruct="warm")
                generate.assert_called_once_with(text="hello", **args)

    def test_invalid_inputs_do_not_load_models(self):
        with self.assertRaises(ValueError):
            q.Engine("0.6B", "mlx", "design")
        for mode, voice, style, ref in (("custom", "Ryan", "angry", None), ("custom", "", "", None),
                                        ("clone", "", "", "https://example.org/voice.wav")):
            with self.assertRaises(ValueError):
                q.Engine("0.6B", "torch", mode).synthesize("test", "English", voice, style, self.output, ref)
        self.assertFalse(self.output.exists())

    def test_atomic_failure(self):
        self.output.write_bytes(b"original")
        for chunks in ([], [([], 24000)], [([.2, float("nan")], 24000)],
                       [([0., 0.], 24000)], [([.2], 24000), ([.25], 8000)]):
            with self.assertRaises(ValueError):
                q._write_wav(chunks, self.output)
            self.assertEqual(self.output.read_bytes(), b"original")
            self.assertEqual(list(self.root.iterdir()), [self.output])
