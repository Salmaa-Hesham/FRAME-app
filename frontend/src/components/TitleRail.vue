<script setup lang="ts">
import { ref } from 'vue'
import { ArrowLeft, ArrowRight } from '@lucide/vue'
import type { Title } from '../types'
import TitleCard from './TitleCard.vue'
defineProps<{ name: string; subtitle?: string; titles: Title[]; ranked?: boolean }>()
defineEmits<{ play: [title: Title]; details: [title: Title] }>()
const track = ref<HTMLElement>()
function scroll(direction: number) {
  track.value?.scrollBy({
    left: direction * track.value.clientWidth * 0.8,
    behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })
}
</script>
<template>
  <section class="title-rail">
    <div class="rail-heading">
      <div>
        <span v-if="subtitle" class="eyebrow">{{ subtitle }}</span>
        <h2>
          {{ name }}
          <span class="heading-dot">.</span>
        </h2>
      </div>
      <div class="rail-controls">
        <button class="icon-button" :aria-label="'Scroll ' + name + ' left'" @click="scroll(-1)">
          <ArrowLeft :size="16" />
        </button>
        <button class="icon-button" :aria-label="'Scroll ' + name + ' right'" @click="scroll(1)">
          <ArrowRight :size="16" />
        </button>
      </div>
    </div>
    <div class="rail-track" :class="{ ranked }" ref="track" :aria-label="name">
      <TitleCard
        v-for="(title, index) in titles"
        :key="title.id"
        :title="title"
        :rank="ranked ? index + 1 : undefined"
        @play="$emit('play', $event)"
        @details="$emit('details', $event)"
      />
    </div>
  </section>
</template>
