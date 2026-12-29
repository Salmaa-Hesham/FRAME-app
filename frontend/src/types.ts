export interface Genre {
  name: string
  slug: string
}
export interface Video {
  id: number
  season: number
  episode: number
  name: string
  synopsis: string
  duration_seconds: number
}
export interface Title {
  id: number
  slug: string
  name: string
  kind: 'movie' | 'series'
  synopsis: string
  tagline: string
  year: number
  maturity: number
  runtime_minutes: number
  artwork: string
  accent: string
  featured: boolean
  trending_rank: number
  genres: Genre[]
  videos: Video[]
}
export interface Profile {
  id: number
  name: string
  color: string
  is_kids: boolean
}
export interface Session {
  authenticated: boolean
  username: string | null
  profiles: Profile[]
  csrf_token: string
}
export interface Progress {
  video_id: number
  position_seconds: number
  completed: boolean
  duration_seconds: number
  updated_at: string
  title: Title
}
export interface Rail {
  id: string
  name: string
  subtitle: string
  titles: Title[]
}
export interface Home {
  featured: Title | null
  rails: Rail[]
  continue_watching: Progress[]
}
export interface CatalogPage {
  count: number
  next: string | null
  previous: string | null
  results: Title[]
}
export interface Playback {
  video: Pick<Video, 'id' | 'name' | 'episode' | 'season'>
  title: Title
  url: string
  duration_seconds: number
  position_seconds: number
  sample_notice: string
}
