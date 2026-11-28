<script setup lang="ts">
// Pictogrammes de l'observatoire : traits monochromes (couleur du texte courant), décoratifs.
defineProps<{ nom: 'engagement' | 'motion' | 'controle' | 'droits' | 'composition' | 'mots'; taille?: number }>()
</script>

<template>
  <svg :width="taille ?? 40" :height="taille ?? 40" viewBox="0 0 40 40" fill="none" stroke="currentColor"
    stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="pictogramme">
    <!-- 49.3 : texte « adopté » sans vote, tampon apposé sur le document -->
    <template v-if="nom === 'engagement'">
      <path d="M10 5h14l7 7v23H10z" /><path d="M24 5v7h7" /><path d="M14 16h10M14 21h13M14 26h6" />
      <circle cx="27" cy="29" r="5.5" /><path d="m24.5 29 1.8 1.8 3.4-3.6" />
    </template>
    <!-- Motion de censure : bulletin glissé dans l'urne -->
    <template v-else-if="nom === 'motion'">
      <path d="M7 19h26v15H7z" /><path d="M14 19v-3M26 19v-3" /><path d="M15 16V5h10v11" />
      <path d="M18 9h4M18 12h4" /><path d="M7 25h26" />
    </template>
    <!-- Contrôle de constitutionnalité : balance -->
    <template v-else-if="nom === 'controle'">
      <path d="M20 6v27M13 34h14" /><path d="M9 11h22" /><circle cx="20" cy="8" r="2" />
      <path d="m9 11-5 10h10zM31 11l-5 10h10z" /><path d="M4 21a5 3 0 0 0 10 0M26 21a5 3 0 0 0 10 0" />
    </template>
    <!-- Droits et libertés : texte de déclaration en rouleau -->
    <template v-else-if="nom === 'droits'">
      <path d="M11 6h18a3 3 0 0 1 0 6H11" /><path d="M11 6a3 3 0 0 0 0 6v19a3 3 0 0 0 3 3h18" />
      <path d="M29 12v19a3 3 0 0 0 3 3" /><path d="M16 18h9M16 23h9M16 28h6" />
    </template>
    <!-- Listes de mots : bulle de parole examinée à la loupe -->
    <template v-else-if="nom === 'mots'">
      <path d="M5 7h22v15H14l-6 5v-5H5z" /><path d="M10 12h12M10 17h7" />
      <circle cx="27" cy="27" r="5.5" /><path d="m31 31 5 5" />
    </template>
    <!-- Composition : hémicycle de sièges -->
    <template v-else>
      <path d="M5 31a15 15 0 0 1 30 0" stroke-dasharray="3 3.4" />
      <path d="M11 31a9 9 0 0 1 18 0" stroke-dasharray="3 3.4" />
      <path d="M17 31a3 3 0 0 1 6 0" /><path d="M3 34h34" />
    </template>
  </svg>
</template>
