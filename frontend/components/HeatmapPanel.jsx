export default function HeatmapPanel({ cells }) {
  return (
    <div className="rounded-lg bg-slate-900 p-4">
      <h2 className="mb-2 text-lg font-semibold">Detection Heatmap Log</h2>
      <div className="grid grid-cols-4 gap-2">
        {cells.slice(0, 16).map((c, idx) => (
          <div key={idx} className="rounded bg-slate-800 p-2 text-xs">
            <p>Cell ({c.cell_x},{c.cell_y})</p>
            <p className="font-semibold text-orange-300">Hits: {c.hits}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
