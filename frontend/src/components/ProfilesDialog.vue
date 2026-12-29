<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { ArrowLeft, Check, Pencil, Plus, X } from '@lucide/vue'
import ProfileAvatar from './ProfileAvatar.vue'
import { api } from '../api'
import { chooseProfile, state } from '../state'
import type { Profile } from '../types'
const dialog = ref<HTMLDialogElement>()
const editing = ref(false),
  editingId = ref<number | null>(null),
  name = ref(''),
  color = ref('#aac6b5'),
  isKids = ref(false),
  busy = ref(false),
  error = ref('')
const colors = ['#aac6b5', '#c5b1d4', '#e3b294', '#9bbbcf', '#d9cd92']
watch(
  () => state.profilesOpen,
  async (open) => {
    await nextTick()
    if (open) {
      editing.value = false
      error.value = ''
      dialog.value?.showModal()
    } else dialog.value?.close()
  },
)
function edit(profile?: Profile) {
  editingId.value = profile?.id ?? null
  name.value = profile?.name ?? ''
  color.value = profile?.color ?? colors[0]!
  isKids.value = profile?.is_kids ?? false
  editing.value = true
  error.value = ''
}
async function save() {
  busy.value = true
  error.value = ''
  try {
    const data = { name: name.value.trim(), color: color.value, is_kids: isKids.value }
    const profile = editingId.value
      ? await api.patch<Profile>('/profiles/' + editingId.value + '/', data)
      : await api.post<Profile>('/profiles/', data)
    state.profiles = await api.get<Profile[]>('/profiles/')
    await chooseProfile(profile)
  } catch (caught) {
    error.value = (caught as Error).message
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <dialog
    class="modal profiles-modal"
    ref="dialog"
    aria-labelledby="profiles-title"
    @close="state.profilesOpen = false"
  >
    <button class="icon-button modal-close" aria-label="Close profiles" @click="state.profilesOpen = false">
      <X :size="19" />
    </button>
    <template v-if="!editing">
      <span class="eyebrow">A WORLD FOR EVERYONE</span>
      <h2 id="profiles-title">Who’s watching?</h2>
      <p>A different world for every point of view.</p>
      <div class="profiles-grid">
        <div v-for="profile in state.profiles" :key="profile.id" class="profile-choice">
          <button
            class="choose-profile"
            @click="chooseProfile(profile)"
            :aria-label="'Watch as ' + profile.name"
          >
            <ProfileAvatar :color="profile.color" />
            <span>{{ profile.name }}</span>
            <small v-if="profile.is_kids">KIDS</small>
          </button>
          <button class="edit-profile" :aria-label="'Edit ' + profile.name" @click="edit(profile)">
            <Pencil :size="12" />
          </button>
        </div>
        <button v-if="state.profiles.length < 5" class="profile-add" @click="edit()">
          <span><Plus :size="28" /></span>
          Add profile
        </button>
      </div>
    </template>
    <template v-else>
      <button class="text-button back-to-profiles" @click="editing = false">
        <ArrowLeft :size="15" />
        Profiles
      </button>
      <h2 id="profiles-title">{{ editingId ? 'A little more you.' : 'A new point of view.' }}</h2>
      <form class="profile-edit-form" @submit.prevent="save">
        <ProfileAvatar :color="color" />
        <label>
          Profile name
          <input v-model="name" required maxlength="30" placeholder="What should we call you?" />
        </label>
        <fieldset class="color-picker">
          <legend>Choose a colour</legend>
          <label v-for="item in colors" :key="item" :style="{ background: item }">
            <input type="radio" v-model="color" :value="item" :aria-label="'Avatar colour ' + item" />
            <Check v-if="color === item" :size="17" />
          </label>
        </fieldset>
        <label class="checkbox-label">
          <input v-model="isKids" type="checkbox" />
          <span>
            <b>Kids profile</b>
            <small>Stories rated 12 and under.</small>
          </span>
        </label>
        <p class="form-error" v-if="error" role="alert">{{ error }}</p>
        <button class="button button-primary full-width" type="submit" :disabled="busy">
          {{ busy ? 'Saving…' : 'Save profile' }}
        </button>
      </form>
    </template>
  </dialog>
</template>
