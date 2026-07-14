"""Check configured local speech-model files without downloading anything."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core.config import Settings


def main() -> None:
    settings = Settings()
    problems: list[str] = []
    print(f"ASR provider: {settings.asr_provider}")
    print(f"ASR device: {settings.asr_device} ({settings.asr_compute_type})")
    print(f"VAD provider: {settings.vad_provider}")

    if settings.asr_provider == "faster_whisper":
        if importlib.util.find_spec("faster_whisper") is None:
            problems.append("Faster-Whisper is not installed. Run `make setup-speech`.")
        model_path = Path(settings.asr_model)
        if settings.offline_mode and not model_path.is_dir():
            problems.append(
                "ASR_MODEL must point to a local Faster-Whisper model directory "
                "while OFFLINE_MODE=true."
            )
        elif model_path.is_dir():
            print(f"ASR model directory: {model_path.resolve()}")

    if settings.vad_provider == "silero" and importlib.util.find_spec("silero_vad") is None:
        problems.append("Silero VAD is not installed. Run `make setup-speech`.")

    if problems:
        for problem in problems:
            print(f"ERROR: {problem}")
        raise SystemExit(1)
    print("Configured speech providers are available. No files were downloaded.")


if __name__ == "__main__":
    main()
