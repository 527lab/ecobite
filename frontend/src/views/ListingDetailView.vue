<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getListing } from '../api/listings.js'
import { createOrder } from '../api/orders.js'
import AppButton from '../components/AppButton.vue'
import AppCard from '../components/AppCard.vue'
import CategoryBadge from '../components/CategoryBadge.vue'
import EmptyState from '../components/EmptyState.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import StoreMiniMap from '../components/explore/StoreMiniMap.vue'
import { useToast } from '../components/useToast.js'
import { discountInfo, quantityOptions } from '../composables/listingSearch.js'
import { useAuthStore } from '../stores/auth.js'
import { formatKg, formatPickupWindow, formatPrice } from '../utils/format.js'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToast()

const listing = ref(null)
const loading = ref(true)
const error = ref('')
const notFound = ref(false)
const quantity = ref(1)
const submitting = ref(false)
const placedOrder = ref(null)
let redirectTimer = null

const discount = computed(() => (listing.value ? discountInfo(listing.value.original_price, listing.value.discount_price) : null))
const expired = computed(() => listing.value && Date.parse(listing.value.pickup_end) <= Date.now())
const soldOut = computed(() => !listing.value || !listing.value.is_active || listing.value.quantity <= 0 || expired.value)
const options = computed(() => (soldOut.value ? [] : quantityOptions(listing.value.quantity)))
const totalPrice = computed(() => (listing.value ? listing.value.discount_price * quantity.value : 0))
const totalKg = computed(() => (listing.value ? listing.value.weight_kg * quantity.value : 0))

let seq = 0
async function load({ quiet = false } = {}) {
  const mine = ++seq
  if (!quiet) loading.value = true
  error.value = ''
  notFound.value = false
  try {
    const data = await getListing(route.params.id)
    if (mine !== seq) return // 已有較新的查詢（例如切換到別的商品）
    listing.value = data
    // 庫存變少時，數量不得超過剩餘
    const max = options.value.length
    if (quantity.value > max) quantity.value = Math.max(1, max)
  } catch (e) {
    if (mine !== seq) return
    if (e.status === 404) notFound.value = true
    else error.value = e.message || '載入失敗，請稍後再試'
  } finally {
    if (mine === seq) loading.value = false
  }
}

watch(() => route.params.id, () => {
  clearTimeout(redirectTimer)
  quantity.value = 1
  placedOrder.value = null
  load()
}, { immediate: true })

function goLogin() {
  router.push({ name: 'login', query: { redirect: route.fullPath } })
}

async function reserve() {
  if (!auth.isLoggedIn) return goLogin()
  if (!auth.isConsumer || soldOut.value) return
  submitting.value = true
  try {
    placedOrder.value = await createOrder(listing.value.id, quantity.value)
    listing.value.quantity = Math.max(0, listing.value.quantity - placedOrder.value.quantity)
    toast.success('預訂成功！請於取餐時段到店付款自取')
    redirectTimer = setTimeout(() => router.push('/orders'), 4000)
  } catch (e) {
    if (e.code === 'sold_out') {
      toast.error('哎呀，這份商品剛被搶光了或庫存不足，已為您更新最新庫存')
      await load({ quiet: true })
    } else {
      toast.error(e.message || '預訂失敗，請稍後再試')
    }
  } finally {
    submitting.value = false
  }
}

onBeforeUnmount(() => clearTimeout(redirectTimer))
</script>

