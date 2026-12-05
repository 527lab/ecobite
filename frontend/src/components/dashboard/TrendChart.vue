<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Chart } from './chart.js'

const props = defineProps({
  // [{date, meals, weight_kg, co2e_kg}]
  items: { type: Array, default: () => [] },
})

const canvas = ref(null)
let chart = null

const shortDate = (d) => d.slice(5).replace('-', '/')

function buildConfig(items) {
  return {
    data: {
      labels: items.map((i) => shortDate(i.date)),
      datasets: [
        {
          type: 'bar',
          label: '媒合份數',
          data: items.map((i) => i.meals),
          backgroundColor: '#86efac',
          borderRadius: 4,
          yAxisID: 'y',
          order: 2,
        },
        {
          type: 'line',
          label: '減碳量（kg CO₂e）',
          data: items.map((i) => i.co2e_kg),
          borderColor: '#f59e0b',
          backgroundColor: '#f59e0b',
          tension: 0.3,
          yAxisID: 'y1',
          order: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: { legend: { position: 'bottom' } },
      scales: {
        x: { ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 10 } },
        y: { beginAtZero: true, position: 'left', title: { display: true, text: '份數' }, ticks: { precision: 0 } },
        y1: { beginAtZero: true, position: 'right', title: { display: true, text: 'kg CO₂e' }, grid: { drawOnChartArea: false } },
      },
    },
  }
}

function render() {
  if (!canvas.value) return
  chart?.destroy()
  chart = new Chart(canvas.value, buildConfig(props.items))
}

onMounted(render)
watch(() => props.items, render)
onBeforeUnmount(() => {
  chart?.destroy()
  chart = null
})
</script>

<template>
  <div class="relative h-64 w-full sm:h-80">
    <canvas
      ref="canvas"
      role="img"
      aria-label="近期每日媒合份數與減碳量趨勢圖"
    />
  </div>
</template>
