<script setup>
import { onMounted, ref } from 'vue'
import { api, queryString } from '../api'

const customers = ref([])
const search = ref('')
const form = ref({ name: '', industry: '', city: '' })
const error = ref('')

async function load() {
  customers.value = await api.get(`/customers${queryString({ q: search.value })}`)
}

async function createCustomer() {
  error.value = ''
  try {
    await api.post('/customers', form.value)
    form.value = { name: '', industry: '', city: '' }
    await load()
  } catch (err) {
    error.value = err.message
  }
}

onMounted(load)
</script>

<template>
  <h1>Kunden</h1>
  <form class="card form" @submit.prevent="createCustomer">
    <label>Name<input v-model="form.name" required /></label>
    <label>Branche<input v-model="form.industry" /></label>
    <label>Ort<input v-model="form.city" /></label>
    <button class="primary">Kunde anlegen</button>
    <p v-if="error" class="error">{{ error }}</p>
  </form>
  <div class="card">
    <div class="toolbar">
      <label>Suche<input v-model="search" type="search" @input="load" /></label>
    </div>
    <table v-if="customers.length">
      <thead>
        <tr><th>Name</th><th>Branche</th><th>Ort</th></tr>
      </thead>
      <tbody>
        <tr v-for="customer in customers" :key="customer.id">
          <td><RouterLink :to="`/customers/${customer.id}`">{{ customer.name }}</RouterLink></td>
          <td>{{ customer.industry }}</td>
          <td>{{ customer.city }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else class="empty">Keine Kunden gefunden.</p>
  </div>
</template>
