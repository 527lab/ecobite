<script setup>
import { computed, onMounted, ref } from 'vue'
import { getOverview, getStoresRanking, getTrend } from '../api/stats.js'
import AppButton from '../components/AppButton.vue'
import AppCard from '../components/AppCard.vue'
import EmptyState from '../components/EmptyState.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import FactorSource from '../components/dashboard/FactorSource.vue'
import MetricCard from '../components/dashboard/MetricCard.vue'
import StoreRanking from '../components/dashboard/StoreRanking.vue'
import TrendChart from '../components/dashboard/TrendChart.vue'

const RANGES = [7, 14, 30]

const overview = ref(null)
const ranking = ref([])
const trend = ref([])
const days = ref(7)

const loading = ref(true)
const error = ref('')
const trendLoading = ref(false)
const trendError = ref('')
let trendSeq = 0

const errMsg = (e) => (e && e.message) || '載入失敗，請稍後再試'
const trendHasData = computed(() => trend.value.some((d) => d.meals > 0))

async function loadTrend() {
  const seq = ++trendSeq
  trendLoading.value = true
  trendError.value = ''
  try {
    const res = await getTrend(days.value)
    if (seq === trendSeq) trend.value = res.items
  } catch (e) {
    if (seq === trendSeq) trendError.value = errMsg(e)
  } finally {
    if (seq === trendSeq) trendLoading.value = false
  }
}

function setDays(n) {
  if (n === days.value) return
  days.value = n
  loadTrend()
}

async function loadAll() {
  loading.value = true
  error.value = ''
  try {
    const [ov, rk] = await Promise.all([getOverview(), getStoresRanking(10)])
    overview.value = ov
    ranking.value = rk.items
  } catch (e) {
    error.value = errMsg(e)
    loading.value = false
    return
  }
  loading.value = false
  await loadTrend()
}

onMounted(loadAll)
</script>

<template>
  <section class="mx-auto max-w-5xl px-4 py-8">
    <h1 class="text-2xl font-bold text-brand-800">
      永續儀表板
    </h1>
    <p class="mt-1 text-sm text-stone-500">
      每一份被拯救的即期美食，都是一份看得見的減碳成果。
    </p>

    <LoadingSpinner v-if="loading" />

    <AppCard
      v-else-if="error"
      class="mt-6"
    >
      <EmptyState
        icon="⚠️"
        title="無法載入儀表板"
        :description="error"
      >
        <AppButton @click="loadAll">
          重新載入
        </AppButton>
      </EmptyState>
    </AppCard>

    <template v-else>
      <div class="mt-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <MetricCard
          label="累計成功媒合份數"
          icon="🍱"
          unit="份"
          sdg="SDG 12"
          :value="overview.meals"
        />
        <MetricCard
          label="拯救食物重量"
          icon="🥬"
          unit="kg"
          sdg="SDG 2"
          :decimals="1"
          :value="overview.weight_kg"
        />
        <MetricCard
          label="消費者節省金額"
          icon="💰"
          prefix="NT$"
          sdg="SDG 12"
          :value="overview.saved_ntd"
        />
        <MetricCard
          label="減少碳排"
          icon="🌏"
          unit="kg CO₂e"
          sdg="SDG 13"
          :decimals="1"
          :value="overview.co2e_kg"
        />
      </div>

      <AppCard class="mt-6">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-lg font-bold text-brand-800">
            每日趨勢
          </h2>
          <div
            class="flex gap-1"
            role="group"
            aria-label="趨勢天數"
          >
            <button
              v-for="n in RANGES"
              :key="n"
              type="button"
              class="rounded-full border px-3 py-1 text-sm transition"
              :class="n === days
                ? 'border-brand-600 bg-brand-600 text-white'
                : 'border-stone-300 bg-white text-stone-600 hover:bg-stone-50'"
              :aria-pressed="n === days"
              @click="setDays(n)"
            >
              近 {{ n }} 日
            </button>
          </div>
        </div>
        <div class="mt-4">
          <LoadingSpinner v-if="trendLoading && !trend.length" />
          <EmptyState
            v-else-if="trendError"
            icon="⚠️"
            title="趨勢載入失敗"
            :description="trendError"
          >
            <AppButton @click="loadTrend">
              重試
            </AppButton>
          </EmptyState>
          <EmptyState
            v-else-if="!trendHasData"
            title="這段期間還沒有成功媒合紀錄"
            description="有人完成取餐後，趨勢就會出現在這裡。"
          />
          <div
            v-else
            :class="trendLoading ? 'opacity-60' : ''"
          >
            <TrendChart :items="trend" />
          </div>
        </div>
      </AppCard>

      <div class="mt-6 grid gap-6 md:grid-cols-2">
        <AppCard>
          <h2 class="text-lg font-bold text-brand-800">
            店家惜食排行
          </h2>
          <EmptyState
            v-if="!ranking.length"
            title="還沒有店家上榜"
            description="完成第一筆取餐後就會出現排行。"
          />
          <div
            v-else
            class="mt-4"
          >
            <StoreRanking :items="ranking" />
          </div>
        </AppCard>
        <FactorSource :factor="overview.factor" />
      </div>
    </template>
  </section>
</template>
