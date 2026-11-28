"""Cross-platform Windows runtime, dependency, and STT compatibility tests."""
import ast
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
DESKTOP_DIR = ROOT_DIR / "desktop"


def _parse_req_names(req_path: Path) -> set[str]:
    names = set()
    for line in req_path.read_text(encoding="utf-8").splitlines():
        clean = line.split("#", 1)[0].strip()
        if not clean:
            continue
        pkg = clean.split("=", 1)[0].split(">", 1)[0].split("<", 1)[0].split("~", 1)[0].split("[", 1)[0]
        names.add(pkg.strip().lower().replace("_", "-"))
    return names


class TestWindowsDependencies(unittest.TestCase):
    def test_windows_requirements_cover_all_backend_runtime_imports(self):
        reqs = _parse_req_names(BACKEND_DIR / "requirements-windows.txt")
        expected = {
            "fastapi",
            "uvicorn",
            "websockets",
            "httpx",
            "numpy",
            "scipy",
            "soundfile",
            "kokoro-onnx",
            "espeakng-loader",
            "onnxruntime",
            "faster-whisper",
            "certifi",
            "feedparser",
            "qrcode",
            "pillow",
            "reportlab",
        }
        missing = sorted(expected - reqs)
        self.assertEqual(missing, [], f"Missing Windows dependencies: {missing}")

    def test_requirements_windows_pins_kokoro_04x_compatible_with_espeakng_loader(self):
        text = (BACKEND_DIR / "requirements-windows.txt").read_text(encoding="utf-8")
        self.assertIn("kokoro-onnx==0.4.7", text)


