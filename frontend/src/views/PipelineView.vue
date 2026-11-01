<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api'
import { formatCents, stageLabel } from '../format'

const pipeline = ref(null)
const error = ref('')
const chartElement = ref(null)
let chart = null

function resizeChart() {
  chart?.resize()
}

function drawChart(stages) {
  chart = echarts.init(chartElement.value)
  chart.setOption({
    tooltip: {
      trigger: 'axis',
      valueFormatter: (value) => formatCents(value * 100),
    },
    legend: { bottom: 0 },
    grid: { left: 8, right: 8, top: 16, bottom: 40, containLabel: true },
    xAxis: { type: 'category', data: stages.map((s) => stageLabel(s.stage)) },
    yAxis: {
      type: 'value',
      axisLabel: { formatter: (value) => `${value.toLocaleString('de-DE')} €` },
    },
    series: [
      {
        name: 'Gesamtwert',
        type: 'bar',
        itemStyle: { color: '#1f5fbf' },
        data: stages.map((s) => s.total_cents / 100),
      },
      {
        name: 'Gewichteter Wert',
        type: 'bar',
        itemStyle: { color: '#8fb3e8' },
        data: stages.map((s) => s.weighted_cents / 100),
      },
    ],
  })
}

onMounted(async () => {
  try {
    pipeline.value = await api.get('/pipeline')
    drawChart(pipeline.value.stages)
    window.addEventListener('resize', resizeChart)
  } catch (err) {
    error.value = err.message
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>

<template>
  <h1>Pipeline</h1>
  <p v-if="error" class="error">{{ error }}</p>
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
  <div class="card">
    <div ref="chartElement" class="chart"></div>
  </div>
  <div v-if="pipeline" class="card">
    <table>
      <thead>
        <tr>
          <th>Phase</th>
          <th class="number">Wahrscheinlichkeit</th>
          <th class="number">Anzahl</th>
          <th class="number">Gesamtwert</th>
          <th class="number">Gewichtet</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in pipeline.stages" :key="row.stage">
          <td>{{ stageLabel(row.stage) }}</td>
          <td class="number">{{ row.probability }} %</td>
          <td class="number">{{ row.count }}</td>
          <td class="number">{{ formatCents(row.total_cents) }}</td>
          <td class="number">{{ formatCents(row.weighted_cents) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
