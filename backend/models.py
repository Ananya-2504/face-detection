from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    role: str


class MissingPersonOut(BaseModel):
    id: int
    name: str
    age: Optional[int]
    description: Optional[str]
    image_path: str
    created_at: str


class CameraStartRequest(BaseModel):
    feed_sources: list[int] = Field(default_factory=lambda: [0])
    frame_skip: int = 5


class ThresholdRequest(BaseModel):
    threshold: float = Field(0.55, ge=0.0, le=1.0)


class DetectionLogOut(BaseModel):
    id: int
    missing_person_id: int
    person_name: Optional[str]
    feed_id: str
    confidence: float
    snapshot_path: Optional[str]
    detected_at: str
    bbox_x: int
    bbox_y: int
    bbox_w: int
    bbox_h: int


class HeatmapCell(BaseModel):
    cell_x: int
    cell_y: int
    hits: int
