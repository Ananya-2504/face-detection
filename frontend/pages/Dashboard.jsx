import { useEffect, useMemo, useState } from 'react'
import UploadForm from '../components/UploadForm'
import PersonsList from '../components/PersonsList'
import FeedGrid from '../components/FeedGrid'
import AlertsPanel from '../components/AlertsPanel'
import HeatmapPanel from '../components/HeatmapPanel'
import {
  fetchDetectionLogs,
  fetchFeedFrames,
  fetchHeatmap,
  fetchMissingPersons,
  openAlertsSocket,
  startCamera,
  stopCamera,
  updateThreshold,
  uploadMissing,
} from '../services/api'

export default function Dashboard({ auth, onLogout }) {
  const [persons, setPersons] = useState([])
  const [alerts, setAlerts] = useState([])
  const [feeds, setFeeds] = useState([])
  const [threshold, setThreshold] = useState(0.55)
  const [heatmap, setHeatmap] = useState([])

  const isAdmin = useMemo(() => auth.role === 'admin', [auth.role])

  const loadData = async () => {
    const [personData, feedData, logs, hm] = await Promise.all([
      fetchMissingPersons(auth.token),
      fetchFeedFrames(auth.token),
      fetchDetectionLogs(auth.token),
      fetchHeatmap(auth.token),
    ])
    setPersons(personData)
    setFeeds(feedData)
    setAlerts(logs.map((l) => ({ ...l, confidence_pct: Number((l.confidence * 100).toFixed(2)) })))
    setHeatmap(hm)
  }

  useEffect(() => {
    loadData()
    const ws = openAlertsSocket((msg) => setAlerts((prev) => [msg, ...prev].slice(0, 100)))
    const interval = setInterval(async () => {
      const [feedData, hm] = await Promise.all([fetchFeedFrames(auth.token), fetchHeatmap(auth.token)])
      setFeeds(feedData)
      setHeatmap(hm)
    }, 1500)

    return () => {
      ws.close()
      clearInterval(interval)
    }
  }, [])

  const handleUpload = async (formData) => {
    await uploadMissing(auth.token, formData)
    await loadData()
  }

  const handleThreshold = async (value) => {
    setThreshold(value)
    await updateThreshold(auth.token, value)
  }

  return (
    <div className="min-h-screen bg-slate-950 p-6 text-white">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Smart Missing Person Alert Dashboard</h1>
          <p className="text-sm text-slate-300">Role: {auth.role}</p>
        </div>
        <button onClick={onLogout} className="rounded bg-slate-800 px-4 py-2">Logout</button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="space-y-4">
          <UploadForm disabled={!isAdmin} onSubmit={handleUpload} />
          <PersonsList persons={persons} />
          <div className="rounded-lg bg-slate-900 p-4">
            <h2 className="mb-2 text-lg font-semibold">Controls</h2>
            <div className="space-y-3">
              <label className="block text-sm">Confidence Threshold: {threshold.toFixed(2)}</label>
              <input
                disabled={!isAdmin}
                type="range"
                min="0.4"
                max="0.95"
                step="0.01"
                value={threshold}
                onChange={(e) => handleThreshold(Number(e.target.value))}
                className="w-full"
              />
              <div className="flex gap-2">
                <button disabled={!isAdmin} className="rounded bg-indigo-500 px-3 py-2 disabled:bg-slate-700" onClick={() => startCamera(auth.token, [0, 0], 5)}>Start CCTV Feeds</button>
                <button disabled={!isAdmin} className="rounded bg-rose-500 px-3 py-2 disabled:bg-slate-700" onClick={() => stopCamera(auth.token)}>Stop Feeds</button>
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <FeedGrid feeds={feeds} />
          <AlertsPanel alerts={alerts} />
          <HeatmapPanel cells={heatmap} />
        </div>
      </div>
    </div>
  )
}
