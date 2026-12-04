<script setup lang="ts">
import { AVEC_METHODE, INDICATEURS, ancienDeSlug, codesPublics, indicateurParAncien, slugMethode } from '#shared/utils/indicateurs'
// « Comment ce chiffre est produit » (transparence, demande du porteur du 06/11/2026) : parcours des données de la
// source jusqu'au résultat, volumes réels lus dans la base, et code Python réellement exécuté en production
// (extrait par l'API, avec la version déployée). URL : /methode/i1, /methode/i2, /methode/i3 ; jalon 2 (demande du
// porteur du 15/11/2026, même transparence) : /methode/h, c1, c3a, c3b, c5, fc.
// Depuis le 29/11/2026 (phase A), adresses en mots (/methode/49-3) ; les anciennes sont redirigées (301).
// « c3a » → « C3a » (code enregistré), « i1 » → « I1 »
const ancienCode = (x: string) => x.toUpperCase().replace(/^C3([AB])$/, (_, y: string) => `C3${y.toLowerCase()}`)
definePageMeta({
  validate: (route) => {
    const x = String(route.params.code)
    const codes = ['I1', 'I2', 'I3', 'H', 'C1', 'C3a', 'C3b', 'C5', 'FC', 'DS', 'OR', 'PA', 'RE', 'HI', 'HC']
    const ancien = x.toUpperCase().replace(/^C3([AB])$/, (_, y: string) => `C3${y.toLowerCase()}`)
    return codes.includes(ancienDeSlug(x) ?? '') || codes.includes(ancien)
  },
})

interface Production {
  code: string; version: string
  sources: { source: string; fichier: string; url: string; legislature: number | null; date_collecte: string; last_modified: string | null; md5_publie: string; md5_calcule: string }[]
  brut: { source: string; courants: number; versions: number }[]
  faits: { libelle: string; nombre: number }[]
  corrections: number
  resultats: { nombre: number; lot: string | null; date_calcul: string | null; definition_version: number | null }
  code_source: { nom: string; module: string; lignes: string; source: string }[]
}
const route = useRoute()
const code = computed(() => ancienDeSlug(String(route.params.code)) ?? ancienCode(String(route.params.code)))
if (!ancienDeSlug(String(route.params.code)) && AVEC_METHODE.includes(code.value))
  await navigateTo(`/methode/${slugMethode(code.value)}`, { redirectCode: 301, replace: true })
const { data: p, error } = await useFetch<Production>(() => `/api/indicateurs/${code.value}/production`, { key: computed(() => `production-${code.value}`) })
exigerDonnees(error)
// Noms et codes publics (jalon 4, § 3.4) ; l'adresse et l'API gardent le code de travail
const NOMS: Record<string, string> = {
  ...Object.fromEntries(INDICATEURS.filter(i => i.ancien).map(i => [i.ancien!, i.nom])),
  FC: 'Facteurs confondants des atteintes aux droits et libertés',
  HI: '49.3 et motions de censure depuis 1958',
  HC: 'Censures en contrôle a priori depuis 1959',
}
const codePublic = computed(() => indicateurParAncien(code.value)?.code ?? '')
const PAGES: Record<string, string> = {
  I1: '/indicateurs/49-3', I2: '/indicateurs/motions-de-censure', I3: '/indicateurs/conseil-constitutionnel',
  H: '/indicateurs/droits-et-libertes', C1: '/indicateurs/droits-et-libertes/familles',
  C3a: '/indicateurs/droits-et-libertes/lois-jamais-examinees',
  C3b: '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable',
  C5: '/indicateurs/conseil-constitutionnel/cavaliers', FC: '/indicateurs/droits-et-libertes#facteurs',
  DS: '/indicateurs/dissolutions', OR: '/indicateurs/ordonnances', PA: '/indicateurs/procedure-acceleree', RE: '/indicateurs/regimes-exception',
  HI: '/indicateurs/49-3#depuis-1958',
  HC: '/indicateurs/conseil-constitutionnel#depuis-1959',
}
// niveaux de calcul décrits à l'étape 4
const NIVEAUX: Record<string, string> = {
  I1: 'par législature, année parlementaire et session', I2: 'par législature, année parlementaire et session',
  I3: 'par législature, année parlementaire et session', H: 'par législature de promulgation et année parlementaire',
  C1: 'par législature de promulgation, année parlementaire et famille de normes', C3a: 'par année de promulgation',
  C3b: 'par époque de la loi', C5: 'par législature et année parlementaire de la décision',
  FC: 'par législature et année parlementaire', DS: 'par année civile du décret, depuis 2000',
  OR: "par année civile de l'ordonnance (habilitations : de la loi), depuis 2000",
  RE: "par année civile, jours sous chaque régime, depuis 1990",
  PA: 'par législature de promulgation et par année parlementaire, depuis la 15e',
  HC: 'par législature et année parlementaire de la décision, depuis 1959',
}
const titre = computed(() => `Comment ce chiffre est produit : ${NOMS[code.value]}`)
const n = (x: number) => x.toLocaleString('fr-FR')
useSeoMeta({ title: titre, description: () => `Parcours des données de l'indicateur «\u00a0${NOMS[code.value]}\u00a0», de la source primaire au résultat affiché, avec les volumes à chaque étape et le code du calcul.` })
</script>

