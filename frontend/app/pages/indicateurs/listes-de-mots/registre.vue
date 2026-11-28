<script setup lang="ts">
// Registre public des listes de mots (définitions du jalon 3, § 8) : une fiche par expression, jamais effacée ;
// source : docs/jalon3/registre.json, lu par l'API avec le nombre d'emplois des expressions actives.
import { ancreRegistre, idDepuisAncre, nomGroupeRegistre, type Contexte } from '~/utils/listes'

interface Fiche {
  liste: string; expression: string; slug: string | null; variantes: string[]; motif: string; voie: string
  inscription: string; retrospective: boolean; statut: 'active' | 'retiree' | 'hors_liste' | 'en_attente'
  date_retrait: string | null; raison_retrait: string; limites: string; emplois: number | null
  entree: string | null // liste d'attente : jour du premier emploi, qui fait entrer le mot dans sa liste
  emplois_senat?: number | null // jalon 5 : emplois au Sénat, donnés à part, jamais additionnés
}
const emplois = (n: number) => n ? `${n.toLocaleString('fr-FR')} ${pl(n, 'emploi')}` : 'aucun emploi'
interface Entree { date: string; type: 'inscription' | 'retrait' | 'entree' | 'autre'; liste: string; texte: string; expressions: string[] }
type Registre = Contexte & { titre: string; regles: string[]; ouverture: string | null; fiches: Fiche[]; historique: Entree[] }
const { data, error } = await useFetch<Registre>('/api/listes/registre', { key: 'listes-registre' })
exigerDonnees(error)

const ORDRE = ['I7', 'I8a', 'I8b', 'I9', 'famille', 'hors liste']
const nomGroupe = nomGroupeRegistre
const rangListe = (l: string) => ORDRE.findIndex(o => l.startsWith(o))
// Historique daté (épreuve D1, décision du porteur du 21/11/2026) : le dépôt étant privé, c'est ce qui permet de
// vérifier qu'une expression est désignée avant d'être comptée. Dans une journée, listes dans l'ordre de la page.
const RANG_ENTREE = { autre: 0, retrait: 1, entree: 2, inscription: 3 }
const historique = computed(() => [...(data.value?.historique ?? [])].sort((a, b) =>
  b.date.localeCompare(a.date) || RANG_ENTREE[a.type] - RANG_ENTREE[b.type] || rangListe(a.liste) - rangListe(b.liste)))
const LIBELLES_ENTREE = { inscription: 'Inscription', retrait: 'Retrait', entree: 'Entrée dans la liste', autre: 'Changement' }
const groupes = computed(() => {
  const par = new Map<string, Fiche[]>()
  for (const f of data.value?.fiches ?? []) par.set(f.liste, [...(par.get(f.liste) ?? []), f])
  return [...par.entries()].sort((a, b) => rangListe(a[0]) - rangListe(b[0]) || a[0].localeCompare(b[0]))
})
// Limites communes à toutes les fiches d'une liste : données une fois sous son titre, chaque fiche ne gardant que
// les siennes (relecture du porteur du 21/11/2026 : page trop longue, surtout sur téléphone). Découpage par phrases.
const phrases = (t: string) => t.split(/(?<=\.)\s+/).filter(Boolean)
function communes(fiches: Fiche[]): string[] {
  const [premiere, ...autres] = fiches.map(f => phrases(f.limites))
  return (premiere ?? []).filter(p => autres.every(a => a.includes(p)))
}
const limitesCommunes = computed(() => new Map(groupes.value.map(([l, f]) => [l, communes(f)])))
const propres = (l: string, f: Fiche) => phrases(f.limites).filter(p => !limitesCommunes.value.get(l)?.includes(p)).join(' ')
const compte = (s: Fiche['statut']) => (data.value?.fiches ?? []).filter(f => f.statut === s).length
const ancre = (l: string) => ancreRegistre(l)
const STATUTS = { active: 'active', retiree: 'retirée', hors_liste: 'hors liste', en_attente: 'en attente' }

