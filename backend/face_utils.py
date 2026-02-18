from __future__ import annotations

from pathlib import Path
import io
import numpy as np
from PIL import Image

import cv2
import face_recognition

CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
FACE_CASCADE = cv2.CascadeClassifier(CASCADE_PATH)


def validate_and_load_image_bytes(image_bytes: bytes) -> np.ndarray:
    if len(image_bytes) > 8 * 1024 * 1024:
        raise ValueError("Image too large. Max 8MB allowed")
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as exc:
        raise ValueError("Invalid image input") from exc
    return np.array(image)


def detect_faces(frame_rgb: np.ndarray) -> list[tuple[int, int, int, int]]:
    gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
    faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=5, minSize=(40, 40))
    # convert x,y,w,h -> top,right,bottom,left
    converted = []
    for x, y, w, h in faces:
        converted.append((y, x + w, y + h, x))
    return converted


def extract_face_embeddings(frame_rgb: np.ndarray) -> list[tuple[np.ndarray, tuple[int, int, int, int]]]:
    locations = detect_faces(frame_rgb)
    if not locations:
        return []
    encodings = face_recognition.face_encodings(frame_rgb, known_face_locations=locations)
    result: list[tuple[np.ndarray, tuple[int, int, int, int]]] = []
    for enc, loc in zip(encodings, locations):
        result.append((enc.astype(np.float32), loc))
    return result


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def serialize_embedding(embedding: np.ndarray) -> bytes:
    return embedding.astype(np.float32).tobytes()


def deserialize_embedding(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32)


def save_image(path: Path, frame_bgr: np.ndarray) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), frame_bgr)
    return str(path)


def frame_to_base64_jpeg(frame_bgr: np.ndarray) -> str:
    import base64

    ok, buf = cv2.imencode(".jpg", frame_bgr)
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("utf-8")
