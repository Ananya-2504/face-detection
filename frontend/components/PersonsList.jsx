export default function PersonsList({ persons }) {
  return (
    <div className="rounded-lg bg-slate-900 p-4">
      <h2 className="mb-2 text-lg font-semibold">Registered Missing Persons</h2>
      <div className="max-h-56 space-y-2 overflow-auto">
        {persons.map((p) => (
          <div key={p.id} className="rounded bg-slate-800 p-2 text-sm">
            <p className="font-semibold">{p.name}</p>
            <p>Age: {p.age || 'N/A'}</p>
            <p className="text-slate-300">{p.description || 'No details'}</p>
          </div>
        ))}
        {!persons.length && <p className="text-sm text-slate-400">No records yet.</p>}
      </div>
    </div>
  )
}
