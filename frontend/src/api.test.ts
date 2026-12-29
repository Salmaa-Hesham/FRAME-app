import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api, setCsrfToken, setProfileHeader } from './api'
import { progressPercent, timestamp } from './format'
afterEach(() => {
  vi.unstubAllGlobals()
  setCsrfToken('')
  setProfileHeader(null)
})
describe('same-origin session API', () => {
  it('sends CSRF and the selected profile on writes', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ saved: true }), { headers: { 'content-type': 'application/json' } }),
      )
    vi.stubGlobal('fetch', fetcher)
    setCsrfToken('rotated-token')
    setProfileHeader(42)
    await api.put('/watchlist/orbital/')
    const [url, options] = fetcher.mock.calls[0]!
    expect(url).toBe('/api/v1/watchlist/orbital/')
    expect(options.credentials).toBe('same-origin')
    expect(options.headers.get('X-CSRFToken')).toBe('rotated-token')
    expect(options.headers.get('X-Profile-ID')).toBe('42')
  })
  it('removes the previous profile header on sign-out', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({}), { headers: { 'content-type': 'application/json' } }),
      )
    vi.stubGlobal('fetch', fetcher)
    setProfileHeader(42)
    setProfileHeader(null)
    await api.get('/home/')
    expect(fetcher.mock.calls[0]![1].headers.has('X-Profile-ID')).toBe(false)
  })
  it('keeps queued playback writes bound to their original profile', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({}), { headers: { 'content-type': 'application/json' } }),
      )
    vi.stubGlobal('fetch', fetcher)
    setProfileHeader(99)
    await api.post('/progress/', { video_id: 1, position_seconds: 2 }, { headers: { 'X-Profile-ID': '42' } })
    expect(fetcher.mock.calls[0]![1].headers.get('X-Profile-ID')).toBe('42')
  })
  it('handles empty successful deletion responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })))
    expect(await api.delete('/watchlist/orbital/')).toBeUndefined()
  })
  it('turns structured validation into a useful error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: { password: ['Too short.'] }, request_id: 'trace' }), {
          status: 400,
          headers: { 'content-type': 'application/json' },
        }),
      ),
    )
    await expect(api.post('/auth/register/', {})).rejects.toThrow('password: Too short.')
  })
  it('distinguishes connection failures', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(api.get('/home/')).rejects.toBeInstanceOf(ApiError)
  })
})
describe('playback UI bounds', () => {
  it('keeps scrubber progress within the track', () => {
    expect(progressPercent(-5, 20)).toBe(0)
    expect(progressPercent(30, 20)).toBe(100)
    expect(progressPercent(5, 0)).toBe(0)
  })
  it('formats invalid or negative playback times safely', () => {
    expect(timestamp(-4)).toBe('0:00')
    expect(timestamp(NaN)).toBe('0:00')
    expect(timestamp(125)).toBe('2:05')
  })
})
