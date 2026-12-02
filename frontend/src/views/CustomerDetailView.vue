<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { ACTIVITY_KINDS, activityLabel, formatCents, formatDate, isOverdue, stageLabel, today } from '../format'
import { attempt, notify } from '../notify'
import AppDialog from '../components/AppDialog.vue'
import OpportunityDialog from '../components/OpportunityDialog.vue'

// The customer id comes from the address /customers/:id, so it arrives as text.
const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const customer = ref(null)
const contacts = ref([])
const opportunities = ref([])
const activities = ref([])
const notFound = ref(false)

const customerDialogOpen = ref(false)
// Form contents of the dialogs; filled when a dialog opens.
const customerForm = ref({})
const contactDialogOpen = ref(false)
const contactForm = ref({})
const opportunityDialogOpen = ref(false)
const editedOpportunity = ref(null)
const activityDialogOpen = ref(false)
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
  // The customer exists, now load everything that belongs to it.
  return attempt(async () => {
    contacts.value = await api.get(`/customers/${props.id}/contacts`)
    opportunities.value = await api.get(`/opportunities?customer_id=${props.id}`)
    activities.value = await api.get(`/customers/${props.id}/activities`)
    document.title = `${customer.value.name} – CRM Light`
  })
}

function editCustomer() {
  customerForm.value = { ...customer.value }
  customerDialogOpen.value = true
}

async function saveCustomer() {
  // The id is part of the address, the remaining fields form the request body.
  const { id, ...fields } = customerForm.value
  if (await attempt(() => api.put(`/customers/${id}`, fields), 'Kunde gespeichert.')) {
    customerDialogOpen.value = false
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
  contactDialogOpen.value = true
}

async function saveContact() {
  // id and customer_id are not sent: the address already identifies both.
  const { id, customer_id, ...fields } = contactForm.value
  const saved = await attempt(
    () => (id ? api.put(`/contacts/${id}`, fields) : api.post(`/customers/${props.id}/contacts`, fields)),
    id ? 'Kontakt gespeichert.' : 'Kontakt angelegt.',
  )
  if (saved) {
    contactDialogOpen.value = false
    await load()
  }
}

async function deleteContact(contact) {
  if (!confirm(`Kontakt „${contact.first_name} ${contact.last_name}“ löschen?`)) return
  if (await attempt(() => api.delete(`/contacts/${contact.id}`), 'Kontakt gelöscht.')) await load()
}

function openOpportunity(opportunity = null) {
  editedOpportunity.value = opportunity
  opportunityDialogOpen.value = true
}

async function onOpportunitySaved() {
  opportunityDialogOpen.value = false
  await load()
}

async function deleteOpportunity(opportunity) {
  if (!confirm(`Opportunity „${opportunity.title}“ löschen?`)) return
  if (await attempt(() => api.delete(`/opportunities/${opportunity.id}`), 'Opportunity gelöscht.')) await load()
}

function openActivity() {
  activityForm.value = { kind: 'call', occurred_on: today(), text: '' }
  activityDialogOpen.value = true
}

async function saveActivity() {
  if (await attempt(() => api.post(`/customers/${props.id}/activities`, activityForm.value), 'Aktivität gespeichert.')) {
    activityDialogOpen.value = false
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

    <AppDialog :open="customerDialogOpen" title="Kunde bearbeiten" @close="customerDialogOpen = false">
      <form class="dialog-form" @submit.prevent="saveCustomer">
        <label>Name<input v-model="customerForm.name" required /></label>
        <label>Branche<input v-model="customerForm.industry" /></label>
        <label>Ort<input v-model="customerForm.city" /></label>
        <div class="dialog-actions">
          <button type="button" @click="customerDialogOpen = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <AppDialog :open="contactDialogOpen" :title="contactForm.id ? 'Kontakt bearbeiten' : 'Neuer Kontakt'" @close="contactDialogOpen = false">
      <form class="dialog-form" @submit.prevent="saveContact">
        <label>Vorname<input v-model="contactForm.first_name" required /></label>
        <label>Nachname<input v-model="contactForm.last_name" required /></label>
        <label>E-Mail<input v-model="contactForm.email" type="email" /></label>
        <label>Telefon<input v-model="contactForm.phone" /></label>
        <div class="dialog-actions">
          <button type="button" @click="contactDialogOpen = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <AppDialog :open="activityDialogOpen" title="Neue Aktivität" @close="activityDialogOpen = false">
      <form class="dialog-form" @submit.prevent="saveActivity">
        <label>Art
          <select v-model="activityForm.kind">
            <option v-for="kind in ACTIVITY_KINDS" :key="kind.value" :value="kind.value">{{ kind.label }}</option>
          </select>
        </label>
        <label>Datum<input v-model="activityForm.occurred_on" type="date" required /></label>
        <label>Notiz<textarea v-model="activityForm.text" rows="4" maxlength="1000" required></textarea></label>
        <div class="dialog-actions">
          <button type="button" @click="activityDialogOpen = false">Abbrechen</button>
          <button class="primary">Speichern</button>
        </div>
      </form>
    </AppDialog>

    <OpportunityDialog
      :open="opportunityDialogOpen"
      :opportunity="editedOpportunity"
      :customer-id="Number(id)"
      @close="opportunityDialogOpen = false"
      @saved="onOpportunitySaved"
    />
  </template>
</template>
