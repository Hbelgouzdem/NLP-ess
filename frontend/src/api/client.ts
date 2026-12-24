/** Transport authentifié, lecture JSON et téléchargements privés. */
export const token = {
  get: () => sessionStorage.getItem('docuflow-token') ?? '',
  set: (value: string) => value ? sessionStorage.setItem('docuflow-token', value) : sessionStorage.removeItem('docuflow-token'),
}

/** Retourne une réponse autorisée et remonte un message API lisible. */
async function request(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers)
  if (token.get()) headers.set('Authorization', 'Bearer ' + token.get())
  if (typeof init?.body === 'string') headers.set('Content-Type', 'application/json')
  const response = await fetch('/api' + path, { ...init, headers })
  if (!response.ok) {
    if (response.status === 401 && path !== '/auth/login') {
      token.set('')
      window.dispatchEvent(new Event('docuflow-logout'))
    }
    const data = await response.json().catch(() => null)
    const message = Array.isArray(data?.detail) ? data.detail.map((item: { msg?: string }) => item.msg).join(' · ') : data?.detail
    throw new Error(typeof message === 'string' ? message : response.status === 413 ? 'Taille de téléversement dépassée / Upload limit exceeded' : 'HTTP ' + response.status)
  }
  return response
}

/** Décode un contrat JSON typé. */
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await request(path, init)
  return response.status === 204 ? undefined as T : response.json()
}

/** Construit une mutation JSON. */
export const json = (body: unknown, method = 'POST'): RequestInit => ({ method, body: JSON.stringify(body) })

/** Charge un résultat binaire avec le jeton courant. */
export async function blob(path: string, signal?: AbortSignal) {
  return (await request(path, { signal })).blob()
}

/** Enregistre un fichier privé dans les téléchargements du navigateur. */
export async function download(path: string, name: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await blob(path))
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
