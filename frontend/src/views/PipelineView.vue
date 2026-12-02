<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { api, queryString } from '../api'
import { STAGES, dealCount, formatCents, formatDate, isOverdue, stageLabel } from '../format'
import { attempt } from '../notify'
import CustomerPicker from '../components/CustomerPicker.vue'

// Figures per stage from /api/pipeline and all opportunities for the cards.
const pipeline = ref(null)
const opportunities = ref([])
// Selected customer id; '' means all customers.
const customerFilter = ref('')
// Stage of the column the card is currently dragged over, used for highlighting.
const dropTarget = ref(null)
const chartElement = ref(null)
let chart = null
// Kept here because the browser hides the drag data until the drop.
let draggedOpportunityId = null

// Customers for the filter, built from the opportunities: only customers that have
// opportunities appear, together with the titles the search can match.
const pickerCustomers = computed(() => {
  const customersById = new Map()
  for (const opportunity of opportunities.value) {
    const customer = customersById.get(opportunity.customer_id) ?? {
      id: opportunity.customer_id,
      name: opportunity.customer_name,
      opportunityTitles: [],
    }
    customer.opportunityTitles.push(opportunity.title)
    customersById.set(customer.id, customer)
  }
  return [...customersById.values()].sort((a, b) => a.name.localeCompare(b.name, 'de'))
})

function opportunitiesInStage(stage) {
  return opportunities.value.filter(
    (opportunity) =>
      opportunity.stage === stage && (!customerFilter.value || opportunity.customer_id === customerFilter.value),
  )
}

function stageSummary(stage) {
  return pipeline.value.stages.find((row) => row.stage === stage)
}

function resizeChart() {
  chart?.resize()
}

// Draws the bar chart. The chart works in euros; the backend sends cents.
function drawChart(stages) {
  // Create the chart once, later calls only replace its data.
  chart ??= echarts.init(chartElement.value)
  const axisText = { color: '#a3adbf' }
  chart.setOption({
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#1e2638',
      borderColor: '#2c3650',
      textStyle: { color: '#e7eaf0' },
      valueFormatter: (value) => formatCents(value * 100),
    },
    legend: { bottom: 0, textStyle: axisText },
    grid: { left: 8, right: 8, top: 16, bottom: 40, containLabel: true },
    xAxis: {
      type: 'category',
      data: stages.map((row) => stageLabel(row.stage)),
      axisLabel: axisText,
      axisLine: { lineStyle: { color: '#2c3650' } },
    },
    yAxis: {
      type: 'value',
      axisLabel: { ...axisText, formatter: (value) => `${value.toLocaleString('de-DE')} €` },
      splitLine: { lineStyle: { color: '#232c40' } },
    },
    series: [
      {
        name: 'Gesamtwert',
        type: 'bar',
        itemStyle: { color: '#6c9cff' },
        data: stages.map((row) => row.total_cents / 100),
      },
      {
        name: 'Gewichteter Wert',
        type: 'bar',
        itemStyle: { color: '#c3d3ff' },
        data: stages.map((row) => row.weighted_cents / 100),
      },
    ],
  })
}

async function load() {
  const loaded = await attempt(async () => {
    // The figures come filtered from the backend. All opportunities are loaded, because
    // the customer search needs them; the board filters its cards in opportunitiesInStage.
    // Both requests run at the same time instead of one after the other.
    const [pipelineData, opportunityList] = await Promise.all([
      api.get(`/pipeline${queryString({ customer_id: customerFilter.value })}`),
      api.get('/opportunities'),
    ])
    pipeline.value = pipelineData
    opportunities.value = opportunityList
  })
  if (loaded) drawChart(pipeline.value.stages)
}

function onDragStart(event, opportunity) {
  draggedOpportunityId = opportunity.id
  event.dataTransfer.effectAllowed = 'move'
  // Some browsers only start a drag when data is set.
  event.dataTransfer.setData('text/plain', String(opportunity.id))
}

async function onDrop(stage) {
  dropTarget.value = null
  const opportunity = opportunities.value.find((item) => item.id === draggedOpportunityId)
  draggedOpportunityId = null
  // Nothing to do for foreign drops or a card dropped back into its own column.
  if (!opportunity || opportunity.stage === stage) return
  await attempt(
    () => api.patch(`/opportunities/${opportunity.id}/stage`, { stage }),
    `„${opportunity.title}“ ist jetzt in ${stageLabel(stage)}.`,
  )
  // Reload in any case, so the board always shows the stored state.
  await load()
}

onMounted(() => {
  load()
  window.addEventListener('resize', resizeChart)
})

// Clean up when leaving the page, so no listener or chart is left behind.
onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>

<template>
  <div class="page-header">
    <div>
      <h1>Pipeline</h1>
      <p class="hint">Karten zwischen den Spalten ziehen, um die Phase zu ändern.</p>
    </div>
    <CustomerPicker v-model="customerFilter" :customers="pickerCustomers" @update:model-value="load" />
  </div>

  <div v-if="pipeline" class="stats">
    <div class="card stat">
      <span>Offene Pipeline</span>
      <strong>{{ formatCents(pipeline.open_total_cents) }}</strong>
    </div>
    <div class="card stat">
      <span>Gewichteter Forecast</span>
      <strong>{{ formatCents(pipeline.forecast_cents) }}</strong>
    </div>
  </div>

  <div v-if="pipeline" class="board">
    <section
      v-for="stage in STAGES"
      :key="stage.value"
      class="column"
      :class="[stage.value, { 'drop-target': dropTarget === stage.value }]"
      @dragover.prevent="dropTarget = stage.value"
      @dragleave="dropTarget = null"
      @drop.prevent="onDrop(stage.value)"
    >
      <header class="column-header">
        <h2>{{ stage.label }}</h2>
        <span class="probability">{{ stageSummary(stage.value).probability }} %</span>
      </header>
      <p class="column-total">
        {{ dealCount(stageSummary(stage.value).count) }} · {{ formatCents(stageSummary(stage.value).total_cents) }}
      </p>
      <article
        v-for="opportunity in opportunitiesInStage(stage.value)"
        :key="opportunity.id"
        class="deal"
        draggable="true"
        @dragstart="onDragStart($event, opportunity)"
      >
        <strong>{{ opportunity.title }}</strong>
        <RouterLink :to="`/customers/${opportunity.customer_id}`" draggable="false">{{ opportunity.customer_name }}</RouterLink>
        <div class="deal-meta">
          <span>{{ formatCents(opportunity.value_cents) }}</span>
          <span :class="{ overdue: isOverdue(opportunity) }">{{ formatDate(opportunity.expected_close_date) }}</span>
        </div>
        <span v-if="isOverdue(opportunity)" class="badge overdue">überfällig</span>
      </article>
      <p v-if="!opportunitiesInStage(stage.value).length" class="drop-hint">Hierher ziehen</p>
    </section>
  </div>

  <div class="card">
    <h2>Wert je Phase</h2>
    <div ref="chartElement" class="chart"></div>
  </div>
</template>
