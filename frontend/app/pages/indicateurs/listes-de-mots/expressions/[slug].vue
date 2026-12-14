<script setup lang="ts">
// Page d'une expression (jalon 3, § 11) : fiche du registre, L1, comptes par législature, extraits classés par pages
// de 50 (adresse stable : ?classe=…&leg=…&orateur=…&page=…) ; graphique, tableau et filtres communs avec L7.
// Sénat (?chambre=senat, jalon 5) : mêmes blocs, comptes par année ; la fiche du registre est commune.
import type { AnneeFrise, RepereFrise } from '~/components/FriseExpression.vue'
import { ancreRegistre, type Classe, type Comptes, type Contexte, type Extrait, type ParAnnee, type ParLegislature, type PremierEmploi } from '~/utils/listes'

interface Fiche extends Contexte, Comptes {
  expression: string; slug: string; par_legislature: ParLegislature[]; par_annee: ParAnnee[] | null
  premier_emploi: PremierEmploi; premier_emploi_gouvernement: PremierEmploi
  listes: { liste: string; code: string; adresse: string; intitule: string; variantes: string[]; motif: string; voie: string; inscription: string; retrospective: boolean; limites: string }[]
}
interface Frise {
  annees: AnneeFrise[]; premier_emploi_assemblee: PremierEmploi; premier_emploi_senat: PremierEmploi
  premier_emploi_gouvernement_assemblee: PremierEmploi; premier_emploi_gouvernement_senat: PremierEmploi; titres_jo: number
  premier_titre_jo: { date_publication: string; titre: string; url: string; nature: string } | null
}
interface Page { total: number; page: number; par_page: number; comptes: Record<Classe, number>; occurrences: Extrait[] }

const route = useRoute()
const { senat, requete: parChambre, t, lien } = useChambre()
// Slug de l'API (minuscules, chiffres, tirets) : toute autre adresse est une 404, jamais un appel détourné de l'API
// (« ..%2F..%2Fsante » appelait /api/sante : audit du 13/12/2026, S3)
definePageMeta({ validate: route => /^[a-z0-9-]{1,100}$/.test(String(route.params.slug)) })
const slug = computed(() => String(route.params.slug))
// Filtres des extraits portés par l'adresse, comme sur la page L7 (relecture du porteur du 20/11/2026) : filtrage
// côté serveur, certaines expressions ayant plusieurs centaines d'extraits (pages de 50)
const { filtres, versExtraits, actifs } = useFiltresExtraits()
const page = computed(() => Math.max(1, Number.parseInt(String(route.query.page ?? '1'), 10) || 1))

