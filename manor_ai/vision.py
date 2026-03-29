from __future__ import annotations

import re
from pathlib import Path

import cv2
import numpy as np
import pytesseract

from manor_ai.config import AppConfig, Region
from manor_ai.state import GameState


class VisionEngine:
    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._configure_tesseract()

    def extract_state(self, frame: np.ndarray) -> GameState:
        if self._config.top_bar_regions and self._config.top_bar_slots:
            state = self._extract_state_from_top_bar(frame)
        else:
            values: dict[str, int] = {}
            notes: list[str] = []
            confidences: list[float] = []

            regions = self._config.resource_regions
            mapping = {
                "food": regions.food,
                "firewood": regions.firewood,
                "timber": regions.timber,
                "housing_free": regions.housing_free,
            }

            for key, region in mapping.items():
                value, confidence = self._read_counter(frame, region)
                values[key] = value
                confidences.append(confidence)
                notes.append(f"{key}={value} ({confidence:.2f})")

            state = GameState(
                food=values["food"],
                firewood=values["firewood"],
                timber=values["timber"],
                housing_free=values["housing_free"],
                confidence=sum(confidences) / len(confidences) if confidences else 0.0,
                notes=notes,
            )

        if self._config.alert_regions is not None:
            state.alerts = self._read_alerts(frame, self._config.alert_regions.notifications)
            if state.alerts:
                state.notes.append(f"alerts={state.alerts}")
        return state

    def _extract_state_from_top_bar(self, frame: np.ndarray) -> GameState:
        right_numbers = self._read_number_clusters(
            frame,
            self._config.top_bar_regions.right_resources,
        )
        housing_value, housing_confidence = self._read_box_number(
            frame,
            self._config.top_bar_regions.housing_free,
        )

        timber = self._slot_value(right_numbers, self._config.top_bar_slots.timber)
        firewood = self._slot_value(right_numbers, self._config.top_bar_slots.firewood)
        food = self._slot_value(right_numbers, self._config.top_bar_slots.food)

        notes = [
            f"right_strip={right_numbers}",
            f"housing_free={housing_value} ({housing_confidence:.2f})",
        ]

        confidence = ((1.0 if right_numbers else 0.0) + housing_confidence) / 2.0
        return GameState(
            food=food,
            firewood=firewood,
            timber=timber,
            housing_free=housing_value,
            confidence=confidence,
            notes=notes,
        )

    def _read_alerts(self, frame: np.ndarray, region: Region) -> list[str]:
        roi = frame[
            region.top : region.top + region.height,
            region.left : region.left + region.width,
        ]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        mask1 = cv2.inRange(hsv, np.array([0, 70, 90]), np.array([10, 255, 255]))
        mask2 = cv2.inRange(hsv, np.array([170, 70, 90]), np.array([180, 255, 255]))
        mask = cv2.bitwise_or(mask1, mask2)
        text_ready = cv2.bitwise_and(roi, roi, mask=mask)
        gray = cv2.cvtColor(text_ready, cv2.COLOR_BGR2GRAY)
        scaled = cv2.resize(gray, None, fx=3.0, fy=3.0, interpolation=cv2.INTER_CUBIC)
        _, binary = cv2.threshold(scaled, 20, 255, cv2.THRESH_BINARY)
        text = pytesseract.image_to_string(scaled, config="--psm 6")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        normalized: list[str] = []
        for line in lines:
            cleaned = re.sub(r"\s+", " ", line)
            if len(cleaned) < 3:
                continue
            normalized.append(cleaned)
        return normalized[:5]

    def _read_counter(self, frame: np.ndarray, region: Region) -> tuple[int, float]:
        roi = frame[
            region.top : region.top + region.height,
            region.left : region.left + region.width,
        ]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        scaled = cv2.resize(gray, None, fx=3.0, fy=3.0, interpolation=cv2.INTER_CUBIC)
        _, binary = cv2.threshold(scaled, 180, 255, cv2.THRESH_BINARY)

        data = pytesseract.image_to_data(
            binary,
            config="--psm 7 -c tessedit_char_whitelist=0123456789",
            output_type=pytesseract.Output.DICT,
        )

        texts = data.get("text", [])
        confs = data.get("conf", [])
        digits = "".join(re.findall(r"\d+", " ".join(texts)))

        parsed = int(digits) if digits else 0

        valid_confs = []
        for conf in confs:
            try:
                value = float(conf)
            except (TypeError, ValueError):
                continue
            if value >= 0:
                valid_confs.append(value / 100.0)

        confidence = sum(valid_confs) / len(valid_confs) if valid_confs else 0.0
        return parsed, confidence

    def _read_box_number(self, frame: np.ndarray, region: Region) -> tuple[int, float]:
        roi = frame[
            region.top : region.top + region.height,
            region.left : region.left + region.width,
        ]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        scaled = cv2.resize(gray, None, fx=5.0, fy=5.0, interpolation=cv2.INTER_CUBIC)
        scaled = cv2.normalize(scaled, None, 0, 255, cv2.NORM_MINMAX)
        text = pytesseract.image_to_string(
            scaled,
            config="--psm 7 -c tessedit_char_whitelist=-0123456789",
        )
        primary_text = text.split("(")[0]
        digits = re.findall(r"-?\d+", primary_text)
        value = int(digits[0]) if digits else 0
        return value, 1.0 if digits else 0.0

    def _read_number_clusters(self, frame: np.ndarray, region: Region) -> list[int]:
        roi = frame[
            region.top : region.top + region.height,
            region.left : region.left + region.width,
        ]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        scaled = cv2.resize(gray, None, fx=4.0, fy=4.0, interpolation=cv2.INTER_CUBIC)
        _, binary = cv2.threshold(scaled, 150, 255, cv2.THRESH_BINARY)

        num_labels, _, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
        boxes: list[tuple[int, int, int, int]] = []
        for index in range(1, num_labels):
            x, y, w, h, area = stats[index]
            if area < 100 or h < 60 or w < 20:
                continue
            boxes.append((int(x), int(y), int(w), int(h)))

        boxes.sort()
        clusters: list[list[tuple[int, int, int, int]]] = []
        for box in boxes:
            x, _, w, _ = box
            if not clusters:
                clusters.append([box])
                continue
            last_x, _, last_w, _ = clusters[-1][-1]
            if x - (last_x + last_w) > 30:
                clusters.append([box])
            else:
                clusters[-1].append(box)

        values: list[int] = []
        for cluster in clusters:
            x1 = max(0, min(box[0] for box in cluster) - 12)
            y1 = max(0, min(box[1] for box in cluster) - 12)
            x2 = min(binary.shape[1], max(box[0] + box[2] for box in cluster) + 12)
            y2 = min(binary.shape[0], max(box[1] + box[3] for box in cluster) + 12)
            crop = binary[y1:y2, x1:x2]
            text = pytesseract.image_to_string(
                crop,
                config="--psm 7 -c tessedit_char_whitelist=0123456789",
            )
            digits = re.findall(r"\d+", text)
            if digits:
                values.append(int(digits[-1]))

        return values

    @staticmethod
    def _slot_value(values: list[int], index: int) -> int:
        if index < 0 or index >= len(values):
            return 0
        return values[index]

    def _configure_tesseract(self) -> None:
        default_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        if default_path.exists():
            pytesseract.pytesseract.tesseract_cmd = str(default_path)
