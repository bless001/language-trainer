"""Check configured local speech-model files without downloading anything."""

from pathlib import Path


def main() -> None:
    model_dir = Path(__file__).resolve().parents[1] / "models"
    print(f"Model directory: {model_dir}")
    print("Speech model verification will be enabled with the speech milestones.")


if __name__ == "__main__":
    main()

