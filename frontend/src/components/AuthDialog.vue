<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { ArrowRight, Eye, EyeOff, LoaderCircle, X } from '@lucide/vue'
import { api } from '../api'
import { state, applySession } from '../state'
import type { Session } from '../types'
const dialog = ref<HTMLDialogElement>()
const registering = ref(false),
  username = ref(''),
  email = ref(''),
  password = ref(''),
  visible = ref(false),
  busy = ref(false),
  error = ref('')
watch(
  () => state.authOpen,
  async (open) => {
    await nextTick()
    if (open) {
      error.value = ''
      dialog.value?.showModal()
    } else {
      dialog.value?.close()
      password.value = ''
    }
  },
)
async function submit() {
  busy.value = true
  error.value = ''
  try {
    const session = await api.post<Session>(registering.value ? '/auth/register/' : '/auth/login/', {
      username: username.value,
      password: password.value,
      ...(registering.value ? { email: email.value } : {}),
    })
    await applySession(session)
    state.authOpen = false
    state.profilesOpen = true
  } catch (caught) {
    error.value = (caught as Error).message
  } finally {
    busy.value = false
  }
}
function toggleMode() {
  registering.value = !registering.value
  error.value = ''
}
function backdrop(event: MouseEvent) {
  if (event.target === dialog.value) state.authOpen = false
}
</script>
<template>
  <dialog
    class="modal auth-modal"
    ref="dialog"
    aria-labelledby="auth-title"
    @close="state.authOpen = false"
    @click="backdrop"
  >
    <div class="auth-art">
      <span class="wordmark">
        FRAME
        <span>®</span>
      </span>
      <p>
        A different
        <br />
        point of view.
      </p>
      <span class="eyebrow">STORIES THAT STAY WITH YOU.</span>
    </div>
    <div class="auth-form">
      <button class="icon-button modal-close" aria-label="Close sign in" @click="state.authOpen = false">
        <X :size="19" />
      </button>
      <span class="eyebrow">YOUR NEXT GREAT STORY</span>
      <h2 id="auth-title">{{ registering ? 'Make yourself at home.' : 'Welcome back.' }}</h2>
      <p>
        {{
          registering
            ? 'Create your free account and find your next favourite.'
            : 'Sign in to pick up where you left off.'
        }}
      </p>
      <form @submit.prevent="submit">
        <label>
          Username
          <input
            v-model="username"
            name="username"
            autocomplete="username"
            required
            minlength="3"
            maxlength="30"
            placeholder="Your username"
          />
        </label>
        <label v-if="registering">
          Email
          <span class="optional">(optional)</span>
          <input
            v-model="email"
            type="email"
            name="email"
            autocomplete="email"
            maxlength="150"
            placeholder="you@example.com"
          />
        </label>
        <label>
          Password
          <span class="password-field">
            <input
              v-model="password"
              :type="visible ? 'text' : 'password'"
              :autocomplete="registering ? 'new-password' : 'current-password'"
              required
              :minlength="registering ? 10 : 1"
              maxlength="128"
              placeholder="At least 10 characters"
            />
            <button
              type="button"
              :aria-label="visible ? 'Hide password' : 'Show password'"
              @click="visible = !visible"
            >
              <EyeOff v-if="visible" :size="17" />
              <Eye v-else :size="17" />
            </button>
          </span>
        </label>
        <p v-if="error" class="form-error" role="alert">{{ error }}</p>
        <button class="button button-primary full-width" :disabled="busy" type="submit">
          <LoaderCircle v-if="busy" class="spin" :size="17" />
          {{ registering ? 'Create account' : 'Sign in' }}
          <ArrowRight :size="17" />
        </button>
      </form>
      <div class="auth-switch">
        {{ registering ? 'Already part of the story?' : 'New around here?' }}
        <button @click="toggleMode">
          {{ registering ? 'Sign in' : 'Create an account' }}
        </button>
      </div>
    </div>
  </dialog>
</template>
