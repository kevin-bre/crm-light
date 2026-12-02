<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api'
import { STAGES, centsToEuroInput, centsToPlainEuroInput, parseEuroToCents, today } from '../format'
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

// A new open opportunity cannot be expected to close in the past. Edited ones keep
// any date, otherwise an overdue opportunity could not be saved without a new date,
// and won or lost ones may have closed earlier.
const earliestCloseDate = computed(() => {
  const open = !['won', 'lost'].includes(form.value.stage)
  return !props.opportunity && open ? today() : null
})

// When leaving the amount field, show a valid amount in a uniform way:
// "2500" becomes "2.500,00". Invalid input stays as typed, save() reports it.
function formatAmount() {
  const cents = parseEuroToCents(form.value.amountText)
  if (cents !== null) form.value.amountText = centsToEuroInput(cents)
}

// When entering the field, remove the formatting again: "3.000,00" becomes "3000",
// so deleting a digit cannot leave a dot in the wrong place.
function unformatAmount() {
  const cents = parseEuroToCents(form.value.amountText)
  if (cents !== null) form.value.amountText = centsToPlainEuroInput(cents)
}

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
      <label>Wert in Euro<input v-model="form.amountText" inputmode="decimal" placeholder="1.250,50" required @focus="unformatAmount" @blur="formatAmount" /></label>
      <label>Phase
        <select v-model="form.stage">
          <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
        </select>
      </label>
      <label>Erwarteter Abschluss<input v-model="form.expected_close_date" type="date" :min="earliestCloseDate" required /></label>
      <div class="dialog-actions">
        <button type="button" @click="emit('close')">Abbrechen</button>
        <button class="primary">Speichern</button>
      </div>
    </form>
  </AppDialog>
</template>
