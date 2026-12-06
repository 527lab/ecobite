<script setup>
import { computed, reactive, ref } from 'vue'
import AppButton from '../AppButton.vue'
import { CATEGORY_META } from '../../utils/categories.js'
import {
  BLINDBOX_HINT, emptyListingForm, listingToForm, validateListingForm,
} from './merchantUtils.js'

const props = defineProps({
  listing: { type: Object, default: null }, // 有值為編輯模式
  saving: { type: Boolean, default: false },
})
const emit = defineEmits(['submit', 'cancel'])

const form = reactive(props.listing ? listingToForm(props.listing) : emptyListingForm())
const errors = ref({})
const isEdit = computed(() => Boolean(props.listing))

function onSubmit() {
  const res = validateListingForm(form)
  errors.value = res.errors
  if (res.payload) emit('submit', res.payload)
}

const input =
  'mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none'
</script>

<template>
  <form
    class="space-y-3"
    novalidate
    @submit.prevent="onSubmit"
  >
    <h3 class="text-lg font-bold text-stone-800">
      {{ isEdit ? '編輯商品' : '新增商品' }}
    </h3>

    <label class="block text-sm font-medium text-stone-700">
      品名
      <input
        v-model="form.title"
        :class="input"
        maxlength="60"
        placeholder="例如：當日鮮奶吐司"
      >
      <span
        v-if="errors.title"
        class="text-xs text-red-600"
      >{{ errors.title }}</span>
    </label>

    <label class="block text-sm font-medium text-stone-700">
      說明（選填）
      <textarea
        v-model="form.description"
        :class="input"
        rows="2"
        maxlength="300"
        placeholder="內容物、過敏原提醒等"
      />
    </label>

    <label class="block text-sm font-medium text-stone-700">
      類別
      <select
        v-model="form.category"
        :class="input"
      >
        <option
          v-for="(meta, key) in CATEGORY_META"
          :key="key"
          :value="key"
        >
          {{ meta.label }}
        </option>
      </select>
      <span
        v-if="errors.category"
        class="text-xs text-red-600"
      >{{ errors.category }}</span>
    </label>
    <p
      v-if="form.category === 'blindbox'"
      class="rounded-lg bg-violet-50 px-3 py-2 text-xs text-violet-800"
    >
      {{ BLINDBOX_HINT }}
    </p>

    <div class="grid grid-cols-2 gap-3">
      <label class="block text-sm font-medium text-stone-700">
        原價（NT$）
        <input
          v-model="form.original_price"
          :class="input"
          type="number"
          inputmode="numeric"
          min="1"
          step="1"
        >
        <span
          v-if="errors.original_price"
          class="text-xs text-red-600"
        >{{ errors.original_price }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        折扣價（NT$）
        <input
          v-model="form.discount_price"
          :class="input"
          type="number"
          inputmode="numeric"
          min="1"
          step="1"
        >
        <span
          v-if="errors.discount_price"
          class="text-xs text-red-600"
        >{{ errors.discount_price }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        數量（份）
        <input
          v-model="form.quantity"
          :class="input"
          type="number"
          inputmode="numeric"
          min="0"
          step="1"
        >
        <span
          v-if="errors.quantity"
          class="text-xs text-red-600"
        >{{ errors.quantity }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        每份預估重量（公斤）
        <input
          v-model="form.weight_kg"
          :class="input"
          type="number"
          inputmode="decimal"
          min="0.01"
          step="0.01"
        >
        <span
          v-if="errors.weight_kg"
          class="text-xs text-red-600"
        >{{ errors.weight_kg }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        取餐開始
        <input
          v-model="form.pickup_start"
          :class="input"
          type="datetime-local"
        >
        <span
          v-if="errors.pickup_start"
          class="text-xs text-red-600"
        >{{ errors.pickup_start }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        取餐結束
        <input
          v-model="form.pickup_end"
          :class="input"
          type="datetime-local"
        >
        <span
          v-if="errors.pickup_end"
          class="text-xs text-red-600"
        >{{ errors.pickup_end }}</span>
      </label>
    </div>

    <div class="flex justify-end gap-2 pt-2">
      <AppButton
        variant="ghost"
        @click="emit('cancel')"
      >
        取消
      </AppButton>
      <AppButton
        type="submit"
        :loading="saving"
      >
        {{ isEdit ? '儲存變更' : '新增商品' }}
      </AppButton>
    </div>
  </form>
</template>
