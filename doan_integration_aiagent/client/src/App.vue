<template>
  <TooltipProvider>
    <router-view />
  </TooltipProvider>
  <Toaster position="top-right" rich-colors close-button theme="light" />
</template>

<script setup lang="ts">
import { Toaster } from 'vue-sonner';
import { TooltipProvider } from '@/components/ui/tooltip';
import { onBeforeUnmount, onMounted } from 'vue';

// Reka's scroll lock can write to body on nextTick after its portal unmounts.
// Wait for Vue to finish moving nested portals before checking ownership.
let bodyObserver: MutationObserver
let portalObserver: MutationObserver
let frame = 0

function checkInteractionLock() {
  if (document.body.style.pointerEvents !== 'none') {
    portalObserver.disconnect()
    return
  }
  portalObserver.observe(document.body, { childList: true, subtree: true })
  if (frame) return
  frame = requestAnimationFrame(() => {
    frame = 0
    if (document.body.style.pointerEvents !== 'none') return
    if (document.querySelector('[data-dismissable-layer], [data-slot="dialog-overlay"], [data-slot="sheet-overlay"]')) return
    document.body.style.removeProperty('pointer-events')
    if (document.body.style.overflow === 'hidden') document.body.style.removeProperty('overflow')
    portalObserver.disconnect()
  })
}

onMounted(() => {
  portalObserver = new MutationObserver(checkInteractionLock)
  bodyObserver = new MutationObserver(checkInteractionLock)
  bodyObserver.observe(document.body, { attributes: true, attributeFilter: ['style'] })
  checkInteractionLock()
})

onBeforeUnmount(() => {
  bodyObserver?.disconnect()
  portalObserver?.disconnect()
  cancelAnimationFrame(frame)
})
</script>

<style>
/* Global styles will be added in Phase 7 */
</style>
