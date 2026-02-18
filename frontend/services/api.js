const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const authHeader = (token) => ({ Authorization: `Bearer ${token}` })

export async function login(username, password) {
  const res = await fetch(`${API_URL}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) throw new Error('Login failed')
  return res.json()
}

export async function fetchMissingPersons(token) {
  const res = await fetch(`${API_URL}/missing-persons`, { headers: authHeader(token) })
  if (!res.ok) throw new Error('Failed to fetch missing persons')
  return res.json()
}

export async function uploadMissing(token, formData) {
  const res = await fetch(`${API_URL}/upload-missing`, {
    method: 'POST',
    headers: authHeader(token),
    body: formData,
  })
  if (!res.ok) throw new Error((await res.json()).detail || 'Upload failed')
  return res.json()
}

export async function startCamera(token, feedSources, frameSkip = 5) {
  const res = await fetch(`${API_URL}/start-camera`, {
    method: 'POST',
    headers: { ...authHeader(token), 'Content-Type': 'application/json' },
    body: JSON.stringify({ feed_sources: feedSources, frame_skip: frameSkip }),
  })
  if (!res.ok) throw new Error('Failed to start camera')
  return res.json()
}

export async function stopCamera(token) {
  const res = await fetch(`${API_URL}/stop-camera`, {
    method: 'POST',
    headers: authHeader(token),
  })
  if (!res.ok) throw new Error('Failed to stop camera')
  return res.json()
}

export async function updateThreshold(token, value) {
  const formData = new FormData()
  formData.append('value', value)
  const res = await fetch(`${API_URL}/threshold`, {
    method: 'POST',
    headers: authHeader(token),
    body: formData,
  })
  if (!res.ok) throw new Error('Failed to update threshold')
  return res.json()
}

export async function fetchFeedFrames(token) {
  const res = await fetch(`${API_URL}/feed-frames`, { headers: authHeader(token) })
  if (!res.ok) throw new Error('Failed to fetch feed frames')
  return res.json()
}

export async function fetchDetectionLogs(token) {
  const res = await fetch(`${API_URL}/detection-logs`, { headers: authHeader(token) })
  if (!res.ok) throw new Error('Failed to fetch logs')
  return res.json()
}

export async function fetchHeatmap(token) {
  const res = await fetch(`${API_URL}/detection-heatmap`, { headers: authHeader(token) })
  if (!res.ok) throw new Error('Failed to fetch heatmap')
  return res.json()
}

export function openAlertsSocket(onMessage) {
  const ws = new WebSocket(`${API_URL.replace('http', 'ws')}/ws/alerts`)
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    onMessage(data)
  }
  const ping = setInterval(() => {
    if (ws.readyState === WebSocket.OPEN) ws.send('ping')
  }, 5000)
  ws.onclose = () => clearInterval(ping)
  return ws
}
