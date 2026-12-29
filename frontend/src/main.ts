import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import { bootstrap } from './state'
import './styles.css'

void bootstrap()
createApp(App).use(router).mount('#app')
