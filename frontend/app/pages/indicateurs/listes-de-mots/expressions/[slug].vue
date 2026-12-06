<script setup lang="ts">
// Page d'une expression (jalon 3, § 11) : fiche du registre, L1, comptes par législature, extraits classés par pages
// de 50 (adresse stable : ?classe=…&leg=…&orateur=…&page=…) ; graphique, tableau et filtres communs avec L7.
// Sénat (?chambre=senat, jalon 5) : mêmes blocs, comptes par année ; la fiche du registre est commune.
import { ancreRegistre, type Classe, type Comptes, type Contexte, type Extrait, type ParAnnee, type ParLegislature, type PremierEmploi } from '~/utils/listes'

interface Fiche extends Contexte, Comptes {
  expression: string; slug: string; par_legislature: ParLegislature[]; par_annee: ParAnnee[] | null
  premier_emploi: PremierEmploi; premier_emploi_gouvernement: PremierEmploi
  listes: { liste: string; code: string; adresse: string; intitule: string; variantes: string[]; motif: string; voie: string; inscription: string; retrospective: boolean; limites: string }[]
}
interface Page { total: number; page: number; par_page: number; comptes: Record<Classe, number>; occurrences: Extrait[] }

const route = useRoute()
const { senat, requete: parChambre, t, lien } = useChambre()
const slug = computed(() => String(route.params.slug))
// Filtres des extraits portés par l'adresse, comme sur la page L7 (relecture du porteur du 20/11/2026) : filtrage
// côté serveur, certaines expressions ayant plusieurs centaines d'extraits (pages de 50)
const { filtres, versExtraits, actifs } = useFiltresExtraits()
const page = computed(() => Math.max(1, Number.parseInt(String(route.query.page ?? '1'), 10) || 1))

const { data: f, error } = await useFetch<Fiche>(() => `/api/listes/expressions/${slug.value}`, {
  key: computed(() => `listes-expr-${slug.value}-${parChambre.value.chambre ?? 'an'}`), query: parChambre,
})
if (error.value?.statusCode === 404) throw createError({ statusCode: 404, statusMessage: 'Not Found', fatal: true })
exigerDonnees(error)
const requete = computed(() => {
  const { classe, leg, orateur, annee, categorie } = filtres.value
  return {
    ...(classe ? { classe } : {}), ...(leg ? { leg } : {}), ...(orateur ? { orateur } : {}),
    ...(annee ? { annee } : {}), ...(categorie ? { categorie } : {}), page: page.value, ...parChambre.value,
  }
})
const { data: p, error: e2 } = await useFetch<Page>(() => `/api/listes/expressions/${slug.value}/occurrences`, {
  key: computed(() => `listes-occ-${slug.value}-${JSON.stringify(requete.value)}`),
  query: requete,
})
exigerDonnees(e2)
const pages = computed(() => p.value ? Math.max(1, Math.ceil(p.value.total / p.value.par_page)) : 1)
const precedente = computed(() => page.value > 1 ? versExtraits(filtres.value, page.value - 1) : null)
const suivante = computed(() => page.value < pages.value ? versExtraits(filtres.value, page.value + 1) : null)
const variantes = computed(() => [...new Set((f.value?.listes ?? []).flatMap(l => l.variantes))])
const listePage = (l: Fiche['listes'][number]) => lien(`/indicateurs/listes-de-mots/${l.adresse}`)

useSeoMeta({
  title: () => `« ${f.value?.expression ?? ''} »${senat.value ? ' (Sénat)' : ''} — Listes de mots`,
  description: () => `Emplois de l'expression « ${f.value?.expression ?? ''} » dans les débats ${t.value.de} depuis 2017 : premier emploi, comptes par ${senat.value ? 'année' : 'législature'} et extraits classés.`,
})
</script>

