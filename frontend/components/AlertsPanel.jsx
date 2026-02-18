export default function AlertsPanel({ alerts }) {
  return (
    <div className="rounded-lg bg-slate-900 p-4">
      <h2 className="mb-2 text-lg font-semibold">Real-time Alerts</h2>
      <div className="max-h-56 space-y-2 overflow-auto">
        {alerts.map((a) => (
          <div key={a.id} className="rounded bg-red-950/40 p-2 text-sm">
            <p className="font-semibold">{a.person_name}</p>
            <p>Feed: {a.feed_id}</p>
            <p>Match Confidence: {a.confidence_pct}%</p>
            <p className="text-slate-300">{a.detected_at}</p>
          </div>
        ))}
        {!alerts.length && <p className="text-sm text-slate-400">No alerts yet.</p>}
      </div>
    </div>
  )
}
