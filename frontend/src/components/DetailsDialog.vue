<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { Check, Play, Plus, X } from '@lucide/vue'
import { useRouter } from 'vue-router'
import { state, toggleWatchlist } from '../state'
import { runtime } from '../format'
const router = useRouter(),
  dialog = ref<HTMLDialogElement>()
const title = computed(() => state.details)
watch(title, async (value) => {
  await nextTick()
  if (value) {
    dialog.value?.showModal()
    if (dialog.value) dialog.value.scrollTop = 0
  } else dialog.value?.close()
})
function play(videoId?: number) {
  if (!state.authenticated) {
    state.details = null
    state.authOpen = true
    return
  }
  const id = videoId ?? title.value?.videos[0]?.id
  if (id) {
    state.details = null
    void router.push('/watch/' + id)
  }
}
</script>
<template>
  <dialog
    class="modal details-modal"
    ref="dialog"
    aria-labelledby="details-title"
    @close="state.details = null"
  >
    <template v-if="title">
      <div class="details-art">
        <img :src="'/art/' + title.artwork + '.jpg'" :alt="title.tagline" />
        <span class="details-gradient"></span>
        <button
          class="icon-button modal-close"
          aria-label="Close title details"
          @click="state.details = null"
        >
          <X :size="20" />
        </button>
        <div class="details-title">
          <span class="original-label">
            F
            <span>FRAME ORIGINAL {{ title.kind === 'series' ? 'SERIES' : 'FILM' }}</span>
          </span>
          <h2 id="details-title">{{ title.name }}</h2>
        </div>
      </div>
      <div class="details-body">
        <div class="details-toolbar">
          <button class="button button-white" @click="play()">
            <Play :size="17" fill="currentColor" />
            Play {{ title.kind === 'series' ? 'episode 1' : 'film' }}
          </button>
          <button
            class="round-button"
            :disabled="state.pending.has(title.slug)"
            :aria-label="state.watchlist.has(title.slug) ? 'Remove from My List' : 'Add to My List'"
            @click="toggleWatchlist(title)"
          >
            <Check v-if="state.watchlist.has(title.slug)" :size="20" />
            <Plus v-else :size="20" />
          </button>
          <span class="detail-quality">HD</span>
        </div>
        <div class="meta-line">
          <span class="accent-text">FRAME ORIGINAL</span>
          <span>{{ title.year }}</span>
          <span class="age-rating">{{ title.maturity }}+</span>
          <span>
            {{ title.kind === 'series' ? title.videos.length + ' episodes' : runtime(title.runtime_minutes) }}
          </span>
        </div>
        <p class="details-synopsis">{{ title.synopsis }}</p>
        <p class="details-genres">
          <span>Explore the story:</span>
          {{ title.genres.map((genre) => genre.name).join(' · ') }}
        </p>
        <div v-if="title.kind === 'series'" class="episodes">
          <h3>
            Episodes
            <span>Season 1</span>
          </h3>
          <button v-for="video in title.videos" :key="video.id" class="episode" @click="play(video.id)">
            <span class="episode-number">{{ String(video.episode).padStart(2, '0') }}</span>
            <img :src="'/art/' + title.artwork + '.jpg'" alt="" loading="lazy" />
            <span>
              <b>{{ video.name }}</b>
              <small>{{ video.synopsis }}</small>
              <em>Sample preview</em>
            </span>
            <Play :size="18" />
          </button>
        </div>
        <p class="footnote">Fictional catalog · playback uses an original silent sample clip.</p>
      </div>
    </template>
  </dialog>
</template>
