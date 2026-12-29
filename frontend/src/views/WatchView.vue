<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, ArrowRight, Check, LoaderCircle, RotateCcw } from '@lucide/vue'
import { api } from '../api'
import { state } from '../state'
import type { Playback } from '../types'
import { timestamp } from '../format'
const route = useRoute(),
  router = useRouter(),
  video = ref<HTMLVideoElement>()
const playback = ref<Playback | null>(null),
  loading = ref(true),
  error = ref(''),
  syncError = ref(''),
  saved = ref(false),
  ended = ref(false)
let viewEventId = crypto.randomUUID(),
  sentEvent = false,
  lastSaved = -1,
  lastTime = 0,
  disposed = false
let queue: Promise<unknown> = Promise.resolve()
const videoId = Number(route.params.id)
const playbackProfileId = state.profile?.id
const nextVideo = computed(() => {
  if (!playback.value) return null
  const index = playback.value.title.videos.findIndex((item) => item.id === videoId)
  return playback.value.title.videos[index + 1] ?? null
})
async function load() {
  if (!state.authenticated) {
    state.authOpen = true
    await router.replace('/')
    return
  }
  loading.value = true
  error.value = ''
  try {
    playback.value = await api.get<Playback>('/videos/' + videoId + '/play/')
  } catch (caught) {
    error.value = (caught as Error).message
  } finally {
    loading.value = false
  }
}
function metadata() {
  if (video.value && playback.value) {
    video.value.currentTime = Math.min(
      playback.value.position_seconds,
      Math.max(0, video.value.duration - 0.5),
    )
  }
}
async function recordPlay() {
  if (sentEvent) return
  sentEvent = true
  try {
    await api.post(
      '/events/',
      { event_id: viewEventId, video_id: videoId },
      { headers: { 'X-Profile-ID': String(playbackProfileId) } },
    )
  } catch {
    sentEvent = false
    syncError.value = 'Your viewing activity hasn’t synced yet.'
  }
}
function saveProgress(final = false) {
  const element = video.value
  if (!element || !playback.value || loading.value) return
  const position = Math.min(Math.floor(element.currentTime), playback.value.duration_seconds)
  if (position === lastSaved && !final) return
  lastSaved = position
  saved.value = false
  queue = queue
    .catch(() => undefined)
    .then(() =>
      api.post(
        '/progress/',
        { video_id: videoId, position_seconds: position },
        { keepalive: final, headers: { 'X-Profile-ID': String(playbackProfileId) } },
      ),
    )
    .then(() => {
      if (!disposed) {
        saved.value = true
        syncError.value = ''
      }
    })
    .catch(() => {
      if (!disposed) {
        lastSaved = -1
        syncError.value = 'Your progress couldn’t sync. Please try again.'
      }
    })
}
function timeUpdate() {
  if (video.value && Math.abs(video.value.currentTime - lastTime) >= 2) {
    lastTime = video.value.currentTime
    saveProgress()
  }
}
function finish() {
  ended.value = true
  saveProgress(true)
}
function retrySync() {
  saveProgress(true)
  if (!sentEvent) void recordPlay()
}
function replay() {
  ended.value = false
  if (video.value) {
    video.value.currentTime = 0
    void video.value.play()
  }
  viewEventId = crypto.randomUUID()
  sentEvent = false
}
function beforeExit() {
  saveProgress(true)
}
onMounted(() => {
  void load()
  window.addEventListener('pagehide', beforeExit)
})
onBeforeUnmount(() => {
  saveProgress(true)
  disposed = true
  window.removeEventListener('pagehide', beforeExit)
})
</script>
<template>
  <main id="main" class="watch-page">
    <header class="watch-header">
      <button class="player-back" @click="router.push('/')">
        <ArrowLeft :size="20" />
        <span>Back to discover</span>
      </button>
      <RouterLink to="/" class="wordmark" aria-label="FRAME home">
        FRAME
        <span>®</span>
      </RouterLink>
      <div class="watch-profile">
        <span class="mint-dot"></span>
        {{ state.profile?.name }}
      </div>
    </header>
    <div v-if="loading" class="player-loading" role="status">
      <LoaderCircle :size="30" class="spin" />
      <p>Setting the scene…</p>
    </div>
    <div v-else-if="error" class="error-state">
      <h1>A short intermission.</h1>
      <p>{{ error }}</p>
      <button class="button button-primary" @click="load">Try again</button>
    </div>
    <template v-else-if="playback">
      <section class="player-shell" aria-label="Video player">
        <video
          ref="video"
          :src="playback.url"
          controls
          autoplay
          muted
          playsinline
          preload="metadata"
          :aria-label="'Sample preview for ' + playback.title.name"
          @loadedmetadata="metadata"
          @playing="recordPlay"
          @timeupdate="timeUpdate"
          @pause="saveProgress()"
          @ended="finish"
          @error="error = 'The video could not load. Please try again.'"
        ></video>
      </section>
      <div class="player-information">
        <div>
          <span class="eyebrow">
            {{
              playback.title.kind === 'series'
                ? 'SEASON ' + playback.video.season + ' · EPISODE ' + playback.video.episode
                : 'A FRAME ORIGINAL FILM'
            }}
          </span>
          <h1>{{ playback.title.name }}</h1>
          <h2 v-if="playback.title.kind === 'series'">{{ playback.video.name }}</h2>
          <p>{{ playback.sample_notice }}</p>
        </div>
        <div class="player-actions">
          <span v-if="saved && !syncError" class="saved-progress">
            <Check :size="13" />
            Progress saved
          </span>
          <button v-if="ended" class="button button-glass" @click="replay">
            <RotateCcw :size="16" />
            Watch again
          </button>
          <RouterLink v-if="nextVideo" class="button button-white" :to="'/watch/' + nextVideo.id">
            Next episode
            <ArrowRight :size="16" />
          </RouterLink>
        </div>
      </div>
      <div v-if="syncError" class="sync-error" role="alert">
        {{ syncError }}
        <button @click="retrySync">Retry sync</button>
      </div>
      <div class="player-note">
        <span>FRAME MOTION STUDY · 001</span>
        <span>ORIGINAL SILENT PREVIEW · {{ timestamp(playback.duration_seconds) }}</span>
      </div>
    </template>
  </main>
</template>