<template>
  <section class="mx-auto max-w-5xl px-4 py-5">
    <RouterLink
      to="/"
      class="text-sm text-brand-700 hover:underline"
    >
      ← 回到地圖探索
    </RouterLink>

    <LoadingSpinner
      v-if="loading"
      label="載入商品中…"
    />
    <EmptyState
      v-else-if="notFound"
      icon="🫥"
      title="找不到這個商品"
      description="它可能已下架或不存在"
    >
      <AppButton @click="router.push('/')">
        回到地圖探索
      </AppButton>
    </EmptyState>
    <div
      v-else-if="error"
      class="mt-4 rounded-card border border-red-200 bg-red-50 p-4 text-center"
      role="alert"
    >
      <p class="text-sm text-red-700">
        {{ error }}
      </p>
      <AppButton
        class="mt-3"
        size="sm"
        @click="load()"
      >
        重新載入
      </AppButton>
    </div>

    <div
      v-else-if="listing"
      class="mt-3 grid gap-4 md:grid-cols-5"
    >
      <div class="space-y-4 md:col-span-3">
        <AppCard>
          <div class="flex items-start justify-between gap-2">
            <h1 class="text-2xl font-bold text-stone-800">
              {{ listing.title }}
            </h1>
            <CategoryBadge :category="listing.category" />
          </div>
          <p
            v-if="listing.description"
            class="mt-2 text-stone-600"
          >
            {{ listing.description }}
          </p>

          <div class="mt-4 flex flex-wrap items-baseline gap-3">
            <span class="text-3xl font-bold text-brand-700">{{ formatPrice(listing.discount_price) }}</span>
            <span class="text-stone-400 line-through">{{ formatPrice(listing.original_price) }}</span>
            <span
              v-if="discount.label"
              class="rounded bg-amber-100 px-2 py-0.5 text-sm font-medium text-amber-800"
            >
              {{ discount.label }}
            </span>
          </div>

          <dl class="mt-4 grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt class="text-stone-500">
                取餐時段
              </dt>
              <dd class="font-medium text-stone-800">
                {{ formatPickupWindow(listing.pickup_start, listing.pickup_end) }}
              </dd>
            </div>
            <div>
              <dt class="text-stone-500">
                剩餘份數
              </dt>
              <dd
                class="font-medium"
                :class="soldOut ? 'text-red-600' : 'text-stone-800'"
              >
                {{ soldOut ? '已售完' : `${listing.quantity} 份` }}
              </dd>
            </div>
            <div>
              <dt class="text-stone-500">
                預估重量
              </dt>
              <dd class="font-medium text-stone-800">
                每份約 {{ formatKg(listing.weight_kg) }}
              </dd>
            </div>
          </dl>
        </AppCard>

        <AppCard>
          <h2 class="font-bold text-stone-800">
            店家資訊
          </h2>
          <p class="mt-1 text-stone-700">
            {{ listing.store.name }}
          </p>
          <p class="text-sm text-stone-500">
            📍 {{ listing.store.address }}
          </p>
          <p
            v-if="listing.store.phone"
            class="text-sm text-stone-500"
          >
            ☎ {{ listing.store.phone }}
          </p>
          <div class="mt-3">
            <StoreMiniMap
              :lat="listing.store.lat"
              :lng="listing.store.lng"
              :name="listing.store.name"
            />
          </div>
        </AppCard>
      </div>

      <div class="md:col-span-2">
        <AppCard class="md:sticky md:top-20">
          <template v-if="placedOrder">
            <h2 class="text-lg font-bold text-brand-800">
              ✅ 預訂成功
            </h2>
            <p class="mt-2 text-sm text-stone-600">
              取餐時請向店家出示核銷碼：
            </p>
            <p
              class="my-3 rounded-lg bg-brand-50 py-3 text-center font-mono text-3xl font-bold tracking-widest text-brand-800"
              data-testid="verify-code"
            >
              {{ placedOrder.verify_code }}
            </p>
            <p class="text-sm text-stone-600">
              到店付款自取，共 {{ placedOrder.quantity }} 份・{{ formatPrice(placedOrder.unit_price * placedOrder.quantity) }}
            </p>
            <AppButton
              class="mt-4"
              block
              @click="router.push('/orders')"
            >
              前往我的訂單
            </AppButton>
            <p class="mt-2 text-center text-xs text-stone-400">
              幾秒後將自動前往我的訂單
            </p>
          </template>

          <template v-else>
            <h2 class="font-bold text-stone-800">
              預訂這份即期品
            </h2>
            <p class="mt-1 rounded-lg bg-amber-50 px-3 py-2 text-sm font-medium text-amber-800">
              💵 到店付款自取（不需線上付款）
            </p>

            <div
              v-if="!soldOut"
              class="mt-4"
            >
              <label
                for="qty"
                class="text-sm font-medium text-stone-700"
              >數量</label>
              <select
                id="qty"
                v-model.number="quantity"
                class="mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2"
              >
                <option
                  v-for="n in options"
                  :key="n"
                  :value="n"
                >
                  {{ n }} 份
                </option>
              </select>
              <p class="mt-3 flex items-baseline justify-between text-sm text-stone-600">
                <span>合計（到店支付）</span>
                <span class="text-xl font-bold text-brand-700">{{ formatPrice(totalPrice) }}</span>
              </p>
              <p class="text-right text-xs text-stone-400">
                約 {{ formatKg(totalKg) }}
              </p>
            </div>
            <p
              v-else
              class="mt-4 rounded-lg bg-stone-100 px-3 py-3 text-center text-sm text-stone-600"
            >
              {{ expired ? '此商品的取餐時段已結束' : '這份商品已售完，下次早點來喔！' }}
            </p>

            <div class="mt-4">
              <AppButton
                v-if="soldOut"
                block
                size="lg"
                disabled
              >
                已售完
              </AppButton>
              <template v-else-if="!auth.isLoggedIn">
                <AppButton
                  block
                  size="lg"
                  @click="goLogin"
                >
                  登入後預訂
                </AppButton>
                <p class="mt-2 text-center text-xs text-stone-500">
                  登入後會回到此頁繼續預訂
                </p>
              </template>
              <template v-else-if="auth.isMerchant">
                <AppButton
                  block
                  size="lg"
                  disabled
                >
                  商家帳號無法預訂
                </AppButton>
                <p class="mt-2 text-center text-xs text-stone-500">
                  預訂僅限消費者帳號；請改用消費者帳號登入。
                </p>
              </template>
              <AppButton
                v-else
                block
                size="lg"
                :loading="submitting"
                @click="reserve"
              >
                確認預訂 {{ quantity }} 份
              </AppButton>
            </div>
          </template>
        </AppCard>
      </div>
    </div>
  </section>
</template>
