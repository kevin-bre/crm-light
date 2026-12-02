<script setup>
import { ref, watch } from 'vue'
import { api } from '../api'
import { STAGES, centsToEuroInput, parseEuroToCents } from '../format'
import { attempt, notify } from '../notify'
import AppDialog from './AppDialog.vue'

const props = defineProps({
  open: Boolean,
  opportunity: { type: Object, default: null },
  // Without a fixed customer the dialog lets the user pick one.
  customerId: { type: Number, default: null },
})
const emit = defineEmits(['close', 'saved'])

// Form fields; the amount stays text like "1.250,50" until saving.
const form = ref({})
// Only needed for the customer selection when no customer is fixed.
const customers = ref([])

// Fills the form each time the dialog opens: empty for a new opportunity,
// otherwise with the values of the opportunity being edited.
watch(
  () => props.open,
  async (open) => {
    if (!open) return
    const opportunity = props.opportunity
    form.value = opportunity
      ? { ...opportunity, amountText: centsToEuroInput(opportunity.value_cents) }
      : { title: '', amountText: '', stage: 'qualification', expected_close_date: '', customer_id: props.customerId ?? '' }
    if (!props.customerId) {
      await attempt(async () => {
        customers.value = await api.get('/customers')
      })
    }
  },
)

async function save() {
  const { id, title, amountText, stage, expected_close_date, customer_id } = form.value
  const valueCents = parseEuroToCents(amountText)
  if (valueCents === null) {
    notify('Bitte einen gültigen Betrag eingeben, zum Beispiel 1.250,50.', 'error')
    return
  }
  // A select returns text, the backend expects the customer id as a number.
  const body = { title, stage, expected_close_date, value_cents: valueCents, customer_id: Number(customer_id) }
  const saved = await attempt(
    // With an id the opportunity exists and is updated, otherwise it is created.
    () => (id ? api.put(`/opportunities/${id}`, body) : api.post('/opportunities', body)),
    id ? 'Opportunity gespeichert.' : 'Opportunity angelegt.',
  )
  if (saved) emit('saved')
}
</script>

<template>
  <AppDialog :open="open" :title="opportunity ? 'Opportunity bearbeiten' : 'Neue Opportunity'" @close="emit('close')">
    <form class="dialog-form" @submit.prevent="save">
      <label v-if="!customerId">Kunde
        <select v-model="form.customer_id" required>
          <option value="" disabled>Kunde wählen</option>
          <option v-for="customer in customers" :key="customer.id" :value="customer.id">{{ customer.name }}</option>
        </select>
      </label>
      <label>Titel<input v-model="form.title" required /></label>
      <label>Wert in Euro<input v-model="form.amountText" inputmode="decimal" placeholder="1.250,50" required /></label>
      <label>Phase
        <select v-model="form.stage">
          <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
        </select>
      </label>
      <label>Erwarteter Abschluss<input v-model="form.expected_close_date" type="date" required /></label>
      <div class="dialog-actions">
        <button type="button" @click="emit('close')">Abbrechen</button>
        <button class="primary">Speichern</button>
      </div>
    </form>
  </AppDialog>
</template>
