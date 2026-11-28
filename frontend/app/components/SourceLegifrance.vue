<script setup lang="ts">
// Mention de source d'un fait tiré de l'API Légifrance (rattachement probable), exigée par les conditions
// d'utilisation de l'API (art. IX, Licence ouverte 2.0) : source, date de consultation, lien vers l'article.
defineProps<{ sources?: { url: string; consulte_le: string }[] }>()
</script>

<template>
  <span v-if="sources?.length" class="source"><br>Source&nbsp;: Légifrance (DILA), via l'API Légifrance, consulté le
    {{ dateCourte(sources[0]!.consulte_le) }}<template v-for="(s, i) in sources" :key="s.url"> —
      <a :href="s.url" rel="external">article{{ sources.length > 1 ? ` ${i + 1}` : '' }}</a></template></span>
</template>
