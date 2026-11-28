<script setup lang="ts">
// Bouton de bascule entre le mode clair et le mode sombre (en haut à droite de l'en-tête).
const { theme, basculer } = useTheme()
const libelle = computed(() =>
  theme.value === 'sombre' ? 'Passer en mode clair' : theme.value === 'clair' ? 'Passer en mode sombre' : 'Changer de thème')
</script>

<template>
  <button type="button" class="bouton-theme" :aria-label="libelle" :title="libelle" @click="basculer">
    <!-- Soleil en mode sombre (vers le clair), lune en mode clair (vers le sombre) -->
    <svg v-if="theme === 'sombre'" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
      <circle cx="12" cy="12" r="4.5" fill="none" stroke="currentColor" stroke-width="1.8" />
      <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"
        stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
    </svg>
    <svg v-else viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
      <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" fill="none" stroke="currentColor" stroke-width="1.8"
        stroke-linejoin="round" />
    </svg>
  </button>
</template>

<style scoped>
.bouton-theme { display: inline-flex; align-items: center; justify-content: center; width: 2.75rem; height: 2.75rem;
  border: 1px solid var(--bordure); border-radius: .4rem; background: var(--fond); color: var(--encre); cursor: pointer; }
.bouton-theme:hover { background: var(--fond-doux); }
</style>
