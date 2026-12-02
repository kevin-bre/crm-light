<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, queryString } from '../api'
import { formatCents } from '../format'
import { attempt } from '../notify'
import AppDialog from '../components/AppDialog.vue'

const router = useRouter()
const customers = ref([])
const search = ref('')
const dialogOpen = ref(false)
const newCustomer = ref({})

function load() {
  return attempt(async () => {
    customers.value = await api.get(`/customers${queryString({ q: search.value })}`)
  })
}

function openDialog() {
  newCustomer.value = { name: '', industry: '', city: '' }
  dialogOpen.value = true
}

async function createCustomer() {
  let created
  const saved = await attempt(async () => {
    created = await api.post('/customers', newCustomer.value)
  }, 'Kunde angelegt.')
  if (saved) {
    dialogOpen.value = false
    router.push(`/customers/${created.id}`)
  }
}

onMounted(load)
</script>

<template>
  <div class="page-header">
    <h1>Kunden</h1>
    <button class="primary" @click="openDialog">+ Neuer Kunde</button>
  </div>
  <div class="card">
    <div class="toolbar">
      <input v-model="search" type="search" placeholder="Name, Branche oder Ort suchen …" aria-label="Kunden suchen" @input="load" />
    </div>
    <table v-if="customers.length">
      <thead>
        <tr><th>Name</th><th>Branche</th><th>Ort</th><th class="number">Offene Deals</th><th class="number">Offener Wert</th></tr>
      </thead>
      <tbody>
        <tr v-for="customer in customers" :key="customer.id" class="clickable" @click="router.push(`/customers/${customer.id}`)">
          <td><RouterLink :to="`/customers/${customer.id}`">{{ customer.name }}</RouterLink></td>
          <td>{{ customer.industry }}</td>
          <td>{{ customer.city }}</td>
          <td class="number">{{ customer.open_count }}</td>
          <td class="number">{{ customer.open_count ? formatCents(customer.open_total_cents) : '–' }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else class="empty">Keine Kunden gefunden.</p>
  </div>

  <AppDialog :open="dialogOpen" title="Neuer Kunde" @close="dialogOpen = false">
    <form class="dialog-form" @submit.prevent="createCustomer">
      <label>Name<input v-model="newCustomer.name" required /></label>
      <label>Branche<input v-model="newCustomer.industry" /></label>
      <label>Ort<input v-model="newCustomer.city" /></label>
      <div class="dialog-actions">
        <button type="button" @click="dialogOpen = false">Abbrechen</button>
        <button class="primary">Anlegen</button>
      </div>
    </form>
  </AppDialog>
</template>
