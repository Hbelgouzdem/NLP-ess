/** Requête GET réutilisable avec annulation et rafraîchissement. */
import { useEffect, useState } from 'react'
import { api } from '../api/client'

/** Charge une ressource, éventuellement à intervalles réguliers. */
export function useQuery<T>(path: string | null, interval = 0) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(Boolean(path))
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    let active = true
    const load = async () => {
      try {
        const value = await api<T>(path, {signal: controller.signal})
        if (active) { setData(value); setError('') }
      } catch (reason) {
        if (active) setError((reason as Error).message)
      } finally {
        if (active) setLoading(false)
      }
    }
    setLoading(true)
    void load()
    const timer = interval ? setInterval(load, interval) : undefined
    return () => { active = false; controller.abort(); clearInterval(timer) }
  }, [path, interval, revision])
  return {data, error, loading, refresh: () => setRevision(value => value + 1), setData}
}
