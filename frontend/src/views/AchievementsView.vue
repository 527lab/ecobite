<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getMyStats } from '../api/orders.js'
import AppCard from '../components/AppCard.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import { formatKg, formatPrice } from '../utils/format.js'
import { badgeStates, nextBadge } from '../utils/orders.js'

const SOURCE_URL = 'https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation'

const stats = ref(null)
const loading = ref(true)
const error = ref('')

const cards = computed(() => {
  const s = stats.value
  if (!s) return []
  return [
    { icon: '🍱', label: '成功取餐', value: `${s.meals} 份`, tone: 'bg-amber-50 text-amber-800' },
    { icon: '⚖️', label: '拯救食物重量', value: formatKg(s.weight_kg), tone: 'bg-brand-50 text-brand-800' },
    { icon: '💰', label: '節省金額', value: formatPrice(s.saved_ntd), tone: 'bg-sky-50 text-sky-800' },
    { icon: '🌍', label: '減碳量', value: `${formatKg(s.co2e_kg).replace('公斤', 'kg')} CO₂e`, tone: 'bg-emerald-50 text-emerald-800' },
  ]
})
const badges = computed(() => badgeStates(stats.value?.meals))
const next = computed(() => nextBadge(stats.value?.meals))

async function load() {
  loading.value = true
  error.value = ''
  try {
    stats.value = await getMyStats()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>

<template>
  <section class="mx-auto max-w-5xl px-4 py-8">
    <h1 class="text-2xl font-bold text-brand-800">
      我的成就
    </h1>
    <p class="mt-1 text-sm text-stone-500">
      只計算已完成取餐的訂單。
    </p>

    <LoadingSpinner v-if="loading" />
    <div
      v-else-if="error"
      class="mt-6 rounded-lg bg-red-50 p-4 text-sm text-red-800"
      role="alert"
    >
      {{ error }}
      <button
        type="button"
        class="ml-2 underline"
        @click="load"
      >
        重試
      </button>
    </div>
    <template v-else-if="stats">
      <div class="mt-5 grid grid-cols-2 gap-3 md:grid-cols-4">
        <AppCard
          v-for="c in cards"
          :key="c.label"
          class="text-center"
        >
          <div
            class="mx-auto flex h-10 w-10 items-center justify-center rounded-full text-xl"
            :class="c.tone"
            aria-hidden="true"
          >
            {{ c.icon }}
          </div>
          <p class="mt-2 text-xs text-stone-500">
            {{ c.label }}
          </p>
          <p class="mt-1 text-xl font-bold text-stone-800 sm:text-2xl">
            {{ c.value }}
          </p>
        </AppCard>
      </div>

      <p
        v-if="!stats.meals"
        class="mt-4 text-sm text-stone-600"
      >
        還沒有完成取餐的紀錄，
        <RouterLink
          to="/"
          class="text-brand-700 underline"
        >
          到地圖找找附近的惜食好物
        </RouterLink>
        ，完成第一份就能解鎖徽章！
      </p>

      <h2 class="mt-8 text-lg font-semibold text-stone-800">
        成就徽章
      </h2>
      <p
        v-if="next"
        class="mt-1 text-sm text-stone-500"
      >
        再取餐 {{ next.remaining }} 份即可解鎖「{{ next.badge.title }}」。
      </p>
      <p
        v-else
        class="mt-1 text-sm text-stone-500"
      >
        太棒了，所有徽章都已解鎖！
      </p>
      <ul class="mt-3 grid gap-3 sm:grid-cols-3">
        <li
          v-for="b in badges"
          :key="b.key"
          class="flex items-center gap-3 rounded-card border p-4"
          :class="b.unlocked ? 'border-brand-300 bg-brand-50' : 'border-stone-200 bg-stone-100 opacity-70'"
        >
          <span
            class="text-3xl"
            :class="b.unlocked ? '' : 'grayscale'"
            aria-hidden="true"
          >{{ b.icon }}</span>
          <div>
            <p class="font-medium text-stone-800">
              {{ b.title }}
              <span class="ml-1 text-xs font-normal text-stone-500">{{ b.unlocked ? '已解鎖' : '未解鎖' }}</span>
            </p>
            <p class="text-xs text-stone-500">
              {{ b.desc }}
            </p>
          </div>
        </li>
      </ul>

      <AppCard class="mt-8">
        <h2 class="text-base font-semibold text-stone-800">
          減碳量怎麼算？
        </h2>
        <p class="mt-2 text-sm text-stone-600">
          減碳量 ＝ 拯救食物重量 × 2.7 kg CO₂e／kg。係數參考 Too Good To Go 公布的估算：每拯救一餐約減少 2.7 kg CO₂e，
          1 餐約 1 kg 食物（國外 2024 年生命週期評估），本專案假設台灣情境與其相近。
        </p>
        <a
          :href="SOURCE_URL"
          target="_blank"
          rel="noopener noreferrer"
          class="mt-2 inline-block text-sm text-brand-700 underline"
        >
          資料來源：Too Good To Go 影響力計算方式
        </a>
      </AppCard>
    </template>
  </section>
</template>
