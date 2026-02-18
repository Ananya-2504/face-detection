# Smart Missing Person Alert

A modular full-stack AI platform to register missing persons, process live/simulated CCTV webcam feeds, and trigger real-time alerts when a face match is detected.

## Architecture

- **Frontend:** React + Vite + TailwindCSS
- **Backend:** FastAPI + OpenCV + face_recognition + SQLite
- **Realtime:** WebSocket alerts (`/ws/alerts`)
- **Auth:** Role-based login (`admin` / `viewer`)
- **Matching:** Cosine similarity on serialized NumPy face embeddings
- **Detection ops:** Multi-face detection, frame skipping (every 5th frame default), threaded camera workers
- **Advanced analytics:** Detection logs + heatmap aggregation

## Project Structure

```text
backend/
  main.py
  face_utils.py
  database.py
  models.py
  requirements.txt
frontend/
  components/
  pages/
  services/
  App.jsx
  main.jsx
  index.css
  package.json
```

## Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

FastAPI Swagger docs: `http://localhost:8000/docs`

### Default Roles

- `admin` / `admin123` (can upload persons and control camera)
- `viewer` / `viewer123` (read-only monitoring)

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:5173`, backend on `http://localhost:8000`.

## Core APIs

- `POST /login`
- `POST /upload-missing` (admin)
- `GET /missing-persons`
- `POST /start-camera` (admin)
- `POST /stop-camera` (admin)
- `POST /threshold` (admin)
- `GET /detection-logs`
- `GET /detection-heatmap`
- `GET /feed-frames`
- `WS /ws/alerts`

## Notes for Cloud-Ready Scaling

- Camera workers are thread-based and isolated by feed IDs.
- SQLite can be replaced by Postgres with minimal repository-layer changes.
- WebSocket manager is central and can be replaced by Redis pub/sub for horizontal scaling.
- Snapshot and upload storage can move to object storage (S3/GCS).
