from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

from manor_ai.capture import ScreenCapture
from manor_ai.config import load_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capture a calibration frame for Manor Lords UI setup")
    parser.add_argument("--config", required=True, help="Path to JSON config")
    parser.add_argument("--output", required=True, help="PNG output path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    frame = ScreenCapture(config.capture_region, window_title=config.capture_window_title).grab()
    image = Image.fromarray(frame[:, :, ::-1])
    output = Path(args.output)
    image.save(output)
    print(f"Saved calibration image to {output.resolve()}")


if __name__ == "__main__":
    main()
