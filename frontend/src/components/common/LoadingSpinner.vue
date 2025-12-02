<template>
  <div class="flex items-center justify-center" :class="containerClass">
    <div
      class="border-4 border-gray-200 border-t-primary-600 rounded-full animate-spin"
      :style="{ width: `${size}px`, height: `${size}px` }"
    ></div>
    <span v-if="text" class="ml-3 text-gray-600">{{ text }}</span>
  </div>
</template>

<script setup lang="ts">
interface Props {
  size?: number
  text?: string
  containerClass?: string
}

withDefaults(defineProps<Props>(), {
  size: 40,
  text: '',
  containerClass: 'p-8',
})
</script>
