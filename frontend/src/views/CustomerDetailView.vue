<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { ACTIVITY_KINDS, activityLabel, formatCents, formatDate, isOverdue, stageLabel, today } from '../format'
import { attempt, notify } from '../notify'
import AppDialog from '../components/AppDialog.vue'
import OpportunityDialog from '../components/OpportunityDialog.vue'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const customer = ref(null)
const contacts = ref([])
const opportunities = ref([])
const activities = ref([])
const notFound = ref(false)

const customerDialog = ref(false)
const customerForm = ref({})
const contactDialog = ref(false)
const contactForm = ref({})
const opportunityDialog = ref(false)
const editedOpportunity = ref(null)
const activityDialog = ref(false)
const activityForm = ref({})

async function load() {
  // An unknown customer gets a clear hint on the page instead of an error message.
  try {
    customer.value = await api.get(`/customers/${props.id}`)
  } catch (err) {
    if (err.status === 404) notFound.value = true
    else notify(err.message, 'error')
    return
  }
  return attempt(async () => {
    contacts.value = await api.get(`/customers/${props.id}/contacts`)
    opportunities.value = await api.get(`/opportunities?customer_id=${props.id}`)
    activities.value = await api.get(`/customers/${props.id}/activities`)
    document.title = `${customer.value.name} – CRM Light`
  })
}

function editCustomer() {
  customerForm.value = { ...customer.value }
  customerDialog.value = true
}

async function saveCustomer() {
  const { id, ...data } = customerForm.value
  if (await attempt(() => api.put(`/customers/${id}`, data), 'Kunde gespeichert.')) {
    customerDialog.value = false
    await load()
  }
}

async function deleteCustomer() {
  if (!confirm(`„${customer.value.name}“ mit allen Kontakten und Opportunities löschen?`)) return
  if (await attempt(() => api.delete(`/customers/${props.id}`), 'Kunde gelöscht.')) {
    router.push('/customers')
  }
}

function openContact(contact = null) {
  contactForm.value = contact ? { ...contact } : { id: null, first_name: '', last_name: '', email: '', phone: '' }
  contactDialog.value = true
}

async function saveContact() {
  const { id, customer_id, ...data } = contactForm.value
  const saved = await attempt(
    () => (id ? api.put(`/contacts/${id}`, data) : api.post(`/customers/${props.id}/contacts`, data)),
    id ? 'Kontakt gespeichert.' : 'Kontakt angelegt.',
  )
  if (saved) {
    contactDialog.value = false
    await load()
  }
}

async function deleteContact(contact) {
  if (!confirm(`Kontakt „${contact.first_name} ${contact.last_name}“ löschen?`)) return
  if (await attempt(() => api.delete(`/contacts/${contact.id}`), 'Kontakt gelöscht.')) await load()
}

function openOpportunity(opportunity = null) {
  editedOpportunity.value = opportunity
  opportunityDialog.value = true
}

async function onOpportunitySaved() {
  opportunityDialog.value = false
  await load()
}

async function deleteOpportunity(opportunity) {
  if (!confirm(`Opportunity „${opportunity.title}“ löschen?`)) return
  if (await attempt(() => api.delete(`/opportunities/${opportunity.id}`), 'Opportunity gelöscht.')) await load()
}

function openActivity() {
  activityForm.value = { kind: 'call', occurred_on: today(), text: '' }
  activityDialog.value = true
}

async function saveActivity() {
  if (await attempt(() => api.post(`/customers/${props.id}/activities`, activityForm.value), 'Aktivität gespeichert.')) {
    activityDialog.value = false
    await load()
  }
}

async function deleteActivity(activity) {
  if (!confirm(`${activityLabel(activity.kind)} vom ${formatDate(activity.occurred_on)} löschen?`)) return
  if (await attempt(() => api.delete(`/activities/${activity.id}`), 'Aktivität gelöscht.')) await load()
}

onMounted(load)
</script>

