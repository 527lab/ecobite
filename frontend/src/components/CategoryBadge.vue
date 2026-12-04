<script setup>
import { computed } from 'vue'
import { categoryMeta } from '../utils/categories.js'

const props = defineProps({
  category: { type: String, required: true },
})

const meta = computed(() => categoryMeta(props.category))
</script>

<template>
  <span
    class="inline-block rounded-full px-2.5 py-0.5 text-xs font-medium"
    :class="meta.classes"
  >
    {{ meta.label }}
  </span>
</template>
