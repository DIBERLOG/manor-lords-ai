from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field


class Region(BaseModel):
    left: int
    top: int
    width: int
    height: int


class Point(BaseModel):
    x: int
    y: int


class Thresholds(BaseModel):
    food_min: int = 15
    firewood_min: int = 12
    timber_min: int = 8
    housing_free_min: int = 2


class ResourceRegions(BaseModel):
    food: Region
    firewood: Region
    timber: Region
    housing_free: Region


class TopBarRegions(BaseModel):
    right_resources: Region
    housing_free: Region


class TopBarSlots(BaseModel):
    timber: int = 3
    firewood: int = 2
    food: int = 0


class AlertRegions(BaseModel):
    notifications: Region


class LLMConfig(BaseModel):
    enabled: bool = False
    endpoint: str = "http://127.0.0.1:11434/api/generate"
    model: str = "qwen3:8b"
    timeout_seconds: float = 60.0
    temperature: float = 0.2


class ActionMap(BaseModel):
    open_build_menu: Point
    tab_forestry: Point
    tab_housing: Point
    build_hunting_camp: Point
    build_woodcutter: Point
    build_logging_camp: Point
    build_burgage_plot: Point
    card_slot_1: Point
    card_slot_2: Point
    card_slot_3: Point
    card_slot_4: Point
    card_slot_5: Point
    card_slot_6: Point
    placement_slots: list[Point] = Field(default_factory=list)


class AppConfig(BaseModel):
    capture_region: Region
    capture_window_title: str | None = None
    poll_interval_seconds: float = 2.0
    resource_regions: ResourceRegions
    top_bar_regions: TopBarRegions | None = None
    top_bar_slots: TopBarSlots | None = None
    alert_regions: AlertRegions | None = None
    llm: LLMConfig | None = None
    thresholds: Thresholds = Field(default_factory=Thresholds)
    actions: ActionMap


def load_config(path: str | Path) -> AppConfig:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return AppConfig.model_validate(data)
