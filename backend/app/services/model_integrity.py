import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_model_files(
    model_path: Path,
    config_path: Path,
    model_sha256: str = "",
    config_sha256: str = "",
) -> str | None:
    if not model_path.is_file():
        return f"TTS model file is missing: {model_path}"
    if not config_path.is_file():
        return f"TTS voice config is missing: {config_path}"
    try:
        with config_path.open(encoding="utf-8") as source:
            json.load(source)
    except (OSError, json.JSONDecodeError):
        return f"TTS voice config is not valid JSON: {config_path}"
    if model_sha256 and sha256_file(model_path) != model_sha256:
        return f"TTS model checksum does not match: {model_path}"
    if config_sha256 and sha256_file(config_path) != config_sha256:
        return f"TTS voice config checksum does not match: {config_path}"
    return None