// Fiches repliées (audit des pages Débats, réponse 6 du porteur du 27/11/2026) : la fiche visée par une ancre s'ouvre
// seule (lien depuis la page d'une expression, sommaire) ; tout est déplié à l'impression
const route = useRoute()
function ouvrir(hash: string) {
  const id = idDepuisAncre(hash)
  const el = id ? document.getElementById(id) : null
  if (el instanceof HTMLDetailsElement) {
    el.open = true
    requestAnimationFrame(() => el.scrollIntoView({ block: 'start' }))
  }
}
function toutDeplier(ouvert: boolean) {
  for (const d of document.querySelectorAll<HTMLDetailsElement>('details.fiche')) d.open = ouvert
}
const imprimer = () => toutDeplier(true)
onMounted(() => {
  ouvrir(route.hash)
  window.addEventListener('beforeprint', imprimer)
})
onBeforeUnmount(() => window.removeEventListener('beforeprint', imprimer))
watch(() => route.hash, h => ouvrir(h))

useSeoMeta({
  title: 'Registre des listes de mots',
  description: "Registre public des expressions comptées dans les débats de l'Assemblée nationale et du Sénat : listes, variantes, motif de recherche, origine, date d'inscription, statut et limites connues. Aucune fiche n'est effacée.",
})
</script>