class TestWindowsFasterWhisperFallback(unittest.TestCase):
    def _voiced_audio(self):
        t = np.linspace(0.0, 0.8, 12800, endpoint=False, dtype=np.float32)
        return (0.2 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    def test_faster_whisper_uses_local_ct2_dir_when_model_bin_exists(self):
        import stt

        with tempfile.TemporaryDirectory() as tmp:
            ct2_dir = Path(tmp) / "whisper-ct2"
            ct2_dir.mkdir()
            (ct2_dir / "model.bin").write_bytes(b"ct2")

            created = []

            class FakeWhisperModel:
                def __init__(self, model_name, device="cpu", compute_type="int8"):
                    created.append((model_name, device, compute_type))

                def transcribe(self, audio, **kwargs):
                    seg = SimpleNamespace(
                        text="Vera Rubin discovered dark matter evidence",
                        avg_logprob=-0.2,
                        no_speech_prob=0.05,
                        compression_ratio=1.2,
                    )
                    return [seg], None

            with patch.object(stt, "HAS_MLX", False), \
                 patch.object(stt, "HAS_FASTER", True), \
                 patch.object(stt, "_get_parakeet_model", return_value=None), \
                 patch.object(stt, "_faster_model_instance", None), \
                 patch.object(stt, "WhisperModel", FakeWhisperModel), \
                 patch.object(stt, "speech_evidence", return_value={"valid": True, "speech": True}), \
                 patch.dict(os.environ, {"ASTROSAGE_WHISPER_MODEL": str(ct2_dir)}, clear=False):
                rec = stt.recognize_audio(self._voiced_audio())

            self.assertEqual(created, [(str(ct2_dir), "cpu", "int8")])
            self.assertEqual(rec.status, "accepted")
            self.assertEqual(rec.text, "Vera Rubin discovered dark matter evidence")

    def test_faster_whisper_avoids_crashing_on_mlx_weights_dir(self):
        import stt

        with tempfile.TemporaryDirectory() as tmp:
            mlx_dir = Path(tmp) / "whisper-mlx"
            mlx_dir.mkdir()
            (mlx_dir / "weights.npz").write_bytes(b"mlx")

            created = []

            class FakeWhisperModel:
                def __init__(self, model_name, device="cpu", compute_type="int8"):
                    created.append(model_name)

                def transcribe(self, audio, **kwargs):
                    seg = SimpleNamespace(
                        text="Black hole horizon",
                        avg_logprob=-1.5,
                        no_speech_prob=0.2,
                        compression_ratio=1.1,
                    )
                    return [seg], None

            with patch.object(stt, "HAS_MLX", False), \
                 patch.object(stt, "HAS_FASTER", True), \
                 patch.object(stt, "_get_parakeet_model", return_value=None), \
                 patch.object(stt, "_faster_model_instance", None), \
                 patch.object(stt, "WhisperModel", FakeWhisperModel), \
                 patch.object(stt, "speech_evidence", return_value={"valid": True, "speech": True}), \
                 patch.dict(os.environ, {"ASTROSAGE_WHISPER_MODEL": str(mlx_dir)}, clear=False):
                rec = stt.recognize_audio(self._voiced_audio())

            self.assertEqual(created, ["small.en"])
            self.assertEqual(rec.status, "review")
            self.assertEqual(rec.text, "Black hole horizon")


class TestWindowsDesktopPackagingScripts(unittest.TestCase):
    def test_main_cjs_protects_pyvenv_espeak_ollama_mirror_and_mic_origin(self):
        main_js = (DESKTOP_DIR / "main.cjs").read_text(encoding="utf-8")
        self.assertIn("pyvenv.cfg", main_js)
        self.assertIn("phontab", main_js)
        self.assertIn("PYTHONUTF8", main_js)
        self.assertIn("prepareWritableOllamaModels", main_js)
        self.assertIn("normalizeOrigin", main_js)
        self.assertIn("espeakng_loader", main_js)

    def test_stage_runtime_win_stages_ct2_whisper_win_python_vcpp_and_ollama_libs(self):
        script = (DESKTOP_DIR / "stage-runtime-win.py").read_text(encoding="utf-8")
        self.assertIn("faster-whisper-small.en", script)
        self.assertIn("python-build-standalone", script)
        self.assertIn("ggml-base.dll", script)
        self.assertIn("msvcp140.dll", script)
        self.assertIn("msvcp140_1.dll", script)
        self.assertIn('"voices"', script)
        self.assertNotIn("link_or_copy_tree(runtime_mac_whisper", script)

    def test_windows_one_click_installer_scripts_and_kokoro_character_presets(self):
        nsi = (DESKTOP_DIR / "installer.nsi").read_text(encoding="utf-8")
        self.assertIn("RequestExecutionLevel user", nsi)
        self.assertIn('LOCALAPPDATA\\Programs\\${APP_NAME}', nsi)
        self.assertIn('MUI_FINISHPAGE_RUN "$INSTDIR\\${APP_EXE}"', nsi)
        self.assertIn("fetch-payload.ps1", nsi)
        self.assertIn("MANIFEST_JSON", nsi)
        self.assertIn("RELEASE_BASE_URL", nsi)
        self.assertIn("error.txt", nsi)

        ps1 = (DESKTOP_DIR / "fetch-payload.ps1").read_text(encoding="utf-8")
        self.assertIn("ManifestPath", ps1)
        self.assertIn("Invoke-NativeTool", ps1)
        self.assertIn("Get-FileHash", ps1)
        self.assertIn("tar.exe", ps1)
        self.assertIn("msvcp140.dll", ps1)

        builder = (DESKTOP_DIR / "build-win-installer.py").read_text(encoding="utf-8")
        self.assertIn("Install-AstroSage-Windows-x64.exe", builder)
        self.assertIn("astrosage-win64-app.zip", builder)
        self.assertIn("windows-manifest.json", builder)
        self.assertIn("GITHUB_ASSET_LIMIT_BYTES", builder)
        self.assertIn("AstroSage-1.0.0-Windows-x64-Setup.iso", builder)
        self.assertIn("Install AstroSage.exe", builder)
        self.assertIn("-udf", builder)

        win_oneline = (ROOT_DIR.parent / "install-windows.ps1").read_text(encoding="utf-8")
        self.assertIn("SHA256SUMS-Windows-x64.txt", win_oneline)
        self.assertIn("-OutFile $sumsPath", win_oneline)
        self.assertIn("astrosage-win64-app.zip", win_oneline)

        from tts import ProfessionalTTS
        self.assertIn("experienced_astrophysicist", ProfessionalTTS._CHARACTER_KOKORO_PRESETS)
        self.assertIn("cosmic_expert", ProfessionalTTS._CHARACTER_KOKORO_PRESETS)

    def test_non_mlx_platform_routes_character_voices_cleanly_to_kokoro(self):
        import asyncio
        import tts as tts_mod

        with patch.object(tts_mod, "_has_mlx_audio", return_value=False):
            engine = tts_mod.ProfessionalTTS()
            try:
                self.assertEqual(engine.set_character("experienced_astrophysicist"), "kokoro")
                self.assertEqual(engine.active_engine, "kokoro")
                self.assertFalse(engine.supports_streaming)
                self.assertEqual(engine.set_character("cosmic_expert"), "kokoro")
                with patch.object(engine, "_load", return_value=SimpleNamespace()) as mock_load:
                    asyncio.run(engine.prewarm_character("experienced_astrophysicist"))
                    mock_load.assert_called_once()
            finally:
                engine.close()

    def test_mac_one_click_installer_scripts_and_runtime_staging(self):
        stage = (DESKTOP_DIR / "stage-runtime.py").read_text(encoding="utf-8")
        for required in ("'voices'", "'parakeet_dysarthria'", "'qwen3'", "'chatterbox'", "'s3tokenizer'", "'soprano'", "'whisper'"):
            self.assertIn(required, stage)
        self.assertNotIn("/Users/ritvik", stage)

        swift_src = (DESKTOP_DIR / "mac-installer.swift").read_text(encoding="utf-8")
        self.assertIn("CC_SHA256", swift_src)
        self.assertIn("/usr/bin/tar", swift_src)
        self.assertIn("/usr/bin/ditto", swift_src)
        self.assertIn("URLSessionDownloadDelegate", swift_src)
        self.assertIn("SIGPIPE", swift_src)
        self.assertIn("com.apple.quarantine", swift_src)
        self.assertIn("downloadsDirectory", swift_src)

        mac_builder = (DESKTOP_DIR / "build-mac-installer.py").read_text(encoding="utf-8")
        self.assertIn("Install-AstroSage-macOS-AppleSilicon.dmg", mac_builder)
        self.assertIn("NSDownloadsFolderUsageDescription", mac_builder)
        self.assertIn("lipo", mac_builder)
        self.assertIn("GITHUB_ASSET_LIMIT_BYTES", mac_builder)
        self.assertIn("astrosage-mac-arm64-app.tar.gz", mac_builder)
        self.assertIn("AstroSage-1.0.0-Apple-Silicon.dmg", mac_builder)

        mac_oneline = (ROOT_DIR.parent / "install-mac.sh").read_text(encoding="utf-8")
        self.assertIn("SHA256SUMS-macOS-AppleSilicon.txt", mac_oneline)
        self.assertIn("com.apple.quarantine", mac_oneline)

        pkg_cjs = (DESKTOP_DIR / "package.cjs").read_text(encoding="utf-8")
        self.assertIn("LSMinimumSystemVersion: '13.0'", pkg_cjs)


if __name__ == "__main__":
    unittest.main()
