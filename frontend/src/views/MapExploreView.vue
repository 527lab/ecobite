<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { listCategories, listChainStores, listListings } from '../api/listings.js'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import FilterBar from '../components/explore/FilterBar.vue'
import ListingCard from '../components/explore/ListingCard.vue'
import ListingMap from '../components/explore/ListingMap.vue'
import { PRICE_LIMIT, buildListingQuery, groupByStore, hasActiveFilters, sortByDistance } from '../composables/listingSearch.js'
import { useGeolocation } from '../composables/useGeolocation.js'
import { CATEGORY_META } from '../utils/categories.js'
import { CHAIN_STYLE, dealText } from '../utils/chainDeals.js'

const router = useRouter()
const { location, isFallback, locating, notice, locate } = useGeolocation()

const defaultFilters = () => ({ categories: [], minPrice: 0, maxPrice: PRICE_LIMIT, onlyAvailable: true })
const filters = reactive(defaultFilters())
const categories = ref([])

const listings = ref([])
const loading = ref(true)
const error = ref('')
const activeStoreId = ref(null)
const mapRef = ref(null)
const mapWrap = ref(null)

// 連鎖超商（7-ELEVEN、全家）即期折扣時段：失敗時只隱藏，不影響主功能
const CHAIN_RADIUS_KM = 3
const showChains = ref(true)
const chainStores = ref([])
const chainNote = ref('')
const chainNow = ref('')
// 只列最近 3 間，讓桌機首屏保留第一張商品卡與「查看詳情與預訂」
const nearbyChains = computed(() => chainStores.value.slice(0, 3))
const chainApps = ref([]) // 各品牌官方 App 導流資訊（GET /api/chain-stores 的 chains[].app）
async function loadChains() {
  try {
    const res = await listChainStores({ lat: location.value.lat, lng: location.value.lng, radius_km: CHAIN_RADIUS_KM })
    chainStores.value = res.items
    chainNote.value = [res.note, res.attribution].filter(Boolean).join(' ')
    chainNow.value = res.now || ''
    chainApps.value = (res.chains || [])
      .filter((c) => c.app?.url && /^https:\/\//.test(c.app.url))
      .map((c) => ({ key: c.key, ...c.app }))
  } catch {
    chainStores.value = []
    chainApps.value = []
  }
}
function focusChain(item) {
  if (window.matchMedia && !window.matchMedia('(min-width: 1024px)').matches) {
    mapWrap.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
  mapRef.value?.focusChain(item.id)
}
let chainTimer = null

const sorted = computed(() => sortByDistance(listings.value))
const groups = computed(() => groupByStore(sorted.value))
const dirty = computed(() => hasActiveFilters(filters))

// 類別清單失敗時退回前端內建的類別，並在重新載入時再試一次
const fallbackCategories = () => Object.entries(CATEGORY_META).map(([key, m]) => ({ key, label: m.label }))
let categoriesFromApi = false
async function loadCategories() {
  try {
    categories.value = (await listCategories()).items
    categoriesFromApi = true
  } catch {
    categories.value = fallbackCategories()
  }
}

let seq = 0
async function load() {
  if (!categoriesFromApi) loadCategories()
  const mine = ++seq
  loading.value = true
  error.value = ''
  try {
    const res = await listListings(buildListingQuery({ location: location.value, ...filters }))
    if (mine !== seq) return // 已有較新的查詢
    listings.value = res.items
    if (activeStoreId.value && !res.items.some((l) => l.store.id === activeStoreId.value)) {
      activeStoreId.value = null
    }
  } catch (e) {
    if (mine !== seq) return
    error.value = e.message || '載入失敗，請稍後再試'
  } finally {
    if (mine === seq) loading.value = false
  }
}

function updateFilters(next) {
  Object.assign(filters, next)
}
function resetFilters() {
  Object.assign(filters, defaultFilters())
}

// 篩選變更即重新查詢（短暫 debounce，避免拖曳滑桿時狂送請求）
let timer = null
watch(
  () => [filters.categories.join(','), filters.minPrice, filters.maxPrice, filters.onlyAvailable],
  () => {
    clearTimeout(timer)
    timer = setTimeout(load, 250)
  },
)
watch(() => [location.value.lat, location.value.lng], () => {
  clearTimeout(timer)
  load()
  loadChains()
})

// 卡片 → 地圖：移到該店並開啟彈窗；手機上地圖在上方，順便捲回地圖
function focusListing(l) {
  activeStoreId.value = l.store.id
  if (window.matchMedia && !window.matchMedia('(min-width: 1024px)').matches) {
    mapWrap.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
  mapRef.value?.focusStore(l.store.id)
}

// 地圖 → 清單：標記高亮對應卡片並捲到可見
async function selectStore(storeId) {
  activeStoreId.value = storeId
  await nextTick()
  const first = sorted.value.find((l) => l.store.id === storeId)
  if (first) document.getElementById(`listing-card-${first.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

const openListing = (id) => router.push({ name: 'listing', params: { id } })

async function backToMe() {
  await locate()
  mapRef.value?.recenter()
}

onMounted(async () => {
  loadCategories()
  // 先用預設位置立刻載入，定位成功後位置改變會自動重新查詢
  load()
  loadChains()
  // 折扣狀態隨時間變化：每分鐘重新取得
  chainTimer = setInterval(loadChains, 60 * 1000)
  locate()
})
onBeforeUnmount(() => {
  clearTimeout(timer)
  clearInterval(chainTimer)
})
</script>

<template>
  <section class="mx-auto max-w-6xl px-4 py-5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h1 class="text-xl font-bold text-brand-800">
        附近的即期好料
      </h1>
      <AppButton
        variant="secondary"
        size="sm"
        :loading="locating"
        @click="backToMe"
      >
        📍 回到我的位置
      </AppButton>
    </div>

    <p
      v-if="notice"
      class="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800"
      role="status"
    >
      {{ notice }}
    </p>

    <div class="mt-3 rounded-card border border-stone-200 bg-white p-4 shadow-sm">
      <FilterBar
        :categories="categories"
        :filters="filters"
        :dirty="dirty"
        @update:filters="updateFilters"
        @reset="resetFilters"
      />
    </div>

    <div class="mt-4 grid gap-4 lg:grid-cols-2 lg:items-start">
      <div
        ref="mapWrap"
        class="z-0 h-80 scroll-mt-16 overflow-hidden rounded-card border border-stone-200 shadow-sm sm:h-96 lg:sticky lg:top-20 lg:h-[calc(100vh-7rem)]"
      >
        <ListingMap
          ref="mapRef"
          :groups="groups"
          :user-location="location"
          :is-fallback="isFallback"
          :active-store-id="activeStoreId"
          :chain-stores="showChains ? chainStores : []"
          @select-store="selectStore"
          @open-listing="openListing"
        />
      </div>

      <div>
        <div
          v-if="chainStores.length"
          class="mb-4 rounded-card border border-stone-200 bg-white p-4 shadow-sm"
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="font-bold text-stone-800">
              附近超商即期時段
              <span
                v-if="chainNow"
                class="ml-1 text-xs font-normal text-stone-500"
              >現在 {{ chainNow }}</span>
            </h2>
            <label class="flex items-center gap-1.5 text-sm text-stone-600">
              <input
                v-model="showChains"
                type="checkbox"
                class="h-4 w-4 accent-brand-600"
              >
              在地圖顯示
            </label>
          </div>
          <ul class="mt-2 divide-y divide-stone-100">
            <li
              v-for="c in nearbyChains"
              :key="c.id"
            >
              <button
                type="button"
                class="flex w-full items-center gap-3 py-2 text-left hover:bg-stone-50"
                @click="focusChain(c)"
              >
                <span
                  class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-xs font-bold text-white"
                  :class="[CHAIN_STYLE[c.chain]?.bg, c.deal.status === 'active' ? '' : 'opacity-60']"
                >{{ CHAIN_STYLE[c.chain]?.short }}</span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate text-sm font-medium text-stone-800">{{ c.name }}</span>
                  <span class="block text-xs text-stone-500">{{ c.program }}<template v-if="c.distance_km !== null">・{{ Math.round(c.distance_km * 1000) }} m</template></span>
                </span>
                <span
                  class="shrink-0 rounded-full px-2 py-0.5 text-xs font-semibold"
                  :class="c.deal.status === 'active' ? 'bg-brand-50 text-brand-700' : 'bg-stone-100 text-stone-500'"
                >{{ dealText(c.deal) }}</span>
              </button>
            </li>
          </ul>
          <details
            v-if="chainApps.length"
            class="mt-2 rounded-lg bg-stone-50 px-4 py-1"
          >
            <summary class="cursor-pointer py-1 text-xs font-medium text-stone-700">
              想知道還剩哪些品項、幾份？到官方 App 查詢
            </summary>
            <ul class="mt-1 space-y-2 pb-2">
              <li
                v-for="a in chainApps"
                :key="a.key"
                class="text-xs text-stone-600"
              >
                <a
                  :href="a.url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-block py-1 font-medium text-brand-700 underline"
                >{{ a.name }} ↗</a>
                <span class="ml-1">{{ a.path }}</span>
              </li>
            </ul>
          </details>
          <p class="mt-2 text-xs text-stone-400">
            {{ chainNote }}
          </p>
        </div>

        <div class="mb-2 flex items-center justify-between text-sm text-stone-500">
          <span>依距離由近到遠</span>
          <span v-if="!loading && !error">共 {{ sorted.length }} 項</span>
        </div>

        <LoadingSpinner
          v-if="loading && !listings.length"
          label="正在尋找附近的即期品…"
        />
        <div
          v-else-if="error"
          class="rounded-card border border-red-200 bg-red-50 p-4 text-center"
          role="alert"
        >
          <p class="text-sm text-red-700">
            {{ error }}
          </p>
          <AppButton
            class="mt-3"
            size="sm"
            @click="load"
          >
            重新載入
          </AppButton>
        </div>
        <EmptyState
          v-else-if="!sorted.length"
          icon="🔍"
          title="附近目前沒有符合條件的商品"
          description="試試放寬價格區間或取消部分類別"
        >
          <AppButton
            v-if="dirty"
            variant="secondary"
            size="sm"
            @click="resetFilters"
          >
            清除篩選
          </AppButton>
        </EmptyState>
        <ul
          v-else
          class="space-y-3"
          :class="loading ? 'opacity-60' : ''"
        >
          <li
            v-for="l in sorted"
            :id="`listing-card-${l.id}`"
            :key="l.id"
          >
            <ListingCard
              :listing="l"
              :active="l.store.id === activeStoreId"
              @focus="focusListing"
              @open="openListing(l.id)"
            />
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>
