export default function FeedGrid({ feeds }) {
  return (
    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
      {feeds.map((feed) => (
        <div key={feed.feed_id} className="rounded-lg bg-slate-900 p-2">
          <p className="mb-2 text-sm text-slate-300">{feed.feed_id} {feed.running ? '●' : '○'}</p>
          {feed.frame ? (
            <img className="h-48 w-full rounded object-cover" src={`data:image/jpeg;base64,${feed.frame}`} alt={feed.feed_id} />
          ) : (
            <div className="flex h-48 items-center justify-center rounded bg-slate-800 text-slate-500">No frame</div>
          )}
        </div>
      ))}
    </div>
  )
}
