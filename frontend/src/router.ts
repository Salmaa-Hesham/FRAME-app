import { createRouter, createWebHistory } from 'vue-router'
import BrowseView from './views/BrowseView.vue'
import WatchView from './views/WatchView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: BrowseView },
    { path: '/films', name: 'films', component: BrowseView },
    { path: '/series', name: 'series', component: BrowseView },
    { path: '/new', name: 'new', component: BrowseView },
    { path: '/my-list', name: 'my-list', component: BrowseView },
    { path: '/watch/:id(\\d+)', name: 'watch', component: WatchView },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, from, saved) {
    if (to.query.q !== from.query.q && to.path === from.path) return
    return saved ?? { top: 0, behavior: 'instant' }
  },
})
