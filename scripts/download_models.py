"""Speech model download entry point reserved for the explicit model workflow.

Normal application startup never downloads or manages model files.
"""


def main() -> None:
    raise SystemExit(
        "Automatic downloads are disabled. Follow docs/model-setup.md and verify the "
        "selected model source, license, revision, and checksum explicitly."
    )


if __name__ == "__main__":
    main()