<template>
  <p><RouterLink to="/customers" class="back">← Alle Kunden</RouterLink></p>
  <div v-if="notFound" class="card">
    <h1>Kunde nicht gefunden</h1>
    <p class="empty">Diesen Kunden gibt es nicht oder nicht mehr. Zurück zur <RouterLink to="/customers">Kundenliste</RouterLink>.</p>
  </div>
  <template v-if="customer">
    <div class="page-header">
      <div>
        <h1>{{ customer.name }}</h1>
        <p class="subtitle">{{ [customer.industry, customer.city].filter(Boolean).join(' · ') || 'Keine weiteren Angaben' }}</p>
      </div>
      <div class="actions">
        <button @click="editCustomer">Bearbeiten</button>
        <button class="danger" @click="deleteCustomer">Löschen</button>
      </div>
    </div>

    <section class="card">
      <div class="card-header">
        <h2>Kontakte</h2>
        <button class="primary" @click="openContact()">+ Kontakt</button>
      </div>
      <table v-if="contacts.length">
        <thead>
          <tr><th>Name</th><th>E-Mail</th><th>Telefon</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="contact in contacts" :key="contact.id">
            <td>{{ contact.first_name }} {{ contact.last_name }}</td>
            <td><a v-if="contact.email" :href="`mailto:${contact.email}`">{{ contact.email }}</a></td>
            <td><a v-if="contact.phone" :href="`tel:${contact.phone}`">{{ contact.phone }}</a></td>
            <td class="row-actions">
              <button class="small" @click="openContact(contact)">Bearbeiten</button>
              <button class="small danger" @click="deleteContact(contact)">Löschen</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="empty">Noch keine Kontakte.</p>
    </section>

    <section class="card">
      <div class="card-header">
        <h2>Opportunities</h2>
        <button class="primary" @click="openOpportunity()">+ Opportunity</button>
      </div>
      <table v-if="opportunities.length">
        <thead>
          <tr><th>Titel</th><th>Phase</th><th class="number">Wert</th><th>Abschluss</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="opportunity in opportunities" :key="opportunity.id">
            <td>{{ opportunity.title }}</td>
            <td><span class="badge" :class="opportunity.stage">{{ stageLabel(opportunity.stage) }}</span></td>
            <td class="number">{{ formatCents(opportunity.value_cents) }}</td>
            <td :class="{ overdue: isOverdue(opportunity) }">
              {{ formatDate(opportunity.expected_close_date) }}
              <span v-if="isOverdue(opportunity)" class="badge overdue">überfällig</span>
            </td>
            <td class="row-actions">
              <button class="small" @click="openOpportunity(opportunity)">Bearbeiten</button>
              <button class="small danger" @click="deleteOpportunity(opportunity)">Löschen</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="empty">Noch keine Opportunities.</p>
    </section>

    <section class="card">
      <div class="card-header">
        <h2>Aktivitäten</h2>
        <button class="primary" @click="openActivity">+ Aktivität</button>
      </div>
      <ol v-if="activities.length" class="timeline">
        <li v-for="activity in activities" :key="activity.id">
          <div class="timeline-meta">
            <span class="badge">{{ activityLabel(activity.kind) }}</span>
            <span>{{ formatDate(activity.occurred_on) }}</span>
          </div>
          <p>{{ activity.text }}</p>
          <button class="small danger" @click="deleteActivity(activity)">Löschen</button>
        </li>
      </ol>
      <p v-else class="empty">Noch keine Aktivitäten.</p>
    </section>

    <AppDialog :open="customerDialog" title="Kunde bearbeiten" @close="customerDialog = false">
      <form class="dialog-form" @submit.prevent="saveCustomer">
        <label>Name<input v-model="customerForm.name" required /></label>
        <label>Branche<input v-model="customerForm.industry" /></label>
        <label>Ort<input v-model="customerForm.city" /></label>
        <div class="dialog-actions">
          <button type="button" @click="customerDialog = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <AppDialog :open="contactDialog" :title="contactForm.id ? 'Kontakt bearbeiten' : 'Neuer Kontakt'" @close="contactDialog = false">
      <form class="dialog-form" @submit.prevent="saveContact">
        <label>Vorname<input v-model="contactForm.first_name" required /></label>
        <label>Nachname<input v-model="contactForm.last_name" required /></label>
        <label>E-Mail<input v-model="contactForm.email" type="email" /></label>
        <label>Telefon<input v-model="contactForm.phone" /></label>
        <div class="dialog-actions">
          <button type="button" @click="contactDialog = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <AppDialog :open="activityDialog" title="Neue Aktivität" @close="activityDialog = false">
      <form class="dialog-form" @submit.prevent="saveActivity">
        <label>Art
          <select v-model="activityForm.kind">
            <option v-for="kind in ACTIVITY_KINDS" :key="kind.value" :value="kind.value">{{ kind.label }}</option>
          </select>
        </label>
        <label>Datum<input v-model="activityForm.occurred_on" type="date" required /></label>
        <label>Notiz<textarea v-model="activityForm.text" rows="4" maxlength="1000" required></textarea></label>
        <div class="dialog-actions">
          <button type="button" @click="activityDialog = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <OpportunityDialog
      :open="opportunityDialog"
      :opportunity="editedOpportunity"
      :customer-id="Number(id)"
      @close="opportunityDialog = false"
      @saved="onOpportunitySaved"
    />
  </template>
</template>