<template>
  <div v-if="data">
    <FilAriane page="Registre" />
    <h1>Registre des listes de mots</h1>
    <p class="chapo">Chaque expression comptée a une fiche&nbsp;: sa liste, ses variantes, le motif exact de recherche,
      son origine, sa date d'inscription, son statut et ses limites connues. {{ data.fiches.length }} fiches&nbsp;:
      {{ compte('active') }} actives, {{ compte('retiree') }} retirées, {{ compte('hors_liste') }} hors liste<template
        v-if="compte('en_attente')">, {{ compte('en_attente') }} en attente</template>.</p>
    <p>Un mot jamais employé en séance peut attendre dans la <strong>liste d'attente</strong>, avec la liste où il
      entrera&nbsp;: il y entre à son premier emploi, à la date de cette séance. Vous pouvez
      <NuxtLink to="/indicateurs/listes-de-mots/proposer">proposer un mot</NuxtLink>.</p>
    <p><a href="/api/listes/registre/fichier" download>Télécharger le registre</a> (JSON&nbsp;: fiches, règles et
      historique) · <NuxtLink to="#historique">Historique des changements</NuxtLink></p>
    <p v-if="data.ouverture">Registre ouvert le {{ dateFr(data.ouverture) }}.</p>
    <p v-else class="avertissement" role="note">Le registre n'est pas encore ouvert&nbsp;: il le sera à la mise en ligne de
      cette partie du site. Toutes les expressions actuelles sont donc des rétrospectives.</p>

    <details class="carte bloc-replie">
      <summary>Règles communes</summary>
      <ul><li v-for="r in data.regles" :key="r">{{ typo(r) }}</li></ul>
    </details>

    <!-- Sommaire groupé par liste, fiches repliées (audit des pages Débats, réponse 6 du porteur du 27/11/2026) -->
    <nav aria-labelledby="sommaire" class="sommaire">
      <h2 id="sommaire">Sommaire</h2>
      <p class="invite">Chaque fiche est repliée&nbsp;: cliquez sur une expression pour l'ouvrir.</p>
      <p class="source"><button type="button" class="bouton-lien" @click="toutDeplier(true)">Tout déplier</button> ·
        <button type="button" class="bouton-lien" @click="toutDeplier(false)">Tout replier</button></p>
      <ul>
        <li v-for="[l, fiches] in groupes" :key="l"><NuxtLink :to="`#${ancre(l)}`"><strong>{{ nomGroupe(l) }}</strong></NuxtLink>&nbsp;:
          <template v-for="(f, i) in fiches" :key="f.expression"><template v-if="i"> · </template><NuxtLink
            :to="`#${ancreRegistre(l, f.expression)}`">{{ f.expression }}</NuxtLink></template></li>
      </ul>
    </nav>

    <section v-for="[l, fiches] in groupes" :key="l" :aria-labelledby="ancre(l)">
      <h2 :id="ancre(l)">{{ nomGroupe(l) }}</h2>
      <p v-if="limitesCommunes.get(l)?.length" class="communes"><strong>Limites connues, pour toutes les expressions de
        la liste&nbsp;:</strong> {{ typo(listesEnMots(limitesCommunes.get(l)!.join(' '))) }}</p>
      <details v-for="f in fiches" :id="ancreRegistre(l, f.expression)" :key="f.expression" class="fiche">
        <summary><h3>
          <NuxtLink v-if="f.slug" :to="`/indicateurs/listes-de-mots/expressions/${f.slug}`">{{ f.expression }}</NuxtLink>
          <template v-else>{{ f.expression }}</template>
          <span class="mention-loi">{{ STATUTS[f.statut] }}</span>
          <span v-if="f.emplois !== null" class="source"> — {{ emplois(f.emplois) }} à l'Assemblée<template
            v-if="f.emplois_senat != null">, {{ emplois(f.emplois_senat) }} au Sénat</template></span>
        </h3></summary>
        <dl>
          <template v-if="f.variantes.length"><dt>Variantes</dt><dd>{{ f.variantes.join(', ') }}</dd></template>
          <dt>Motif</dt><dd><code>{{ f.motif }}</code></dd>
          <dt>Origine</dt><dd>{{ typo(f.voie) }}</dd>
          <dt>Inscription</dt><dd>{{ dateFr(f.inscription) }}<template v-if="f.retrospective"> (rétrospective)</template><template v-else> (occurrences antérieures&nbsp;: rétrospective)</template></dd>
          <template v-if="f.statut === 'en_attente'"><dt>Liste d'attente</dt><dd>jamais employé&nbsp;; entrera dans la liste à son premier emploi</dd></template>
          <template v-if="f.entree"><dt>Entrée dans la liste</dt><dd>{{ dateFr(f.entree) }} (premier emploi, liste d'attente)</dd></template>
          <template v-if="f.date_retrait"><dt>Retrait</dt><dd>{{ dateFr(f.date_retrait) }}&nbsp;: {{ typo(f.raison_retrait) }}</dd></template>
          <template v-if="propres(l, f)"><dt>Limites connues</dt><dd>{{ typo(listesEnMots(propres(l, f))) }}</dd></template>
        </dl>
      </details>
    </section>
    <details id="historique" class="bloc-replie historique">
      <summary><h2>Historique des changements ({{ historique.length }})</h2></summary>
    <p>Chaque inscription, retrait ou autre changement du registre, avec sa date, du plus récent au plus ancien.</p>
    <TableauDefilant libelle="Historique du registre">
      <caption>Historique du registre des listes de mots</caption>
      <thead><tr><th>Date</th><th>Changement</th><th>Liste</th><th>Expressions et raison</th></tr></thead>
      <tbody>
        <tr v-for="(e, i) in historique" :key="i">
          <td class="date">{{ dateCourte(e.date) }}</td><td>{{ LIBELLES_ENTREE[e.type] }}</td>
          <td>{{ e.liste ? nomGroupe(e.liste) : '—' }}</td>
          <td><template v-if="e.expressions.length">{{ e.expressions.join(', ') }}<template v-if="e.texte">&nbsp;; </template></template>{{ typo(e.texte) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    </details>
    <PiedListes :contexte="data" />
  </div>
</template>

<style scoped>
.sommaire { margin: 1.5rem 0; max-width: 60rem; }
.sommaire ul { list-style: none; padding: 0; margin: .5rem 0 0; }
.sommaire li { margin: .5rem 0; line-height: 1.6; }
.bouton-lien { background: none; border: 0; padding: 0; color: var(--accent); text-decoration: underline; cursor: pointer; font: inherit; }
.bloc-replie { margin: 1rem 0; max-width: 50rem; }
.bloc-replie summary { font-weight: 600; cursor: pointer; }
.historique { max-width: none; }
.historique summary h2 { display: inline; }
.bloc-replie[open] summary { margin-bottom: .5rem; }
.fiche summary { cursor: pointer; list-style-position: outside; margin-left: 1rem; }
.fiche summary h3 { display: inline; }
.fiche summary .source { font-weight: normal; }
.fiche[open] summary { margin-bottom: .4rem; }
.communes { max-width: 50rem; }
.fiche { border-top: 1px solid var(--bordure); padding: .6rem 0; max-width: 50rem; }
.fiche h3 { margin: 0 0 .3rem; font-size: 1.05rem; }
dl { display: grid; grid-template-columns: minmax(7rem, auto) 1fr; gap: .2rem 1rem; margin: 0; font-size: .95rem; }
dt { color: var(--encre-douce); }
dd { margin: 0; overflow-wrap: anywhere; }
code { font-size: .85rem; }
</style>
