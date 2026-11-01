<script setup>
import { onMounted, ref } from 'vue'
import { api, queryString } from '../api'
import { STAGES, formatCents, formatDate } from '../format'

const opportunities = ref([])
const search = ref('')
const stageFilter = ref('')
const error = ref('')

async function load() {
  opportunities.value = await api.get(
    `/opportunities${queryString({ q: search.value, stage: stageFilter.value })}`,
  )
}

async function changeStage(opportunity, stage) {
  error.value = ''
  try {
    await api.patch(`/opportunities/${opportunity.id}/stage`, { stage })
  } catch (err) {
    error.value = err.message
  }
  await load()
}

onMounted(load)
</script>

<template>
  <h1>Opportunities</h1>
  <p v-if="error" class="error">{{ error }}</p>
  <div class="card">
    <div class="toolbar">
      <label>Suche<input v-model="search" type="search" @input="load" /></label>
      <label>Phase
        <select v-model="stageFilter" @change="load">
          <option value="">Alle Phasen</option>
          <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
        </select>
      </label>
    </div>
    <table v-if="opportunities.length">
      <thead>
        <tr><th>Titel</th><th>Kunde</th><th class="number">Wert</th><th>Abschluss</th><th>Phase</th></tr>
      </thead>
      <tbody>
        <tr v-for="opportunity in opportunities" :key="opportunity.id">
          <td>{{ opportunity.title }}</td>
          <td><RouterLink :to="`/customers/${opportunity.customer_id}`">{{ opportunity.customer_name }}</RouterLink></td>
          <td class="number">{{ formatCents(opportunity.value_cents) }}</td>
          <td>{{ formatDate(opportunity.expected_close_date) }}</td>
          <td>
            <select
              :value="opportunity.stage"
              :aria-label="`Phase von ${opportunity.title}`"
              @change="changeStage(opportunity, $event.target.value)"
            >
              <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
            </select>
          </td>
        </tr>
      </tbody>
    </table>
    <p v-else class="empty">Keine Opportunities gefunden.</p>
  </div>
</template>
