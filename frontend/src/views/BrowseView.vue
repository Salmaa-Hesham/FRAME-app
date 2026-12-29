<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  Bookmark,
  Check,
  ChevronDown,
  Info,
  LoaderCircle,
  Play,
  Plus,
  Search,
  Sparkles,
} from '@lucide/vue'
import { api } from '../api'
import { state, toggleWatchlist } from '../state'
import type { CatalogPage, Genre, Home, Title } from '../types'
import { runtime } from '../format'
import TitleCard from '../components/TitleCard.vue'
import TitleRail from '../components/TitleRail.vue'
const route = useRoute(),
  router = useRouter()
const home = ref<Home | null>(null),
  genres = ref<Genre[]>([]),
  items = ref<Title[]>([]),
  loading = ref(true),
  error = ref(''),
  activeGenre = ref(String(route.query.genre ?? '')),
  total = ref(0),
  page = ref(1),
  hasMore = ref(false),
  loadingMore = ref(false)
let controller: AbortController | null = null
const isHome = computed(() => route.name === 'home' && !route.query.q && !activeGenre.value)
const hero = computed(() => (isHome.value ? home.value?.featured : null))
const pageHeading = computed(() =>
  route.query.q
    ? 'A story for “' + route.query.q + '”.'
    : route.name === 'my-list'
      ? 'Your kind of stories.'
      : route.name === 'series'
        ? 'One more episode.'
        : route.name === 'films'
          ? 'Make a night of it.'
          : route.name === 'new'
            ? 'Fresh perspectives.'
            : (genres.value.find((genre) => genre.slug === activeGenre.value)?.name ??
              'Find your next story.'),
)
const pageSubtitle = computed(() =>
  route.name === 'my-list'
    ? 'All the worlds you want to come back to.'
    : route.query.q
      ? 'SEARCH THE COLLECTION'
      : route.name === 'new'
        ? 'NEW & NOTEWORTHY'
        : route.name === 'series'
          ? 'SERIES ON FRAME'
          : route.name === 'films'
            ? 'FILMS ON FRAME'
            : 'A WORLD OF POSSIBILITIES',
)
function play(title: Title, videoId?: number) {
  if (!state.authenticated) {
    state.authOpen = true
    return
  }
  const id = videoId ?? title.videos[0]?.id
  if (id) void router.push('/watch/' + id)
}
function details(title: Title) {
  state.details = title
}
async function load(append = false) {
  if (!state.ready) return
  if (!append) {
    controller?.abort()
    controller = new AbortController()
    loading.value = true
    error.value = ''
    page.value = 1
  } else loadingMore.value = true
  const signal = controller?.signal
  try {
    if (isHome.value) {
      home.value = await api.get<Home>('/home/', signal)
    } else if (route.name === 'my-list') {
      items.value = state.authenticated ? await api.get<Title[]>('/watchlist/', signal) : []
      total.value = items.value.length
      hasMore.value = false
    } else {
      const params = new URLSearchParams({ page: String(page.value), page_size: '12' })
      if (route.query.q) params.set('q', String(route.query.q))
      if (activeGenre.value) params.set('genre', activeGenre.value)
      if (route.name === 'films') params.set('kind', 'movie')
      if (route.name === 'series') params.set('kind', 'series')
      if (route.name === 'new') params.set('sort', 'new')
      const result = await api.get<CatalogPage>('/catalog/?' + params, signal)
      const results = result.results
      items.value = append ? [...items.value, ...results] : results
      total.value = result.count
      hasMore.value = !!result.next
    }
    if (!genres.value.length) genres.value = await api.get<Genre[]>('/genres/', signal)
  } catch (caught) {
    if ((caught as Error).name !== 'AbortError') error.value = (caught as Error).message
  } finally {
    if (!signal?.aborted) {
      loading.value = false
      loadingMore.value = false
    }
  }
}
function filter(genre: string) {
  void router.push({ path: route.path, query: { ...route.query, genre: genre || undefined } })
}
async function more() {
  page.value++
  await load(true)
}
watch(
  () => [state.ready, state.revision],
  () => load(),
  { immediate: true },
)
watch(
  () => state.watchlist.size,
  () => {
    if (route.name === 'my-list') void load()
  },
)
onBeforeUnmount(() => controller?.abort())
</script>
<template>
  <main id="main" :class="{ 'browse-home': isHome, 'browse-catalog': !isHome }">
    <section
      v-if="hero && !loading"
      class="hero"
      :style="{ backgroundImage: 'url(/art/' + hero.artwork + '.jpg)' }"
      aria-labelledby="hero-title"
    >
      <div class="hero-overlays"></div>
      <span class="hero-coordinate">
        A FRAME ORIGINAL
        <span>·</span>
        {{ hero.year }}
      </span>
      <div class="hero-content">
        <span class="original-label">
          <span class="original-mark">F</span>
          <span>ORIGINAL {{ hero.kind === 'series' ? 'SERIES' : 'FILM' }}</span>
        </span>
        <p class="hero-kicker">
          {{
            hero.genres
              .slice(0, 2)
              .map((genre) => genre.name)
              .join(' / ')
          }}
        </p>
        <h1 id="hero-title">{{ hero.name }}</h1>
        <div class="meta-line">
          <span>{{ hero.year }}</span>
          <span class="age-rating">{{ hero.maturity }}+</span>
          <span>{{ hero.kind === 'series' ? '1 Season' : runtime(hero.runtime_minutes) }}</span>
          <span class="quality-badge">4K</span>
        </div>
        <p class="hero-synopsis">{{ hero.synopsis }}</p>
        <div class="hero-buttons">
          <button class="button button-white" @click="play(hero)">
            <Play :size="18" fill="currentColor" />
            Start watching
          </button>
          <button class="button button-glass" @click="details(hero)">
            <Info :size="18" />
            Explore the story
          </button>
          <button
            class="round-button hero-save"
            :aria-label="
              state.watchlist.has(hero.slug)
                ? 'Remove featured title from My List'
                : 'Save featured title to My List'
            "
            :disabled="state.pending.has(hero.slug)"
            @click="toggleWatchlist(hero)"
          >
            <Check v-if="state.watchlist.has(hero.slug)" :size="19" />
            <Plus v-else :size="19" />
          </button>
        </div>
      </div>
      <div class="hero-foot">
        <span>
          <i></i>
          STORIES THAT STAY WITH YOU.
        </span>
        <div>
          <span>FEATURED STORY</span>
          <b>
            01
            <small>/ FRAME</small>
          </b>
        </div>
      </div>
    </section>

    <div
      v-if="loading"
      class="loading-catalog"
      :class="{ 'loading-home': isHome }"
      aria-label="Loading stories"
      role="status"
    >
      <div v-if="isHome" class="hero-skeleton skeleton"></div>
      <div class="skeleton-title skeleton"></div>
      <div class="skeleton-row">
        <div v-for="index in 4" :key="index" class="skeleton-card skeleton"></div>
      </div>
      <span class="sr-only">Loading your next great story…</span>
    </div>
    <section v-else-if="error" class="error-state">
      <Sparkles :size="32" />
      <h1>A short intermission.</h1>
      <p>{{ error }}</p>
      <button class="button button-primary" @click="load()">
        Try again
        <ArrowRight :size="16" />
      </button>
    </section>
    <template v-else>
      <div class="browse-content">
        <div v-if="isHome" class="collection-intro">
          <div>
            <span class="mint-dot"></span>
            A DIFFERENT POINT OF VIEW
          </div>
          <p>Find a little wonder. Stay for the story.</p>
          <span>
            SCROLL TO DISCOVER
            <ChevronDown :size="13" />
          </span>
        </div>
        <div v-else class="catalog-intro">
          <span class="eyebrow">{{ pageSubtitle }}</span>
          <h1>{{ pageHeading }}</h1>
          <p v-if="route.name !== 'my-list'">
            {{ total }} {{ total === 1 ? 'story' : 'stories' }}. A world of possibilities.
          </p>
        </div>
        <div v-if="route.name !== 'my-list'" class="genre-bar">
          <span class="genre-label">Your mood, your moment</span>
          <div class="genre-chips">
            <button :class="{ active: !activeGenre }" :aria-pressed="!activeGenre" @click="filter('')">
              All stories
            </button>
            <button
              v-for="genre in genres"
              :key="genre.slug"
              :class="{ active: activeGenre === genre.slug }"
              :aria-pressed="activeGenre === genre.slug"
              @click="filter(genre.slug)"
            >
              {{ genre.name }}
            </button>
          </div>
        </div>

        <template v-if="isHome && home">
          <section v-if="home.continue_watching.length" class="title-rail continue-rail">
            <div class="rail-heading">
              <div>
                <span class="eyebrow">RIGHT WHERE YOU LEFT OFF</span>
                <h2>
                  Your story continues
                  <span class="heading-dot">.</span>
                </h2>
              </div>
            </div>
            <div class="rail-track">
              <TitleCard
                v-for="progress in home.continue_watching"
                :key="progress.video_id"
                :title="progress.title"
                :position="progress.position_seconds"
                :duration="progress.duration_seconds"
                @details="details"
                @play="play($event, progress.video_id)"
              />
            </div>
          </section>
          <template v-for="(rail, index) in home.rails" :key="rail.id">
            <TitleRail
              :name="rail.name"
              :subtitle="rail.subtitle"
              :titles="rail.titles"
              :ranked="index === 0"
              @play="play"
              @details="details"
            />
            <section v-if="index === 1" class="editorial-feature">
              <img
                src="/art/forest.jpg"
                alt="Sunlight finds its way through a deep green forest"
                loading="lazy"
              />
              <div class="editorial-shade"></div>
              <div class="editorial-copy">
                <span class="eyebrow">THE NATURAL WORLD COLLECTION</span>
                <h2>
                  A little closer.
                  <br />
                  A world away.
                </h2>
                <p>Extraordinary stories from the world outside.</p>
                <button class="button button-white" @click="filter('nature')">
                  Take a look around
                  <ArrowRight :size="16" />
                </button>
              </div>
              <span class="editorial-index">
                CURATED BY FRAME
                <span>↗</span>
              </span>
            </section>
          </template>
        </template>

        <template v-else-if="route.name === 'my-list' && !state.authenticated">
          <div class="empty-state">
            <Bookmark :size="34" />
            <h2>Good stories are worth keeping.</h2>
            <p>Sign in to start your own collection.</p>
            <button class="button button-primary" @click="state.authOpen = true">
              Make yourself at home
              <ArrowRight :size="16" />
            </button>
          </div>
        </template>
        <template v-else>
          <div v-if="items.length" class="catalog-grid">
            <TitleCard
              v-for="title in items"
              :key="title.id"
              :title="title"
              @play="play"
              @details="details"
            />
          </div>
          <div v-else class="empty-state">
            <Search v-if="route.query.q" :size="32" />
            <Bookmark v-else :size="32" />
            <h2>
              {{ route.name === 'my-list' ? 'Your next favourites belong here.' : 'No stories this time.' }}
            </h2>
            <p>
              {{
                route.name === 'my-list'
                  ? 'Save a title with the + button and come back anytime.'
                  : 'Try a different title, mood, or genre.'
              }}
            </p>
            <RouterLink class="button button-primary" to="/">
              Explore FRAME
              <ArrowRight :size="16" />
            </RouterLink>
          </div>
          <div v-if="hasMore" class="load-more">
            <button class="button button-glass" :disabled="loadingMore" @click="more">
              <LoaderCircle v-if="loadingMore" class="spin" :size="16" />
              {{ loadingMore ? 'Finding more stories…' : 'A few more stories' }}
              <Plus v-if="!loadingMore" :size="16" />
            </button>
          </div>
        </template>
        <div class="browse-signoff">
          <span class="mint-dot"></span>
          <span>THERE’S ALWAYS ANOTHER POINT OF VIEW.</span>
          <span class="signoff-line"></span>
          <span class="wordmark small-wordmark">F</span>
        </div>
      </div>
    </template>
  </main>
</template>
