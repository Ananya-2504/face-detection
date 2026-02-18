from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import secrets
import threading
import time
from typing import Any

import cv2
import numpy as np
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from database import get_conn, init_db
from face_utils import (
    cosine_similarity,
    deserialize_embedding,
    extract_face_embeddings,
    frame_to_base64_jpeg,
    save_image,
    serialize_embedding,
    validate_and_load_image_bytes,
)
from models import CameraStartRequest, DetectionLogOut, HeatmapCell, LoginRequest, LoginResponse, MissingPersonOut

app = FastAPI(
    title="Smart Missing Person Alert API",
    version="1.0.0",
    description="Real-time AI missing person detection service with alerts, CCTV stream processing, and detection heatmaps.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "viewer": {"password": "viewer123", "role": "viewer"},
}
TOKENS: dict[str, dict[str, str]] = {}
security = HTTPBearer()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
SNAPSHOT_DIR = BASE_DIR / "storage" / "snapshots"

threshold_lock = threading.Lock()
matching_threshold = 0.55


class WebSocketManager:
    def __init__(self) -> None:
        self.connections: list[WebSocket] = []
        self.lock = threading.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        with self.lock:
            self.connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        with self.lock:
            if websocket in self.connections:
                self.connections.remove(websocket)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        stale: list[WebSocket] = []
        for ws in list(self.connections):
            try:
                await ws.send_json(payload)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.disconnect(ws)


ws_manager = WebSocketManager()


class CameraWorker:
    def __init__(self, feed_id: str, source: int, frame_skip: int = 5):
        self.feed_id = feed_id
        self.source = source
        self.frame_skip = max(1, frame_skip)
        self.running = False
        self.thread: threading.Thread | None = None
        self.latest_frame_b64 = ""
        self._counter = 0

    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

    def _loop(self) -> None:
        cap = cv2.VideoCapture(self.source)
        if not cap.isOpened():
            self.running = False
            return

        while self.running:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.1)
                continue

            self.latest_frame_b64 = frame_to_base64_jpeg(frame)
            self._counter += 1
            if self._counter % self.frame_skip != 0:
                continue

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            detections = extract_face_embeddings(frame_rgb)
            if detections:
                handle_frame_detections(self.feed_id, frame, detections)

        cap.release()


camera_workers: dict[str, CameraWorker] = {}


def get_auth(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict[str, str]:
    token = credentials.credentials
    session = TOKENS.get(token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return session


def require_admin(user: dict[str, str] = Depends(get_auth)) -> dict[str, str]:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


def get_missing_persons_with_embeddings() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM missing_persons").fetchall()
        output = []
        for row in rows:
            output.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "embedding": deserialize_embedding(row["embedding"]),
                }
            )
        return output


