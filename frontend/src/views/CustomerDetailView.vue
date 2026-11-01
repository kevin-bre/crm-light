<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { STAGES, centsToEuroInput, formatCents, formatDate, parseEuroToCents, stageLabel } from '../format'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const customer = ref(null)
const customerForm = ref({ name: '', industry: '', city: '' })
const contacts = ref([])
const opportunities = ref([])
const error = ref('')

const emptyContact = () => ({ id: null, first_name: '', last_name: '', email: '', phone: '' })
const emptyOpportunity = () => ({
  id: null,
  title: '',
  value: '',
  stage: 'qualification',
  expected_close_date: '',
})
const contactForm = ref(emptyContact())
const opportunityForm = ref(emptyOpportunity())

async function load() {
  customer.value = await api.get(`/customers/${props.id}`)
  customerForm.value = { ...customer.value }
  contacts.value = await api.get(`/customers/${props.id}/contacts`)
  opportunities.value = await api.get(`/opportunities?customer_id=${props.id}`)
}

// Runs a change, reloads the page data and shows any error.
async function run(action) {
  error.value = ''
  try {
    await action()
    await load()
  } catch (err) {
    error.value = err.message
  }
}

function saveCustomer() {
  return run(() => api.put(`/customers/${props.id}`, customerForm.value))
}

async function deleteCustomer() {
  if (!confirm('Kunde mit allen Kontakten und Opportunities löschen?')) return
  await api.delete(`/customers/${props.id}`)
  router.push('/customers')
}

function saveContact() {
  const { id, ...data } = contactForm.value
  return run(async () => {
    if (id) await api.put(`/contacts/${id}`, data)
    else await api.post(`/customers/${props.id}/contacts`, data)
    contactForm.value = emptyContact()
  })
}

function saveOpportunity() {
  const { id, value, ...data } = opportunityForm.value
  const valueCents = parseEuroToCents(value)
  if (valueCents === null) {
    error.value = 'Bitte einen gültigen Betrag eingeben, zum Beispiel 1.250,50.'
    return
  }
  const body = { ...data, value_cents: valueCents, customer_id: Number(props.id) }
  return run(async () => {
    if (id) await api.put(`/opportunities/${id}`, body)
    else await api.post('/opportunities', body)
    opportunityForm.value = emptyOpportunity()
  })
}

function editOpportunity(opportunity) {
  opportunityForm.value = { ...opportunity, value: centsToEuroInput(opportunity.value_cents) }
}

onMounted(() => run(() => {}))
</script>

<template>
  <p><RouterLink to="/customers">Zurück zu den Kunden</RouterLink></p>
  <p v-if="error" class="error">{{ error }}</p>
  <template v-if="customer">
    <h1>{{ customer.name }}</h1>

    <form class="card form" @submit.prevent="saveCustomer">
      <label>Name<input v-model="customerForm.name" required /></label>
      <label>Branche<input v-model="customerForm.industry" /></label>
      <label>Ort<input v-model="customerForm.city" /></label>
      <button class="primary">Speichern</button>
      <button type="button" class="danger" @click="deleteCustomer">Kunde löschen</button>
    </form>

    <section class="card">
      <h2>Kontakte</h2>
      <table v-if="contacts.length">
        <thead>
          <tr><th>Name</th><th>E-Mail</th><th>Telefon</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="contact in contacts" :key="contact.id">
            <td>{{ contact.first_name }} {{ contact.last_name }}</td>
            <td>{{ contact.email }}</td>
            <td>{{ contact.phone }}</td>
            <td>
              <button @click="contactForm = { ...contact }">Bearbeiten</button>
              <button class="danger" @click="run(() => api.delete(`/contacts/${contact.id}`))">Löschen</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="empty">Noch keine Kontakte.</p>
      <form class="form" @submit.prevent="saveContact">
        <label>Vorname<input v-model="contactForm.first_name" required /></label>
        <label>Nachname<input v-model="contactForm.last_name" required /></label>
        <label>E-Mail<input v-model="contactForm.email" type="email" /></label>
        <label>Telefon<input v-model="contactForm.phone" /></label>
        <button class="primary">{{ contactForm.id ? 'Kontakt speichern' : 'Kontakt anlegen' }}</button>
      </form>
    </section>

    <section class="card">
      <h2>Opportunities</h2>
      <table v-if="opportunities.length">
        <thead>
          <tr><th>Titel</th><th>Phase</th><th class="number">Wert</th><th>Abschluss</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="opportunity in opportunities" :key="opportunity.id">
            <td>{{ opportunity.title }}</td>
            <td>{{ stageLabel(opportunity.stage) }}</td>
            <td class="number">{{ formatCents(opportunity.value_cents) }}</td>
            <td>{{ formatDate(opportunity.expected_close_date) }}</td>
            <td>
              <button @click="editOpportunity(opportunity)">Bearbeiten</button>
              <button class="danger" @click="run(() => api.delete(`/opportunities/${opportunity.id}`))">Löschen</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="empty">Noch keine Opportunities.</p>
      <form class="form" @submit.prevent="saveOpportunity">
        <label>Titel<input v-model="opportunityForm.title" required /></label>
        <label>Wert in Euro<input v-model="opportunityForm.value" inputmode="decimal" placeholder="1.250,50" required /></label>
        <label>Phase
          <select v-model="opportunityForm.stage">
            <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
          </select>
        </label>
        <label>Erwarteter Abschluss<input v-model="opportunityForm.expected_close_date" type="date" required /></label>
        <button class="primary">{{ opportunityForm.id ? 'Opportunity speichern' : 'Opportunity anlegen' }}</button>
      </form>
    </section>
  </template>
</template>
