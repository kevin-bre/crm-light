<script setup>
import { ref, watch } from 'vue'

const props = defineProps({ open: Boolean, title: { type: String, required: true } })
const emit = defineEmits(['close'])
const dialog = ref(null)

// The native <dialog> element handles focus and the backdrop. Escape only asks the
// parent to close it, so the open prop stays the single source of truth.
watch(
  () => props.open,
  (open) => (open ? dialog.value.showModal() : dialog.value.close()),
)
</script>

<template>
  <dialog ref="dialog" class="dialog" @cancel.prevent="emit('close')">
    <h2>{{ title }}</h2>
    <slot />
  </dialog>
</template>
