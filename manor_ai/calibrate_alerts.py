from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from manor_ai.capture import ScreenCapture
from manor_ai.config import Region, load_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Calibrate red alert region for Manor Lords")
    parser.add_argument("--config", required=True, help="Path to JSON config")
    parser.add_argument("--output", default="alert_calibration.png", help="Overlay PNG output path")
    parser.add_argument("--mask-output", default="alert_mask.png", help="Mask PNG output path")
    parser.add_argument("--write-config", action="store_true", help="Write suggested alert region back to config")
    return parser.parse_args()


def _red_mask(frame: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask1 = cv2.inRange(hsv, np.array([0, 70, 80]), np.array([12, 255, 255]))
    mask2 = cv2.inRange(hsv, np.array([168, 70, 80]), np.array([180, 255, 255]))
    mask = cv2.bitwise_or(mask1, mask2)
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.dilate(mask, kernel, iterations=2)
    return mask


def _suggest_region(frame: np.ndarray) -> Region | None:
    height, width = frame.shape[:2]
    search_top = 0
    search_bottom = max(120, int(height * 0.30))
    search_left = int(width * 0.18)
    search_right = int(width * 0.82)
    roi = frame[search_top:search_bottom, search_left:search_right]
    mask = _red_mask(roi)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes: list[tuple[int, int, int, int]] = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        area = w * h
        if area < 250:
            continue
        if h < 10 or w < 20:
            continue
        if w > roi.shape[1] * 0.95 and h > roi.shape[0] * 0.70:
            continue
        boxes.append((x, y, w, h))

    if not boxes:
        return None

    left = min(box[0] for box in boxes)
    top = min(box[1] for box in boxes)
    right = max(box[0] + box[2] for box in boxes)
    bottom = max(box[1] + box[3] for box in boxes)

    icon_width = right - left
    icon_height = bottom - top
    padding_left = max(220, int(icon_width * 1.55))
    padding_right = max(220, int(icon_width * 1.55))
    padding_top = max(12, int(icon_height * 0.35))
    padding_bottom = max(150, int(icon_height * 3.2))

    left = max(0, left - padding_left)
    top = max(0, top - padding_top)
    right = min(roi.shape[1], right + padding_right)
    bottom = min(roi.shape[0], bottom + padding_bottom)

    return Region(
        left=search_left + left,
        top=search_top + top,
        width=right - left,
        height=bottom - top,
    )


def _save_outputs(frame: np.ndarray, region: Region | None, output: Path, mask_output: Path) -> None:
    preview = frame.copy()
    mask = _red_mask(frame)

    if region is not None:
        cv2.rectangle(
            preview,
            (region.left, region.top),
            (region.left + region.width, region.top + region.height),
            (0, 255, 255),
            3,
        )
        cv2.putText(
            preview,
            "alert_regions.notifications",
            (region.left, max(24, region.top - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

    Image.fromarray(preview[:, :, ::-1]).save(output)
    Image.fromarray(mask).save(mask_output)


def _write_config(config_path: Path, region: Region) -> None:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    data["alert_regions"] = {
        "notifications": {
            "left": region.left,
            "top": region.top,
            "width": region.width,
            "height": region.height,
        }
    }
    config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    args = parse_args()
    config_path = Path(args.config).resolve()
    config = load_config(config_path)
    frame = ScreenCapture(config.capture_region, window_title=config.capture_window_title).grab()
    region = _suggest_region(frame)
    output = Path(args.output).resolve()
    mask_output = Path(args.mask_output).resolve()
    _save_outputs(frame, region, output, mask_output)

    if region is None:
        print("No alert region detected. Saved overlay and mask for manual review.")
        print(f"Overlay: {output}")
        print(f"Mask: {mask_output}")
        return

    print(
        "Suggested alert region:",
        {
            "left": region.left,
            "top": region.top,
            "width": region.width,
            "height": region.height,
        },
    )
    print(f"Overlay: {output}")
    print(f"Mask: {mask_output}")

    if args.write_config:
        _write_config(config_path, region)
        print(f"Updated config: {config_path}")


if __name__ == "__main__":
    main()