def handle_frame_detections(feed_id: str, frame_bgr: np.ndarray, detections: list[tuple[np.ndarray, tuple[int, int, int, int]]]) -> None:
    registered = get_missing_persons_with_embeddings()
    if not registered:
        return

    global matching_threshold
    with threshold_lock:
        threshold = matching_threshold

    for embedding, loc in detections:
        best_person = None
        best_score = -1.0
        for person in registered:
            score = cosine_similarity(embedding, person["embedding"])
            if score > best_score:
                best_score = score
                best_person = person

        if best_person and best_score >= threshold:
            top, right, bottom, left = loc
            cv2.rectangle(frame_bgr, (left, top), (right, bottom), (0, 255, 0), 2)
            snapshot_name = f"{feed_id}_{best_person['id']}_{int(time.time() * 1000)}.jpg"
            snapshot_path = save_image(SNAPSHOT_DIR / snapshot_name, frame_bgr)

            with get_conn() as conn:
                conn.execute(
                    """
                    INSERT INTO detection_logs (
                      missing_person_id, feed_id, confidence, snapshot_path, bbox_x, bbox_y, bbox_w, bbox_h
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        best_person["id"],
                        feed_id,
                        float(best_score),
                        snapshot_path,
                        left,
                        top,
                        right - left,
                        bottom - top,
                    ),
                )


def build_person_payload(row: Any) -> MissingPersonOut:
    return MissingPersonOut(
        id=row["id"],
        name=row["name"],
        age=row["age"],
        description=row["description"],
        image_path=row["image_path"],
        created_at=row["created_at"],
    )


@app.on_event("startup")
def startup() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    init_db()


@app.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    user = USERS.get(payload.username)
    if not user or user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = secrets.token_hex(16)
    TOKENS[token] = {"username": payload.username, "role": user["role"]}
    return LoginResponse(access_token=token, role=user["role"])


@app.post("/upload-missing")
async def upload_missing_person(
    name: str = Form(...),
    age: int | None = Form(None),
    description: str | None = Form(None),
    image: UploadFile = File(...),
    _: dict[str, str] = Depends(require_admin),
):
    if image.content_type not in {"image/jpeg", "image/jpg", "image/png"}:
        raise HTTPException(status_code=400, detail="Only JPG/PNG images are allowed")

    contents = await image.read()
    try:
        frame_rgb = validate_and_load_image_bytes(contents)
        faces = extract_face_embeddings(frame_rgb)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not faces:
        raise HTTPException(status_code=400, detail="No face detected in uploaded image")

    embedding, _ = faces[0]
    file_name = f"{int(time.time() * 1000)}_{image.filename}"
    image_path = str(UPLOAD_DIR / file_name)
    with open(image_path, "wb") as out:
        out.write(contents)

    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO missing_persons (name, age, description, image_path, embedding)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, age, description, image_path, serialize_embedding(embedding)),
        )
        person_id = cursor.lastrowid

    return {"message": "Missing person registered", "id": person_id}


@app.get("/missing-persons", response_model=list[MissingPersonOut])
def list_missing_persons(user: dict[str, str] = Depends(get_auth)):
    _ = user
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM missing_persons ORDER BY id DESC").fetchall()
    return [build_person_payload(row) for row in rows]


@app.post("/start-camera")
def start_camera(req: CameraStartRequest, _: dict[str, str] = Depends(require_admin)):
    started = []
    for idx, source in enumerate(req.feed_sources):
        feed_id = f"feed-{idx + 1}"
        worker = camera_workers.get(feed_id)
        if worker and worker.running:
            continue
        worker = CameraWorker(feed_id=feed_id, source=source, frame_skip=req.frame_skip)
        camera_workers[feed_id] = worker
        worker.start()
        started.append(feed_id)

    return {"started_feeds": started, "active_feeds": [fid for fid, w in camera_workers.items() if w.running]}


@app.post("/stop-camera")
def stop_camera(_: dict[str, str] = Depends(require_admin)):
    stopped = []
    for feed_id, worker in camera_workers.items():
        if worker.running:
            worker.stop()
            stopped.append(feed_id)
    return {"stopped_feeds": stopped}


@app.post("/threshold")
def set_threshold(value: float = Form(...), _: dict[str, str] = Depends(require_admin)):
    if value < 0 or value > 1:
        raise HTTPException(status_code=400, detail="Threshold must be in [0, 1]")
    global matching_threshold
    with threshold_lock:
        matching_threshold = value
    return {"threshold": matching_threshold}


@app.get("/detection-logs", response_model=list[DetectionLogOut])
def detection_logs(user: dict[str, str] = Depends(get_auth)):
    _ = user
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT d.*, m.name as person_name
            FROM detection_logs d
            LEFT JOIN missing_persons m ON m.id = d.missing_person_id
            ORDER BY d.id DESC
            LIMIT 200
            """
        ).fetchall()

    return [
        DetectionLogOut(
            id=row["id"],
            missing_person_id=row["missing_person_id"],
            person_name=row["person_name"],
            feed_id=row["feed_id"],
            confidence=row["confidence"],
            snapshot_path=row["snapshot_path"],
            detected_at=row["detected_at"],
            bbox_x=row["bbox_x"],
            bbox_y=row["bbox_y"],
            bbox_w=row["bbox_w"],
            bbox_h=row["bbox_h"],
        )
        for row in rows
    ]


@app.get("/detection-heatmap", response_model=list[HeatmapCell])
def detection_heatmap(grid_size: int = 8, user: dict[str, str] = Depends(get_auth)):
    _ = user
    with get_conn() as conn:
        rows = conn.execute("SELECT bbox_x, bbox_y FROM detection_logs").fetchall()

    if grid_size <= 0:
        raise HTTPException(status_code=400, detail="grid_size must be positive")

    heatmap: dict[tuple[int, int], int] = {}
    for row in rows:
        cell = (row["bbox_x"] // max(1, 640 // grid_size), row["bbox_y"] // max(1, 480 // grid_size))
        heatmap[cell] = heatmap.get(cell, 0) + 1

    return [HeatmapCell(cell_x=k[0], cell_y=k[1], hits=v) for k, v in sorted(heatmap.items())]


@app.websocket("/ws/alerts")
async def alerts_socket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@app.get("/feed-frames")
def get_feed_frames(user: dict[str, str] = Depends(get_auth)):
    _ = user
    payload = []
    for feed_id, worker in camera_workers.items():
        payload.append({"feed_id": feed_id, "frame": worker.latest_frame_b64, "running": worker.running})
    return payload


@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.on_event("shutdown")
def shutdown() -> None:
    for worker in camera_workers.values():
        worker.stop()


# Background broadcaster for new detections

def alert_broadcaster() -> None:
    last_id = 0
    while True:
        time.sleep(1)
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT d.id, d.feed_id, d.confidence, d.detected_at, d.snapshot_path, m.name as person_name
                FROM detection_logs d
                JOIN missing_persons m ON m.id = d.missing_person_id
                WHERE d.id > ?
                ORDER BY d.id ASC
                """,
                (last_id,),
            ).fetchall()

        for row in rows:
            payload = {
                "id": row["id"],
                "type": "match_alert",
                "feed_id": row["feed_id"],
                "person_name": row["person_name"],
                "confidence": row["confidence"],
                "confidence_pct": round(float(row["confidence"]) * 100, 2),
                "detected_at": row["detected_at"],
                "snapshot_path": row["snapshot_path"],
            }
            import asyncio

            asyncio.run(ws_manager.broadcast(payload))
            last_id = row["id"]


threading.Thread(target=alert_broadcaster, daemon=True).start()
