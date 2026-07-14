"""Explicit Piper voice download workflow; never imported by application startup."""

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.model_integrity import sha256_file


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="de_DE-thorsten-high")
    parser.add_argument("--data-dir", type=Path, default=Path("backend/models/piper"))
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--accept-voice-license", action="store_true")
    args = parser.parse_args()
    if not args.yes or not args.accept_voice_license:
        raise SystemExit(
            "Download not started. Review the selected voice model card and license, "
            "then repeat with --yes --accept-voice-license."
        )
    args.data_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "piper.download_voices",
            args.voice,
            "--data-dir",
            str(args.data_dir),
        ],
        check=True,
    )
    for suffix in (".onnx", ".onnx.json"):
        path = args.data_dir / f"{args.voice}{suffix}"
        if not path.is_file():
            raise SystemExit(f"Expected downloaded file was not found: {path}")
        print(f"{path}: sha256={sha256_file(path)}")


if __name__ == "__main__":
    main()
