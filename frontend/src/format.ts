export function runtime(minutes: number): string {
  return minutes < 60
    ? minutes + 'm'
    : Math.floor(minutes / 60) + 'h ' + (minutes % 60 ? (minutes % 60) + 'm' : '')
}
export function timestamp(seconds: number): string {
  const safe = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0
  return Math.floor(safe / 60) + ':' + String(safe % 60).padStart(2, '0')
}
export function progressPercent(position: number, duration: number): number {
  return duration > 0 ? Math.min(100, Math.max(0, (position / duration) * 100)) : 0
}