const { data: f, error } = await useFetch<Fiche>(() => `/api/listes/expressions/${encodeURIComponent(slug.value)}`, {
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
const { data: p, error: e2 } = await useFetch<Page>(() => `/api/listes/expressions/${encodeURIComponent(slug.value)}/occurrences`, {
  key: computed(() => `listes-occ-${slug.value}-${JSON.stringify(requete.value)}`),
  query: requete,
})
exigerDonnees(e2)
// Frise (06/12/2026) : les deux chambres côte à côte et les repères, quelle que soit la vue choisie
const { data: frise } = await useFetch<Frise>(() => `/api/listes/expressions/${encodeURIComponent(slug.value)}/frise`, {
  key: computed(() => `listes-frise-${slug.value}`),
})
const reperesFrise = computed(() => {
  const x = frise.value
  if (!x) return []
  const r: RepereFrise[] = []
  const date = (p: PremierEmploi, court: string, libelle: string, numero: number) => {
    if (p && p.date_donnee) r.push({ jour: String(p.jour), court, libelle, numero })
  }
  date(x.premier_emploi_assemblee, 'Assemblée', "premier emploi relevé à l'Assemblée", 1)
  date(x.premier_emploi_senat, 'Sénat', 'premier emploi relevé au Sénat', 2)
  // Le Gouvernement s'exprime dans les deux chambres : un repère par chambre (porteur, 06/12/2026)
  date(x.premier_emploi_gouvernement_assemblee, 'Gouvernement (Assemblée)', "premier emploi par un membre du Gouvernement à l'Assemblée", 3)
  date(x.premier_emploi_gouvernement_senat, 'Gouvernement (Sénat)', 'premier emploi par un membre du Gouvernement au Sénat', 4)
  const jo = x.premier_titre_jo
  if (jo && jo.date_publication >= `${x.annees[0]?.annee ?? 2010}-01-01`)
    r.push({ jour: jo.date_publication, court: 'Journal officiel', libelle: 'premier titre au Journal officiel', numero: 5 })
  return r
})
const debutFrise = computed(() => frise.value?.annees[0]?.annee ?? 2010)
const finFrise = computed(() => frise.value?.annees.at(-1)?.annee ?? 2026)
const avantFrise = computed(() => {
  const jo = frise.value?.premier_titre_jo
  return jo ? jo.date_publication < `${debutFrise.value}-01-01` : false
})
const debutCorpus = computed(() => {
  const x = frise.value
  return !!x && [x.premier_emploi_assemblee, x.premier_emploi_senat, x.premier_emploi_gouvernement_assemblee,
    x.premier_emploi_gouvernement_senat]
    .some(p => p && !p.date_donnee)
})
const pages = computed(() => p.value ? Math.max(1, Math.ceil(p.value.total / p.value.par_page)) : 1)
const precedente = computed(() => page.value > 1 ? versExtraits(filtres.value, page.value - 1) : null)
const suivante = computed(() => page.value < pages.value ? versExtraits(filtres.value, page.value + 1) : null)
const variantes = computed(() => [...new Set((f.value?.listes ?? []).flatMap(l => l.variantes))])
const listePage = (l: Fiche['listes'][number]) => lien(`/indicateurs/listes-de-mots/${l.adresse}`)

useSeoMeta({
  title: () => `« ${f.value?.expression ?? ''} »${senat.value ? ' (Sénat)' : ''} — Listes de mots`,
  description: () => `Emplois de l'expression « ${f.value?.expression ?? ''} » dans les débats ${t.value.de} depuis 2010 : premier emploi, comptes par ${senat.value ? 'année' : 'législature'} et extraits classés.`,
})
</script>

<template>
  <div v-if="f">
    <FilAriane>
      <template v-for="(l, i) in f.listes" :key="l.liste"><template v-if="i"> · </template><NuxtLink :to="listePage(l)">{{ nomListe(l.code, l.intitule) }}</NuxtLink></template>
      › {{ f.expression }}
    </FilAriane>
    <EnTeteListe :titre="`«\u00a0${f.expression}\u00a0»`" :date="f.import">
      Depuis 2010, <strong>{{ f.emploi.toLocaleString('fr-FR') }}</strong> {{ pl(f.emploi, 'emploi') }}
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
          <dt>Premier emploi depuis 2010</dt><dd><PremierEmploi :p="f.premier_emploi" /></dd>
          <dt>Premier emploi par un membre du Gouvernement</dt><dd><PremierEmploi :p="f.premier_emploi_gouvernement" /></dd>
        </dl>
        <p class="source">Le corpus commence en janvier 2010&nbsp;: avant le 1er janvier 2011, la date n'est pas donnée.</p>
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

    <section v-if="frise" aria-labelledby="frise">
      <h2 id="frise">Au fil du temps</h2>
      <p>Emplois de «&nbsp;{{ f.expression }}&nbsp;» par année, à l'Assemblée nationale et au Sénat (jamais
        additionnés), et repères datés. Le corpus commence en janvier&nbsp;{{ debutFrise }}&nbsp;; {{ finFrise }} est
        en cours.</p>
      <FriseExpression :titre="`Emplois de «\u00a0${f.expression}\u00a0» par année et par chambre`"
        :annees="frise.annees" :reperes="reperesFrise" />
      <h3 class="titre-reperes">Repères</h3>
      <dl class="reperes">
        <dt><span class="numero">1</span> Premier emploi relevé à l'Assemblée</dt><dd><PremierEmploi :p="frise.premier_emploi_assemblee" /></dd>
        <dt><span class="numero">2</span> Premier emploi relevé au Sénat</dt><dd><PremierEmploi :p="frise.premier_emploi_senat" /></dd>
        <dt><span class="numero">3</span> Premier emploi par un membre du Gouvernement à l'Assemblée</dt>
        <dd><PremierEmploi :p="frise.premier_emploi_gouvernement_assemblee" /></dd>
        <dt><span class="numero">4</span> Premier emploi par un membre du Gouvernement au Sénat</dt>
        <dd><PremierEmploi :p="frise.premier_emploi_gouvernement_senat" /></dd>
        <dt><span class="numero">5</span> Premier titre au Journal officiel</dt>
        <dd v-if="frise.premier_titre_jo">publié le {{ dateFr(frise.premier_titre_jo.date_publication) }}<template v-if="avantFrise">, avant le début du graphique</template>&nbsp;:
          <span data-texte-cite><a :href="frise.premier_titre_jo.url" rel="external">{{ frise.premier_titre_jo.titre }}</a></span>
          <template v-if="frise.titres_jo > 1"> (<NuxtLink to="/indicateurs/listes-de-mots/journal-officiel">{{ frise.titres_jo }} textes</NuxtLink> en tout)</template></dd>
        <dd v-else>aucun texte relevé depuis 1990 (<NuxtLink to="/indicateurs/listes-de-mots/journal-officiel">titres du Journal officiel</NuxtLink>)</dd>
      </dl>
      <p class="source"><template v-if="debutCorpus">«&nbsp;Dès le début du corpus&nbsp;»&nbsp;: l'expression est déjà
        employée dans les premiers mois lus (avant le 1er janvier 2011)&nbsp;; ce n'est pas la date de son apparition,
        et le graphique n'en trace pas de repère. </template>Le Journal officiel est lu par ses titres, pas par le corps des textes, et la DILA met parfois à jour le titre
        d'un texte ancien (<NuxtLink to="/indicateurs/listes-de-mots/journal-officiel#regle">limites</NuxtLink>).</p>
      <TableauDefilant libelle="Emplois par année et par chambre" class="etroit">
        <caption>Emplois de «&nbsp;{{ f.expression }}&nbsp;» par année et par chambre</caption>
        <thead><tr><th>Année</th><th class="nombre">Assemblée</th><th class="nombre">Sénat</th></tr></thead>
        <tbody>
          <tr v-for="a in frise.annees" :key="a.annee">
            <td>{{ a.annee }}<template v-if="a.annee === finFrise"> (en cours)</template></td>
            <td class="nombre">{{ nombreFr(a.assemblee) }}</td><td class="nombre">{{ nombreFr(a.senat) }}</td>
          </tr>
        </tbody>
      </TableauDefilant>
      <p class="source">Emplois seulement (les citations et mises à distance sont dans les tableaux par
        {{ senat ? 'année' : 'législature' }} et les extraits)&nbsp;; données&nbsp;: <a :href="`/api/listes/expressions/${slug}/frise`">JSON</a>.</p>
    </section>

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
.reperes { max-width: 50rem; }
.numero { display: inline-block; min-width: 1.4rem; padding: 0 .3rem; margin-right: .2rem; border: 1px solid var(--bordure);
  border-radius: .4rem; text-align: center; font-variant-numeric: tabular-nums; }
.titre-reperes { font-size: 1.05rem; }
.pagination { display: flex; gap: 1.5rem; flex-wrap: wrap; margin: 1rem 0; }
</style>
