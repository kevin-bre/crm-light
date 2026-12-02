<script setup>
import { nextTick, ref, watch } from 'vue'
import { toast } from './notify'

const toastElement = ref(null)

// As a popover the message sits in the browser's top layer, so an open dialog
// cannot cover it. Showing it again brings it in front of a newer dialog.
watch(toast, async (value) => {
  await nextTick()
  const element = toastElement.value
  if (element.matches(':popover-open')) element.hidePopover()
  if (value) element.showPopover()
})
</script>

<template>
  <header class="topbar">
    <RouterLink to="/" class="brand">CRM Light</RouterLink>
    <nav>
      <RouterLink to="/">Pipeline</RouterLink>
      <RouterLink to="/customers">Kunden</RouterLink>
      <RouterLink to="/opportunities">Opportunities</RouterLink>
    </nav>
  </header>
  <main class="page">
    <RouterView />
  </main>
  <div ref="toastElement" popover="manual" class="toast" :class="toast?.kind" role="status">{{ toast?.text }}</div>
</template>
