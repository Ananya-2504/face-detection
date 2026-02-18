import { useState } from 'react'

export default function UploadForm({ disabled, onSubmit }) {
  const [name, setName] = useState('')
  const [age, setAge] = useState('')
  const [description, setDescription] = useState('')
  const [image, setImage] = useState(null)

  const submit = async (e) => {
    e.preventDefault()
    if (!image) return
    const form = new FormData()
    form.append('name', name)
    form.append('age', age)
    form.append('description', description)
    form.append('image', image)
    await onSubmit(form)
    setName('')
    setAge('')
    setDescription('')
    setImage(null)
  }

  return (
    <form onSubmit={submit} className="space-y-3 rounded-lg bg-slate-900 p-4">
      <h2 className="text-lg font-semibold">Upload Missing Person</h2>
      <input disabled={disabled} className="w-full rounded bg-slate-800 p-2" placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required />
      <input disabled={disabled} className="w-full rounded bg-slate-800 p-2" placeholder="Age" value={age} onChange={(e) => setAge(e.target.value)} />
      <textarea disabled={disabled} className="w-full rounded bg-slate-800 p-2" placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
      <input disabled={disabled} type="file" accept="image/*" onChange={(e) => setImage(e.target.files?.[0])} required />
      <button disabled={disabled} className="w-full rounded bg-emerald-500 p-2 font-semibold disabled:bg-slate-700">Register</button>
    </form>
  )
}
