<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowRight, ChevronDown, Film, LogOut, Menu, Search, Settings2, UserRound, X } from '@lucide/vue'
import { state, bootstrap, signOut } from './state'
import AuthDialog from './components/AuthDialog.vue'
import ProfilesDialog from './components/ProfilesDialog.vue'
import DetailsDialog from './components/DetailsDialog.vue'
import ProfileAvatar from './components/ProfileAvatar.vue'
const route = useRoute(),
  router = useRouter()
const watching = computed(() => route.name === 'watch')
const searchOpen = ref(false),
  searchValue = ref(String(route.query.q ?? '')),
  menuOpen = ref(false),
  mobileNav = ref(false),
  scrolled = ref(false)
const searchInput = ref<HTMLInputElement>(),
  infoDialog = ref<HTMLDialogElement>()
let searchTimer: ReturnType<typeof setTimeout>
watch(searchValue, (value) => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    if (value.trim()) void router.replace({ path: '/', query: { q: value.trim() } })
    else if (route.query.q) void router.replace({ path: route.path })
  }, 300)
})
watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
    mobileNav.value = false
    if (!route.query.q) searchValue.value = ''
  },
)
watch(
  () => state.info,
  (value) => {
    if (value) infoDialog.value?.showModal()
    else infoDialog.value?.close()
  },
)
function onScroll() {
  scrolled.value = window.scrollY > 30
}
function toggleSearch() {
  searchOpen.value = !searchOpen.value
  if (searchOpen.value) void nextTick(() => searchInput.value?.focus())
}
function showProfiles() {
  state.profilesOpen = true
  menuOpen.value = false
}
function onKey(event: KeyboardEvent) {
  if (
    event.key === '/' &&
    !['INPUT', 'TEXTAREA', 'SELECT'].includes((event.target as HTMLElement).tagName) &&
    !document.querySelector('dialog[open]') &&
    !watching.value
  ) {
    event.preventDefault()
    searchOpen.value = true
    setTimeout(() => searchInput.value?.focus(), 0)
  }
}
async function logout() {
  await signOut()
  void router.push('/')
}
onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  clearTimeout(searchTimer)
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('keydown', onKey)
})
</script>
<template>
  <a class="skip-link" href="#main">Skip to stories</a>
  <header
    v-if="!watching"
    class="site-header"
    :class="{ scrolled, solid: route.name !== 'home' || !!route.query.q }"
  >
    <RouterLink class="wordmark" to="/" aria-label="FRAME home">
      FRAME
      <span>®</span>
    </RouterLink>
    <button
      class="icon-button mobile-menu"
      aria-label="Toggle navigation"
      :aria-expanded="mobileNav"
      @click="mobileNav = !mobileNav"
    >
      <X v-if="mobileNav" :size="20" />
      <Menu v-else :size="20" />
    </button>
    <nav class="main-nav" :class="{ open: mobileNav }" aria-label="Main navigation">
      <RouterLink to="/" :class="{ selected: route.name === 'home' && !route.query.q }">Discover</RouterLink>
      <RouterLink to="/series">Series</RouterLink>
      <RouterLink to="/films">Films</RouterLink>
      <RouterLink to="/new">
        New & noteworthy
        <span class="nav-dot"></span>
      </RouterLink>
      <RouterLink to="/my-list">My List</RouterLink>
    </nav>
    <div class="header-tools">
      <form
        class="header-search"
        :class="{ open: searchOpen || searchValue }"
        role="search"
        @submit.prevent="router.push({ path: '/', query: searchValue ? { q: searchValue } : {} })"
      >
        <button type="button" class="icon-button" aria-label="Open search" @click="toggleSearch">
          <Search :size="19" />
        </button>
        <input
          ref="searchInput"
          v-model="searchValue"
          type="search"
          aria-label="Search stories"
          placeholder="Titles, moods, genres…"
          :tabindex="searchOpen || searchValue ? 0 : -1"
        />
      </form>
      <template v-if="state.authenticated">
        <span v-if="state.profile?.is_kids" class="kids-label">KIDS</span>
        <div class="account-menu">
          <button
            class="account-button"
            aria-label="Open account menu"
            :aria-expanded="menuOpen"
            @click="menuOpen = !menuOpen"
          >
            <ProfileAvatar :color="state.profile?.color" small />
            <ChevronDown :size="12" />
          </button>
          <div v-if="menuOpen" class="account-dropdown">
            <b>{{ state.profile?.name }}</b>
            <small>@{{ state.username }}</small>
            <button @click="showProfiles">
              <UserRound :size="16" />
              Switch profile
            </button>
            <button @click="showProfiles">
              <Settings2 :size="16" />
              Manage profiles
            </button>
            <button @click="logout">
              <LogOut :size="16" />
              Sign out
            </button>
          </div>
        </div>
      </template>
      <button v-else class="sign-in-button" @click="state.authOpen = true">
        Sign in
        <ArrowRight :size="14" />
      </button>
    </div>
  </header>
  <div v-if="!state.ready" class="startup">
    <span class="wordmark">
      FRAME
      <span>®</span>
    </span>
    <div class="loading-line"></div>
    <p>Finding your next great story…</p>
  </div>
  <template v-else>
    <div v-if="!state.connected" class="connection-banner">
      We couldn’t reach the service.
      <button @click="bootstrap">Try again</button>
    </div>
    <RouterView :key="route.fullPath" />
  </template>
  <footer v-if="!watching && state.ready" class="site-footer">
    <div class="footer-brand">
      <RouterLink to="/" class="wordmark">
        FRAME
        <span>®</span>
      </RouterLink>
      <p>Stories that stay with you.</p>
    </div>
    <div class="footer-links">
      <RouterLink to="/films">Discover films</RouterLink>
      <RouterLink to="/series">Explore series</RouterLink>
      <button @click="state.info = 'about'">About FRAME</button>
      <button @click="state.info = 'privacy'">Your privacy</button>
    </div>
    <div class="footer-bottom">
      <span>© {{ new Date().getFullYear() }} FRAME. A different point of view.</span>
      <span>
        <Film :size="12" />
        Fictional stories. Original sample footage.
      </span>
    </div>
  </footer>
  <AuthDialog />
  <ProfilesDialog />
  <DetailsDialog />
  <dialog ref="infoDialog" class="modal info-modal" aria-labelledby="info-title" @close="state.info = ''">
    <button class="icon-button modal-close" aria-label="Close information" @click="state.info = ''">
      <X :size="19" />
    </button>
    <span class="eyebrow">A DIFFERENT POINT OF VIEW</span>
    <h2 id="info-title">{{ state.info === 'privacy' ? 'Your story stays yours.' : 'Welcome to FRAME.' }}</h2>
    <p v-if="state.info === 'privacy'">
      Your account, profiles, saved titles, and viewing progress are stored by this application. Passwords are
      hashed on the server; your browser uses an HttpOnly session cookie. Viewing events are used for this
      app’s aggregate title analytics. No advertising or third-party analytics are included.
    </p>
    <p v-else>
      FRAME is an original streaming application built for learning. Discover a fictional catalog, make a
      list, and follow stories across your profiles. Every title plays the same original silent motion study.
      This application is not affiliated with Netflix.
    </p>
  </dialog>
  <Transition name="toast">
    <div class="toast" v-if="state.toast" role="status">{{ state.toast }}</div>
  </Transition>
</template>
