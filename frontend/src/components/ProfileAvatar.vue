<script setup lang="ts">
defineProps<{ color?: string; small?: boolean }>()
</script>
<template>
  <span
    class="profile-avatar"
    :class="{ small }"
    :style="{ background: color || '#aac6b5' }"
    aria-hidden="true"
  >
    <svg viewBox="0 0 48 48">
      <circle cx="16" cy="19" r="2" />
      <circle cx="32" cy="19" r="2" />
      <path d="M15 28q9 9 18 0" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" />
    </svg>
  </span>
</template>