<template>
  <div v-if="f">
    <FilAriane>
      <template v-for="(l, i) in f.listes" :key="l.liste"><template v-if="i"> · </template><NuxtLink :to="listePage(l)">{{ nomListe(l.code, l.intitule) }}</NuxtLink></template>
      › {{ f.expression }}
    </FilAriane>
    <EnTeteListe :titre="`«\u00a0${f.expression}\u00a0»`" :date="f.import">
      Depuis juin 2017, <strong>{{ f.emploi.toLocaleString('fr-FR') }}</strong> {{ pl(f.emploi, 'emploi') }}
      dans les débats en séance publique {{ t.de }}, dont {{ f.gouvernement }} par un membre du Gouvernement, et
      {{ f.mise_a_distance.toLocaleString('fr-FR') }} {{ pl(f.mise_a_distance, 'mise', 'mises') }} à distance.
      <template #avertissement>Classement automatisé, à vérifier&nbsp;: chaque extrait est classé par un modèle
      d'intelligence artificielle, qui donne sa justification sous l'extrait. <NuxtLink to="/methodologie/listes-de-mots">Méthode et limites</NuxtLink>.</template>
    </EnTeteListe>

    <div class="grille">
      <!-- Graphique sous L1, à gauche de la fiche du registre, plus haute que L1 seul (porteur, 21/11/2026) -->
      <div class="gauche">
      <section aria-labelledby="l1">
        <h2 id="l1">Trajectoire</h2>
        <dl>
          <dt>Premier emploi depuis juin 2017</dt><dd><PremierEmploi :p="f.premier_emploi" /></dd>
          <dt>Premier emploi par un membre du Gouvernement</dt><dd><PremierEmploi :p="f.premier_emploi_gouvernement" /></dd>
        </dl>
        <p class="source">Le corpus commence en juin 2017&nbsp;: avant le 1er janvier 2018, la date n'est pas donnée.</p>
      </section>
      <GraphiqueClasses :sujet="`«\u00a0${f.expression}\u00a0»`" :comptes="f" :par-legislature="f.par_legislature"
        :par-annee="f.par_annee"
        tableau="#par-legislature" methode="/methodologie#indicateur-premier-emploi" />
      </div>
      <section class="carte" aria-labelledby="fiche">
        <h2 id="fiche">Fiche du registre</h2>
        <dl class="fiche">
          <dt>{{ pl(f.listes.length, 'Liste', 'Listes') }}</dt>
          <dd v-for="l in f.listes" :key="l.liste"><NuxtLink :to="listePage(l)">{{ l.code === 'L6' ? `Famille «\u00a0${l.intitule}\u00a0»` : nomListe(l.code, l.intitule) }}</NuxtLink></dd>
          <template v-if="variantes.length"><dt>Variantes</dt><dd>{{ variantes.join(', ') }}</dd></template>
          <dt>Motif de recherche</dt><dd><code>{{ f.listes[0]!.motif }}</code></dd>
          <dt>Origine</dt><dd>{{ typo(f.listes[0]!.voie) }}</dd>
          <dt>Inscription</dt><dd>{{ dateFr(f.listes[0]!.inscription) }}<template v-if="f.listes[0]!.retrospective"> (rétrospective)</template><template v-else> (occurrences antérieures&nbsp;: rétrospective)</template></dd>
          <template v-if="f.listes[0]!.limites"><dt>Limites connues</dt><dd>{{ typo(listesEnMots(f.listes[0]!.limites)) }}</dd></template>
        </dl>
        <p class="source"><NuxtLink :to="lien('/indicateurs/listes-de-mots/registre', {}, `#${ancreRegistre(f.listes[0]!.liste, f.expression)}`)">Fiche au registre</NuxtLink></p>
      </section>
    </div>

    <TableauLegislatureListes :titre="`«\u00a0${f.expression}\u00a0» ${senat ? 'au Sénat, par année' : 'par législature'}`"
      :par-legislature="f.par_legislature" :par-annee="f.par_annee" :vers="versExtraits" />

    <h2 id="extraits">Extraits</h2>
    <FiltresExtraits v-if="p" :filtres="filtres" :actifs="actifs" :comptes="p.comptes" :vers="versExtraits" />
    <p v-if="p" class="source">{{ p.total.toLocaleString('fr-FR') }} {{ pl(p.total, 'extrait') }}, du plus ancien au plus
      récent<template v-if="pages > 1">&nbsp;; page {{ page }} sur {{ pages }}</template>.</p>
    <ExtraitListe v-for="o in p?.occurrences ?? []" :key="o.uid" :o="o" />
    <nav v-if="pages > 1" class="pagination" aria-label="Pages des extraits">
      <NuxtLink v-if="precedente" :to="precedente">‹ page précédente</NuxtLink>
      <span>page {{ page }} sur {{ pages }}</span>
      <NuxtLink v-if="suivante" :to="suivante">page suivante ›</NuxtLink>
    </nav>
    <PiedListes :contexte="f" />
  </div>
</template>

<style scoped>
dt { font-weight: 600; margin-top: .5rem; }
dd { margin-left: 0; }
.carte h2 { margin-top: 0; }
/* La fiche garde sa hauteur naturelle : la colonne de gauche (L1 et graphique) fixe la hauteur de la ligne */
.grille { align-items: start; }
.gauche { min-width: 0; }
.fiche dd { overflow-wrap: anywhere; }
code { font-size: .85rem; }
.pagination { display: flex; gap: 1.5rem; flex-wrap: wrap; margin: 1rem 0; }
</style>