<template>
  <div v-if="p">
    <FilAriane>
      <NuxtLink to="/methodologie">Méthodologie</NuxtLink> › {{ NOMS[code] }}
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Chaque étape, de la source primaire jusqu'au chiffre affiché sur la page
      <NuxtLink :to="PAGES[code]!">{{ NOMS[code] }}</NuxtLink>. Les volumes sont lus dans la base au moment de
      l'affichage&nbsp;; le code est celui qui tourne sur le serveur (version {{ p.version }}).</p>

    <h2>Parcours des données</h2>
    <!-- Schéma en HTML (rendu côté serveur, lisible sans JavaScript et par les lecteurs d'écran) -->
    <ol class="parcours">
      <li>
        <strong>1. Fichiers sources</strong>
        <span>{{ p.sources.length }} {{ pl(p.sources.length, 'fichier') }} publiés par les sources primaires (<NuxtLink to="/sources-et-corrections">liste</NuxtLink>), téléchargés avec leur date de publication et contrôlés par leur empreinte MD5.</span>
      </li>
      <li>
        <strong>2. Données brutes versionnées</strong>
        <span v-for="b in p.brut" :key="b.source">{{ b.source }}&nbsp;: {{ n(b.courants) }} enregistrements courants ({{ n(b.versions) }} versions conservées).</span>
      </li>
      <li>
        <strong>3. Lecture et transformation</strong>
        <span v-for="f in p.faits" :key="f.libelle">{{ typo(codesPublics(f.libelle)) }}&nbsp;: <b>{{ n(f.nombre) }}</b></span>
        <span>Corrections justifiées&nbsp;: {{ p.corrections }} (<NuxtLink to="/sources-et-corrections">détail</NuxtLink>).</span>
      </li>
      <li>
        <strong>4. Calcul</strong>
        <span>Méthode<template v-if="codePublic"> de l'indicateur {{ codePublic }}</template>, version {{ p.resultats.definition_version }} (<NuxtLink :to="`/methodologie#indicateur-${code}`">définition</NuxtLink>),
          {{ NIVEAUX[code] }}.</span>
      </li>
      <li>
        <strong>5. Résultats figés</strong>
        <span>{{ n(p.resultats.nombre) }} valeurs, calculées le {{ p.resultats.date_calcul ? dateFr(p.resultats.date_calcul) : '—' }}
          (lot {{ p.resultats.lot?.slice(0, 8) }}), servies par l'API (<a :href="`/api/indicateurs/${code}`"><code>/api/indicateurs/{{ code }}</code></a>).</span>
      </li>
      <li>
        <strong>6. Affichage</strong>
        <span>Graphiques et tableaux de la page <NuxtLink :to="PAGES[code]!">{{ NOMS[code] }}</NuxtLink>, avec la source de chaque élément.</span>
      </li>
    </ol>

    <h2>Fichiers sources</h2>
    <TableauDefilant class="large" libelle="Fichiers sources">
      <caption>Dernière version intégrée de chaque fichier</caption>
      <thead><tr><th>Source</th><th>Fichier</th><th class="nombre">Législature</th><th>Publié le</th><th>Collecté le</th><th>MD5 (publié / calculé)</th></tr></thead>
      <tbody>
        <tr v-for="s in p.sources" :key="s.url">
          <td>{{ s.source }}</td><td><a :href="s.url" rel="external">{{ s.fichier }}</a></td><td class="nombre">{{ s.legislature ?? '—' }}</td>
          <td class="date">{{ s.last_modified ? dateCourte(s.last_modified) : '—' }}</td><td class="date">{{ dateCourte(s.date_collecte) }}</td>
          <td class="source"><code>{{ s.md5_publie || '—' }}</code><br><code>{{ s.md5_calcule }}</code></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2>Code du calcul</h2>
    <p>Fonctions exécutées par le serveur pour produire ce chiffre, dans l'ordre&nbsp;: lecture des sources, puis calcul.
      Le texte est extrait du programme en cours d'exécution (version {{ p.version }}).</p>
    <details v-for="c in p.code_source" :key="c.nom" class="code">
      <summary><code>{{ c.nom }}</code> <span class="source">— {{ c.module }}{{ c.lignes ? `, lignes ${c.lignes}` : '' }}</span></summary>
      <pre><code>{{ c.source }}</code></pre>
    </details>
  </div>
</template>

<style scoped>
.parcours { list-style: none; padding: 0; margin: 1rem 0; display: grid; gap: 1.6rem; max-width: 50rem; }
.parcours li { border: 1px solid var(--bordure); border-radius: .4rem; padding: .7rem 1rem; display: flex; flex-direction: column; gap: .2rem; position: relative; background: var(--fond-doux); }
.parcours li + li::before { content: "↓"; position: absolute; top: -1.45rem; left: 1.5rem; color: var(--accent); font-weight: 700; }
.parcours strong { color: var(--accent); }
.code { border-bottom: 1px solid var(--bordure); padding: .5rem 0; }
.code summary { cursor: pointer; }
pre { overflow-x: auto; background: var(--fond-doux); border: 1px solid var(--bordure); border-radius: .4rem; padding: .8rem; font-size: .82rem; line-height: 1.45; }
td code { font-size: .75rem; word-break: break-all; }
</style>
