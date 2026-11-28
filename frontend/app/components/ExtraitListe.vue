<script setup lang="ts">
// Un extrait du compte rendu (jalon 3) : orateur, expression repérée, classement automatisé et sa justification,
// correction de relecture éventuelle, lien vers le compte rendu de la séance.
// Affichage seul (revue UX du 19/11/2026) : « … » aux coupures en plein mot, espace rétablie entre deux paragraphes
// collés (« essentiel.Or ») ; le texte stocké et les positions de l'expression ne changent pas.
import { NOMS_CLASSES, decouperExtrait, listesEnMots, motifLisible, type Extrait } from '~/utils/listes'

// `reaction` : position de la note de réaction lue (page des extraits de la réception en séance, D4)
const props = defineProps<{ o: Extrait; reaction?: [number, number] | null }>()
const parties = computed(() => decouperExtrait(props.o, props.reaction))
</script>

<template>
  <article class="extrait">
    <p class="entete">
      <time :datetime="o.jour">{{ dateFr(o.jour) }}</time> · <NomOrateur :o="o" />
      <span v-if="o.interruption" class="mention-loi">interruption</span>
    </p>
    <blockquote>{{ parties.avant }}<mark>{{ parties.mot }}</mark>{{ parties.apres }}<span v-if="parties.reaction" class="reaction" title="Note de réaction lue">{{ parties.reaction }}</span>{{ parties.suite }}</blockquote>
    <div class="classement">
      <p>
        <span class="classe" :class="`classe-${o.classe}`">{{ NOMS_CLASSES[o.classe] }}</span>
        <!-- Étiquette neutre (porteur, 21/11/2026, revient sur la mention « (IA) » du même jour) : la relecture est
          souvent faite par l'IA, mais pas toujours (porteur, propositions de lecteurs) ; le motif suit -->
        <span v-if="o.corrige" class="corrige" title="Classe modifiée après relecture de l'extrait ; le motif suit">corrigé à la relecture</span>
      </p>
      <template v-if="o.corrige">
        <p class="source" data-texte-cite>{{ typo(motifLisible(o.motif_correction)) }}.</p>
        <details>
          <summary class="source">Justification du modèle, avant correction</summary>
          <p class="source" data-texte-cite>{{ typo(listesEnMots(o.justification)) }}</p>
        </details>
      </template>
      <p v-else class="source" data-texte-cite>{{ typo(listesEnMots(o.justification)) }}</p>
    </div>
    <p class="source lien"><a :href="o.url" rel="external">Compte rendu de la séance</a> ({{ o.chambre === 'senat' ? 'Sénat' : 'Assemblée nationale' }})</p>
  </article>
</template>

<style scoped>
.extrait { border-top: 1px solid var(--bordure); padding: .8rem 0; max-width: 50rem; }
.entete { margin: 0 0 .3rem; font-size: .95rem; color: var(--encre-douce); }
blockquote { margin: 0; padding-left: .8rem; border-left: 3px solid var(--bordure); }
.reaction { font-style: italic; text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: .2em; }
mark { background: var(--accent-clair); color: var(--encre); font-weight: 600; padding: 0 .1rem; }
.classement { margin: .5rem 0 .2rem; }
.classement p { margin: 0 0 .2rem; }
.classe, .corrige { display: inline-block; font-size: .85rem; padding: 0 .4rem; border: 1px solid var(--bordure); border-radius: .4rem; }
.classe-emploi { border-color: var(--accent); color: var(--accent); font-weight: 600; }
.corrige { margin-left: .4rem; border-color: var(--alerte); color: var(--alerte); background: var(--fond-alerte); }
details { margin: .1rem 0 .2rem; }
summary { cursor: pointer; }
.source { margin: 0; }
.lien { margin-top: .3rem; }
</style>
