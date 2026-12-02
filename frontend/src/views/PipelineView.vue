<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api'
import { STAGES, dealCount, formatCents, formatDate, isOverdue, stageLabel } from '../format'
import { attempt } from '../notify'

const pipeline = ref(null)
const opportunities = ref([])
const dropTarget = ref(null)
const chartElement = ref(null)
let chart = null
let draggedId = null

function inStage(stage) {
  return opportunities.value.filter((opportunity) => opportunity.stage === stage)
}

function summary(stage) {
  return pipeline.value.stages.find((row) => row.stage === stage)
}

function resizeChart() {
  chart?.resize()
}

function drawChart(stages) {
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
      data: stages.map((s) => stageLabel(s.stage)),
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
        data: stages.map((s) => s.total_cents / 100),
      },
      {
        name: 'Gewichteter Wert',
        type: 'bar',
        itemStyle: { color: '#c3d3ff' },
        data: stages.map((s) => s.weighted_cents / 100),
      },
    ],
  })
}

async function load() {
  const loaded = await attempt(async () => {
    ;[pipeline.value, opportunities.value] = await Promise.all([api.get('/pipeline'), api.get('/opportunities')])
  })
  if (loaded) drawChart(pipeline.value.stages)
}

function onDragStart(event, opportunity) {
  draggedId = opportunity.id
  event.dataTransfer.effectAllowed = 'move'
  // Some browsers only start a drag when data is set.
  event.dataTransfer.setData('text/plain', String(opportunity.id))
}

async function onDrop(stage) {
  dropTarget.value = null
  const opportunity = opportunities.value.find((item) => item.id === draggedId)
  draggedId = null
  if (!opportunity || opportunity.stage === stage) return
  await attempt(
    () => api.patch(`/opportunities/${opportunity.id}/stage`, { stage }),
    `„${opportunity.title}“ ist jetzt in ${stageLabel(stage)}.`,
  )
  await load()
}

onMounted(() => {
  load()
  window.addEventListener('resize', resizeChart)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>

<template>
  <div class="page-header">
    <h1>Pipeline</h1>
    <p class="hint">Karten zwischen den Spalten ziehen, um die Phase zu ändern.</p>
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
        <span class="probability">{{ summary(stage.value).probability }} %</span>
      </header>
      <p class="column-total">
        {{ dealCount(summary(stage.value).count) }} · {{ formatCents(summary(stage.value).total_cents) }}
      </p>
      <article
        v-for="opportunity in inStage(stage.value)"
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
      <p v-if="!inStage(stage.value).length" class="drop-hint">Hierher ziehen</p>
    </section>
  </div>

  <div class="card">
    <h2>Wert je Phase</h2>
    <div ref="chartElement" class="chart"></div>
  </div>
</template>
