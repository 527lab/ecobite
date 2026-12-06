<script setup>
import { reactive, ref } from 'vue'
import AppButton from '../AppButton.vue'
import AppCard from '../AppCard.vue'
import CategoryBadge from '../CategoryBadge.vue'
import EmptyState from '../EmptyState.vue'
import LoadingSpinner from '../LoadingSpinner.vue'
import { useToast } from '../useToast.js'
import * as merchantApi from '../../api/merchant.js'
import { formatPickupWindow, formatPrice } from '../../utils/format.js'
import ConfirmDialog from './ConfirmDialog.vue'
import ListingForm from './ListingForm.vue'
import { listingStatus } from './merchantUtils.js'

defineProps({
  listings: { type: Array, required: true },
  loading: { type: Boolean, default: false },
})
// updated：PATCH 回傳的最新商品，父層立即原地更新；changed：重新載入整個清單
const emit = defineEmits(['changed', 'updated'])
const toast = useToast()

const editing = ref(null) // null 關閉；'new' 新增；Listing 編輯
const saving = ref(false)
const busyIds = reactive(new Set()) // 進行中的商品 id（逐筆鎖定）
const toDelete = ref(null)
const deleting = ref(false)

function startEdit(l) {
  editing.value = l
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const errMsg = (e) => e?.message || '操作失敗，請稍後再試'

async function save(payload) {
  if (saving.value) return
  saving.value = true
  try {
    if (editing.value === 'new') {
      await merchantApi.createListing(payload)
      toast.success('已新增商品')
    } else {
      emit('updated', await merchantApi.updateListing(editing.value.id, payload))
      toast.success('已更新商品')
    }
    editing.value = null
    emit('changed')
  } catch (e) {
    toast.error(errMsg(e))
  } finally {
    saving.value = false
  }
}

async function patch(listing, payload, okMsg) {
  if (busyIds.has(listing.id)) return
  busyIds.add(listing.id)
  try {
    // 以後端回傳的完整商品立即更新畫面，下一次操作才不會讀到過期的庫存／狀態
    emit('updated', await merchantApi.updateListing(listing.id, payload))
    if (okMsg) toast.success(okMsg)
  } catch (e) {
    toast.error(errMsg(e))
    emit('changed')
  } finally {
    busyIds.delete(listing.id)
  }
}

const toggleActive = (l) =>
  patch(l, { is_active: !l.is_active }, l.is_active ? `已下架「${l.title}」` : `已上架「${l.title}」`)

function adjustStock(l, delta) {
  const next = l.quantity + delta
  if (next < 0) return
  return patch(l, { quantity: next })
}

async function doDelete() {
  const l = toDelete.value
  if (!l || deleting.value) return
  deleting.value = true
  try {
    await merchantApi.deleteListing(l.id)
    toast.success(`已刪除「${l.title}」`)
    toDelete.value = null
    emit('changed')
  } catch (e) {
    toast.error(errMsg(e))
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <div class="space-y-4">
    <AppCard v-if="editing">
      <ListingForm
        :key="editing === 'new' ? 'new' : editing.id"
        :listing="editing === 'new' ? null : editing"
        :saving="saving"
        @submit="save"
        @cancel="editing = null"
      />
    </AppCard>

    <div
      v-else
      class="flex items-center justify-between"
    >
      <h2 class="text-lg font-bold text-stone-800">
        全部商品（{{ listings.length }}）
      </h2>
      <AppButton @click="editing = 'new'">
        ＋ 新增商品
      </AppButton>
    </div>

    <LoadingSpinner v-if="loading && !listings.length" />
    <EmptyState
      v-else-if="!listings.length"
      icon="🥐"
      title="還沒有商品"
      description="按「新增商品」上架第一份即期品吧！"
    />

    <ul
      v-else
      class="space-y-3"
    >
      <li
        v-for="l in listings"
        :key="l.id"
      >
        <AppCard>
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-2">
                <h3 class="font-bold text-stone-800">
                  {{ l.title }}
                </h3>
                <CategoryBadge :category="l.category" />
                <span
                  class="rounded-full px-2 py-0.5 text-xs font-medium"
                  :class="listingStatus(l).classes"
                >{{ listingStatus(l).label }}</span>
              </div>
              <p class="mt-1 text-sm text-stone-600">
                <span class="font-semibold text-brand-700">{{ formatPrice(l.discount_price) }}</span>
                <span class="ml-1 text-stone-400 line-through">{{ formatPrice(l.original_price) }}</span>
                ・每份約 {{ l.weight_kg }} 公斤
              </p>
              <p class="text-xs text-stone-500">
                取餐 {{ formatPickupWindow(l.pickup_start, l.pickup_end) }}
              </p>
            </div>

            <div
              class="flex items-center gap-1"
              role="group"
              :aria-label="`${l.title} 庫存調整`"
            >
              <button
                type="button"
                class="h-9 w-9 rounded-lg border border-stone-300 text-lg hover:bg-stone-100 disabled:opacity-40"
                :disabled="busyIds.has(l.id) || l.quantity <= 0"
                aria-label="減少庫存"
                @click="adjustStock(l, -1)"
              >
                −
              </button>
              <span class="min-w-[3.5rem] text-center text-sm font-semibold">剩 {{ l.quantity }} 份</span>
              <button
                type="button"
                class="h-9 w-9 rounded-lg border border-stone-300 text-lg hover:bg-stone-100 disabled:opacity-40"
                :disabled="busyIds.has(l.id)"
                aria-label="增加庫存"
                @click="adjustStock(l, 1)"
              >
                ＋
              </button>
            </div>
          </div>

          <div class="mt-3 flex flex-wrap gap-2">
            <AppButton
              size="sm"
              variant="secondary"
              :disabled="busyIds.has(l.id)"
              @click="startEdit(l)"
            >
              編輯
            </AppButton>
            <AppButton
              size="sm"
              variant="secondary"
              :disabled="busyIds.has(l.id)"
              @click="toggleActive(l)"
            >
              {{ l.is_active ? '下架' : '上架' }}
            </AppButton>
            <AppButton
              size="sm"
              variant="ghost"
              class="text-red-600"
              :disabled="busyIds.has(l.id)"
              @click="toDelete = l"
            >
              刪除
            </AppButton>
          </div>
        </AppCard>
      </li>
    </ul>

    <ConfirmDialog
      :open="Boolean(toDelete)"
      title="刪除商品"
      :message="toDelete ? `確定要刪除「${toDelete.title}」嗎？\n商品會被下架且無法再預訂（已有訂單的紀錄會保留）。` : ''"
      confirm-text="確定刪除"
      danger
      :loading="deleting"
      @confirm="doDelete"
      @cancel="toDelete = null"
    />
  </div>
</template>
