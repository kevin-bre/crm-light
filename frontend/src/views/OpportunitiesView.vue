<script setup>
import { onMounted, ref } from 'vue'
import { api, queryString } from '../api'
import { STAGES, formatCents, formatDate, isOverdue, stageLabel } from '../format'
import { attempt } from '../notify'
import OpportunityDialog from '../components/OpportunityDialog.vue'

const opportunities = ref([])
const search = ref('')
const stageFilter = ref('')
const dialogOpen = ref(false)
const editedOpportunity = ref(null)

function load() {
  return attempt(async () => {
    opportunities.value = await api.get(
      `/opportunities${queryString({ q: search.value, stage: stageFilter.value })}`,
    )
  })
}

async function changeStage(opportunity, stage) {
  await attempt(
    () => api.patch(`/opportunities/${opportunity.id}/stage`, { stage }),
    `„${opportunity.title}“ ist jetzt in ${stageLabel(stage)}.`,
  )
  await load()
}

function openDialog(opportunity = null) {
  editedOpportunity.value = opportunity
  dialogOpen.value = true
}

async function onSaved() {
  dialogOpen.value = false
  await load()
}

onMounted(load)
</script>

<template>
  <div class="page-header">
    <h1>Opportunities</h1>
    <button class="primary" @click="openDialog()">+ Neue Opportunity</button>
  </div>
  <div class="card">
    <div class="toolbar">
      <input v-model="search" type="search" placeholder="Titel oder Kunde suchen …" aria-label="Opportunities suchen" @input="load" />
      <select v-model="stageFilter" aria-label="Nach Phase filtern" @change="load">
        <option value="">Alle Phasen</option>
        <option v-for="stage in STAGES" :key="stage.value" :value="stage.value">{{ stage.label }}</option>
      </select>
    </div>
    <table v-if="opportunities.length">
      <thead>
        <tr><th>Titel</th><th>Kunde</th><th class="number">Wert</th><th>Abschluss</th><th>Phase</th></tr>
      </thead>
      <tbody>
        <tr v-for="opportunity in opportunities" :key="opportunity.id">
          <td><button class="link" title="Bearbeiten" @click="openDialog(opportunity)">{{ opportunity.title }}</button></td>
          <td><RouterLink :to="`/customers/${opportunity.customer_id}`">{{ opportunity.customer_name }}</RouterLink></td>
          <td class="number">{{ formatCents(opportunity.value_cents) }}</td>
          <td :class="{ overdue: isOverdue(opportunity) }">
            {{ formatDate(opportunity.expected_close_date) }}
            <span v-if="isOverdue(opportunity)" class="badge overdue">überfällig</span>
          </td>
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

  <OpportunityDialog :open="dialogOpen" :opportunity="editedOpportunity" @close="dialogOpen = false" @saved="onSaved" />
</template>
