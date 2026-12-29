import { reactive } from 'vue'
import { api, setCsrfToken, setProfileHeader } from './api'
import type { Profile, Session, Title } from './types'

export const state = reactive({
  ready: false,
  connected: true,
  username: null as string | null,
  authenticated: false,
  profiles: [] as Profile[],
  profile: null as Profile | null,
  authOpen: false,
  profilesOpen: false,
  details: null as Title | null,
  info: '' as '' | 'about' | 'privacy',
  watchlist: new Set<string>(),
  pending: new Set<string>(),
  revision: 0,
  toast: '',
})
let toastTimer: ReturnType<typeof setTimeout>
export function notify(message: string) {
  state.toast = message
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    state.toast = ''
  }, 4000)
}
export async function refreshWatchlist() {
  if (!state.authenticated) {
    state.watchlist = new Set()
    return
  }
  const profileId = state.profile?.id
  const items = await api.get<Title[]>('/watchlist/')
  if (profileId === state.profile?.id) state.watchlist = new Set(items.map((item) => item.slug))
}
export async function applySession(session: Session) {
  setCsrfToken(session.csrf_token)
  state.authenticated = session.authenticated
  state.username = session.username
  state.profiles = session.profiles
  let remembered: number | null = null
  try {
    remembered = Number(sessionStorage.getItem('frame-profile-' + session.username))
  } catch {
    /* Optional preference storage. */
  }
  state.profile = session.profiles.find((profile) => profile.id === remembered) ?? session.profiles[0] ?? null
  setProfileHeader(state.profile?.id ?? null)
  state.revision++
  await refreshWatchlist()
}
export async function bootstrap() {
  try {
    await applySession(await api.get<Session>('/auth/session/'))
    state.connected = true
  } catch {
    state.connected = false
  } finally {
    state.ready = true
  }
}
export async function chooseProfile(profile: Profile) {
  state.profile = profile
  setProfileHeader(profile.id)
  try {
    sessionStorage.setItem('frame-profile-' + state.username, String(profile.id))
  } catch {
    /* Optional. */
  }
  state.watchlist = new Set()
  state.revision++
  state.profilesOpen = false
  try {
    await refreshWatchlist()
  } catch (error) {
    notify((error as Error).message)
  }
}
export async function toggleWatchlist(title: Title) {
  if (!state.authenticated) {
    state.authOpen = true
    return
  }
  if (state.pending.has(title.slug)) return
  const profileId = state.profile?.id
  const saved = state.watchlist.has(title.slug)
  state.pending.add(title.slug)
  try {
    if (saved) await api.delete('/watchlist/' + title.slug + '/')
    else await api.put('/watchlist/' + title.slug + '/')
    if (profileId === state.profile?.id) {
      if (saved) state.watchlist.delete(title.slug)
      else state.watchlist.add(title.slug)
      notify(saved ? 'Removed from My List.' : 'A good story, saved for later.')
    }
  } catch (error) {
    notify((error as Error).message)
  } finally {
    state.pending.delete(title.slug)
  }
}
export async function signOut() {
  try {
    const result = await api.post<{ csrf_token: string }>('/auth/logout/', {})
    await applySession({ authenticated: false, username: null, profiles: [], csrf_token: result.csrf_token })
    notify('You’re signed out. See you next story.')
  } catch (error) {
    notify((error as Error).message)
  }
}
