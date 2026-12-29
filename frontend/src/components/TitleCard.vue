<script setup lang="ts">
import { Check, Play, Plus, ArrowUpRight } from '@lucide/vue'
import { state, toggleWatchlist } from '../state'
import type { Title } from '../types'
import { progressPercent } from '../format'
defineProps<{ title: Title; rank?: number; position?: number; duration?: number }>()
defineEmits<{ play: [title: Title]; details: [title: Title] }>()
</script>
<template>
  <article class="title-card" :class="{ 'ranked-card': rank }">
    <span v-if="rank" class="rank-number" aria-hidden="true">{{ String(rank).padStart(2, '0') }}</span>
    <div class="card-art" :style="{ '--card-accent': title.accent }">
      <button class="card-open" :aria-label="'More about ' + title.name" @click="$emit('details', title)">
        <img
          :src="'/art/' + title.artwork + '.jpg'"
          :alt="title.name + ' — ' + title.tagline"
          loading="lazy"
        />
        <span class="card-shade"></span>
        <span v-if="title.featured" class="card-original">
          F
          <span>ORIGINAL</span>
        </span>
        <span v-if="title.year === 2026" class="card-new">JUST ADDED</span>
        <span class="card-title">{{ title.name }}</span>
        <span class="card-hover-link"><ArrowUpRight :size="19" /></span>
      </button>
      <div v-if="position !== undefined" class="card-progress">
        <span :style="{ width: progressPercent(position, duration ?? 0) + '%' }"></span>
      </div>
    </div>
    <div class="card-description">
      <div>
        <span>{{ title.kind === 'series' ? 'Series' : 'Film' }}</span>
        <i></i>
        <span>{{ title.genres[0]?.name }}</span>
        <span class="card-age">{{ title.maturity }}+</span>
      </div>
      <div class="card-actions">
        <button class="icon-button" :aria-label="'Play ' + title.name" @click="$emit('play', title)">
          <Play :size="14" fill="currentColor" />
        </button>
        <button
          class="icon-button"
          :disabled="state.pending.has(title.slug)"
          :aria-label="
            (state.watchlist.has(title.slug) ? 'Remove ' : 'Save ') +
            title.name +
            (state.watchlist.has(title.slug) ? ' from My List' : ' to My List')
          "
          :aria-pressed="state.watchlist.has(title.slug)"
          @click="toggleWatchlist(title)"
        >
          <Check v-if="state.watchlist.has(title.slug)" :size="15" />
          <Plus v-else :size="15" />
        </button>
      </div>
    </div>
  </article>
</template>
