<script setup lang="ts">
// Encadré « Dernières données » de l'accueil (décisions du porteur du 15/12/2026) : la dernière donnée de chaque
// série, avec la date de l'événement, le lien vers sa page et vers le tableau (ou l'extrait) qui la contient. Pas de
// lien vers les sources depuis l'accueil : on ne quitte pas le site d'emblée (porteur, 15/12/2026). Mot des débats : le mot, la chambre et la
// date, sans orateur ni groupe ni citation (neutralité). Si l'API ne répond pas, l'encadré ne s'affiche pas :
// l'accueil reste lisible.
import type { PageFigee } from '#shared/utils/sourcesFigees'

export interface DerniereDonnee { serie: string; libelle: string; date: string; texte: string; lien: string; tableau: string; source: string | null }

const { data } = await useFetch<DerniereDonnee[]>('/api/dernieres-donnees', { key: 'dernieres-donnees' })
// « connu au … » : la source peut avoir oublié des faits plus récents quand son fichier est figé (24/12/2026)
const { data: figees } = await useSourcesFigees()
const PAGE_SERIE: Record<string, PageFigee> = { '49-3': '49-3', motion: 'motions-de-censure' }
const arret = (serie: string) => (PAGE_SERIE[serie] ? arretSource(figees.value, [PAGE_SERIE[serie]]) : null)
const lignes = computed(() => data.value ?? [])
</script>

<template>
  <section v-if="lignes.length" class="dernieres" aria-labelledby="dernieres-titre">
    <h2 id="dernieres-titre">Dernières données</h2>
    <p class="note">Le dernier événement de chaque série, à la date où il a eu lieu. Données mises à jour chaque nuit.</p>
    <ul>
      <li v-for="l in lignes" :key="l.serie">
        <NuxtLink :to="l.lien" class="libelle">{{ l.libelle }}</NuxtLink><template v-if="arret(l.serie)"> (données au {{ dateFr(arret(l.serie)!.date) }})</template>&nbsp;:
        <time :datetime="l.date">{{ dateFr(l.date) }}</time>
        — {{ typo(l.texte) }}<span v-if="l.serie.startsWith('mot-')" class="ia"> (passage classé par une intelligence
          artificielle, à vérifier)</span>.
        <NuxtLink :to="l.tableau" class="vers">{{ l.serie.startsWith('mot-') ? 'Voir l\'extrait' : 'Voir dans le tableau' }}</NuxtLink>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.dernieres { margin-top: 1.5rem; background: var(--accent-clair); border: 1px solid var(--bordure); border-radius: .4rem; padding: .8rem 1rem; }
.dernieres h2 { margin: 0 0 .2rem; font-size: 1.15rem; }
.note { color: var(--encre-douce); margin: 0 0 .5rem; font-size: .95rem; }
ul { margin: 0; padding-left: 1.1rem; }
li { margin: .35rem 0; }
.libelle { font-weight: 600; }
.ia { color: var(--encre-douce); font-style: italic; }
.vers { font-size: .9rem; margin-left: .2rem; }
</style>
