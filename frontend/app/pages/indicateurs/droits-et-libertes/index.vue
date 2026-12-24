<script setup lang="ts">
// C2 (ancien H : lois censurées pour atteinte aux droits et libertés) et facteurs confondants (FC),
// par législature de promulgation. Deux séries côte à côte, sans série principale (QPC dont la décision cite la
// loi ; avec les rattachements probables) ; effectifs et marge de Wilson ; partie QPC à 5 ans, législature
// signalée incomplète ; aucun verdict (définitions du jalon 2 v0.6, § 1 et 2 ; décisions du porteur des 08 et
// 10/11/2026). Méthode : /methodologie/droits-et-libertes.
import type { MembreConseil as Membre, PointIntervalle } from '~/composables/useObservatoire'

const BASE = '/indicateurs/droits-et-libertes'
const LEGS = ['13', '14', '15', '16', '17']
// Clic sur un point : liste des lois de la législature, avec la série du point cliqué (demande du porteur)
function ouvrir(i: number, serie?: number, controle?: string) {
  const query = { ...(controle && { controle }), ...(serie != null && SERIES[serie] && SERIES[serie]!.serie !== PROBABLES && { serie: SERIES[serie]!.serie }) }
  navigateTo({ path: `${BASE}/${LEGS[i]}`, query })
}
// Initiale en minuscule, sauf sigle (« QPC dont… » restait « qPC », épreuve de lecture du 29/11/2026)
const minusculeInitiale = (t: string) => /^\p{Lu}{2}/u.test(t) ? t : t.charAt(0).toLowerCase() + t.slice(1)
const CITE = 'decision_cite_loi', PROBABLES = 'avec_rattachements_probables'
const SERIES = [
  { serie: CITE, nom: 'QPC dont la décision cite la loi', couleur: 'principale' as const },
  { serie: PROBABLES, nom: 'Avec les rattachements probables', couleur: 'secondaire' as const },
]

const { data: h, error: eH } = await useIndicateur('H', 'legislature')
const { data: fc, error: eFC } = await useIndicateur('FC', 'legislature')
const { data: membres, error: eM } = await useFetch<Membre[]>('/api/conseil/membres', { key: 'conseil-membres' })
const { data: legislatures } = await useLegislatures()
exigerDonnees(eH, eFC, eM)

// 13e législature : observée à partir du 1er janvier 2010
const libelle = (l: string) => l === '13' ? '13e\n2010–2012' : libelleLegislature(l, legislatures.value)
const incomplete = (l: string) => SERIES.some(s => pointPart(h.value, l, 'ensemble_5ans/part_promulguees', s.serie)?.incomplet)
const categories = computed(() => LEGS.map(l => incomplete(l) ? `${libelle(l)}\n(QPC incomplète)` : libelle(l)))
const incompletes = computed(() => LEGS.filter(incomplete))
const p = (l: string, ventilation: string, serie = '') => pointPart(h.value, l, ventilation, serie)
const pfc = (l: string, ventilation: string) => pointPart(fc.value, l, ventilation)
const nfc = (l: string, ventilation: string) => nombre(fc.value, l, ventilation)
const seriesDe = (ventilation: string) => SERIES.map(s => ({ nom: s.nom, couleur: s.couleur, points: LEGS.map(l => p(l, ventilation, s.serie)) }))
// Échelles (principe 2.6) : même axe pour toutes les parts rapportées aux lois promulguées ; la part des lois
// déférées (autre dénominateur) a le sien. Plus haute borne de la série, arrondie à 10 %.
const echelle = (pts: (PointIntervalle | null)[]) => Math.max(0.3, Math.ceil(Math.max(0, ...pts.map(x => x?.haute ?? 0)) * 10) / 10)
const maxParts = computed(() => echelle((h.value?.valeurs ?? [])
  .filter(v => v.periode_type === 'legislature' && v.ventilation.endsWith('part_promulguees'))
  .map(v => pointPart(h.value, v.periode, v.ventilation, v.serie ?? ''))))
const maxDeferees = computed(() => echelle(LEGS.map(l => p(l, 'dc/part_deferees'))))
const maxSaisine = computed(() => echelle(LEGS.map(l => pfc(l, 'taux_saisine'))))
const k = (x: PointIntervalle | null) => x ? `${x.k} sur ${x.n}` : '—'
const part = (x: PointIntervalle | null) => x ? pourcent(x.part) : '—'
const enumeration = (ls: string[]) => ls.map(l => `${l}e`).join(', ').replace(/, ([^,]*)$/, ' et $1')
// Réponse en tête (jalon 4, lot 4) : une part par législature dont la partie QPC est complète, série « décision
// cite la loi » ; les deux séries restent côte à côte dans le graphique.
const completes = computed(() => LEGS.filter(l => !incomplete(l)))
const dateOuTiret = (d: string | null) => d ? dateCourte(d) : '—'
const autorite = (m: Membre) => m.qualite === 'de_droit' ? 'Membre de droit (ancien Président de la République)' : m.autorite_nomination

useDataset({ nom: () => 'Lois censurées pour atteinte aux droits et libertés', description: () => 'Part des lois promulguées depuis 2010 dont une disposition a été déclarée contraire aux droits et libertés par le Conseil constitutionnel, en DC ou en QPC dans les 5 ans, par législature, avec effectifs, marge à 95 % et facteurs confondants.', csv: '/api/export/indicateurs/H.csv', methode: () => h.value?.definition.texte_methode })
useSeoMeta({ title: 'Lois censurées pour atteinte aux droits et libertés', description: "Part des lois promulguées depuis 2010 dont une disposition a été déclarée contraire aux droits et libertés par le Conseil constitutionnel (DC et QPC à 5 ans), par législature, avec marges d'incertitude et facteurs confondants." })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane>Atteintes aux droits et libertés</FilAriane>
    <NavDroitsLibertes />
    <h1>Lois censurées pour atteinte aux droits et libertés</h1>
    <ReponseIndicateur :date="h?.date_calcul">
      Part des lois promulguées dont au moins une disposition a été déclarée contraire aux droits et libertés, avant leur promulgation
      (<Terme slug="decision-dc">DC</Terme>) ou dans les 5 ans qui suivent (<Terme slug="qpc">QPC</Terme>)&nbsp;:
      <template v-for="(l, i) in completes" :key="l"><template v-if="i">{{ i === completes.length - 1 ? ' et ' : ', ' }}</template><strong>{{ part(p(l, 'ensemble_5ans/part_promulguees', CITE)) }}</strong>
        pour la {{ l }}e législature<template v-if="l === '13'"> (depuis 2010)</template></template>.
    </ReponseIndicateur>
    <p v-if="incompletes.length" class="avertissement court" role="note">Points creux&nbsp;: lois de moins de 5 ans, donnée incomplète.</p>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <h2 class="titre-graphique">Part des lois censurées, DC et QPC réunies</h2>
    <p class="invite">Cliquez sur un point pour voir la liste des lois.</p>
    <GraphiqueIntervalles titre="Part des lois promulguées censurées pour atteinte aux droits et libertés, DC et QPC à 5 ans, par législature"
      :categories="categories" :series="seriesDe('ensemble_5ans/part_promulguees')" :max="maxParts" cliquable @choisir="(i, j) => ouvrir(i, j)" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-droits-et-libertes" />
    <p>Décisions du <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>. Deux séries, parce qu'une décision QPC sur trois ne dit pas quelle loi elle censure&nbsp;: la première ne
      compte que les décisions qui le disent, la seconde ajoute la loi retrouvée par l'historique de l'article, juste
      dans 72 à 80&nbsp;% des cas relus. Chaque point est prolongé de sa
      <Terme slug="marge-d-incertitude">marge à 95&nbsp;%</Terme>.</p>
    <p v-if="incompletes.length" class="avertissement" role="note"><strong>Partie QPC incomplète</strong> pour les
      {{ enumeration(incompletes) }} législatures&nbsp;: leurs lois n'ont pas toutes atteint 5 ans, et peuvent encore
      être censurées en QPC. Les points de ces législatures sont creux. Leur partie DC est complète.</p>

    <MesureIndicateur code="C2" />

    <TableauDefilant id="donnees" class="large" libelle="Lois censurées par législature">
      <caption>Lois censurées pour atteinte aux droits et libertés (DC et QPC à 5 ans), par législature de promulgation</caption>
      <thead>
        <tr><th rowspan="2">Législature</th><th rowspan="2" class="nombre">Lois promulguées</th>
          <th v-for="s in SERIES" :key="s.serie" colspan="3" :class="`serie-${s.couleur}`"><span class="pastille-serie" aria-hidden="true" />{{ s.nom }}</th></tr>
        <tr><template v-for="s in SERIES" :key="s.serie"><th class="nombre">Lois censurées</th><th class="nombre">Part</th><th class="nombre"><Terme slug="marge-d-incertitude">Marge à 95&nbsp;%</Terme></th></template></tr>
      </thead>
      <tbody>
        <tr v-for="l in LEGS" :key="l">
          <td><NuxtLink :to="`${BASE}/${l}`">{{ l }}e</NuxtLink><span v-if="incomplete(l)" class="source"> (QPC incomplète)</span></td>
          <td class="nombre">{{ nombre(h, l, 'lois_promulguees') }}</td>
          <template v-for="s in SERIES" :key="s.serie">
            <td class="nombre">{{ p(l, 'ensemble_5ans/part_promulguees', s.serie)?.k ?? '—' }}</td>
            <td class="nombre"><strong>{{ part(p(l, 'ensemble_5ans/part_promulguees', s.serie)) }}</strong></td>
            <td class="nombre">{{ marge(p(l, 'ensemble_5ans/part_promulguees', s.serie)) }}</td>
          </template>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Lois promulguées depuis le 1er janvier 2010, hors lois autorisant la ratification d'un traité et
      lois constitutionnelles. Une loi compte une fois, même censurée plusieurs fois ou en DC et en QPC.</p>

    <CommentLire>
      <li>Une hausse peut venir de lois plus contestables ou d'un contrôle plus strict&nbsp;: le site publie les séries,
        leurs marges et les facteurs qui peuvent les faire varier, sans verdict.</li>
      <li>Une loi compte une fois, même censurée plusieurs fois. Seules comptent les atteintes aux libertés, aux
        garanties pénales, à l'égalité, aux droits sociaux et à l'environnement&nbsp;; pas les droits économiques
        (propriété, liberté d'entreprendre), ni la procédure ou l'organisation des pouvoirs.</li>
      <li>Avant promulgation, seules les lois déférées par l'opposition ou d'autres autorités peuvent être censurées&nbsp;:
        le taux de saisine pèse sur la partie DC.</li>
      <li>Quand les marges de deux législatures se recouvrent largement, l'écart peut venir du seul hasard.</li>
      <li>Les lois récentes n'ont pas encore eu 5 ans pour être contestées&nbsp;: leurs points sont creux.</li>
    </CommentLire>

    <p>Détail par famille de normes (libertés, garanties pénales, égalité, droits sociaux, et familles qui n'entrent pas dans cette série)&nbsp;:
      <NuxtLink :to="`${BASE}/familles`">lois censurées au fond, par famille</NuxtLink>.</p>

    <h2>DC et QPC séparément</h2>
    <p>Avant promulgation, seules les lois déférées au Conseil peuvent être censurées&nbsp;: la part des lois
      <strong>déférées</strong> neutralise le taux de saisine. La partie QPC ne compte que les censures intervenues
      dans les 5 ans suivant la promulgation.</p>
    <div class="deux-graphiques">
      <section aria-labelledby="titre-dc">
        <h3 id="titre-dc">DC&nbsp;: part des lois déférées</h3>
        <GraphiqueIntervalles titre="Part des lois déférées censurées en DC pour atteinte aux droits et libertés, par législature"
          :categories="LEGS.map(libelle)" :max="maxDeferees" cliquable @choisir="i => navigateTo(`${BASE}/${LEGS[i]}?controle=dc`)"
          :series="[{ nom: 'Lois déférées censurées en DC', couleur: 'principale', points: LEGS.map(l => p(l, 'dc/part_deferees')) }]" />
      </section>
      <section aria-labelledby="titre-qpc">
        <h3 id="titre-qpc">QPC à 5 ans&nbsp;: part des lois promulguées</h3>
        <GraphiqueIntervalles titre="Part des lois promulguées censurées en QPC dans les 5 ans pour atteinte aux droits et libertés, par législature"
          :categories="categories" :series="seriesDe('qpc_5ans/part_promulguees')" :max="maxParts" cliquable @choisir="(i, j) => ouvrir(i, j, 'qpc_5ans')" />
      </section>
    </div>
    <TableauDefilant id="detail" class="large" libelle="DC et QPC par législature">
      <caption>Lois censurées pour atteinte aux droits et libertés, DC et QPC séparément (effectifs, part et marge à 95&nbsp;%)</caption>
      <thead>
        <tr><th rowspan="2">Législature</th><th colspan="2">DC, parmi les lois déférées</th><th colspan="2">DC, parmi les lois promulguées</th>
          <th v-for="s in SERIES" :key="s.serie" colspan="2">QPC à 5 ans, {{ minusculeInitiale(s.nom) }}</th></tr>
        <tr><th class="nombre">Lois</th><th class="nombre">Part (marge)</th><th class="nombre">Lois</th><th class="nombre">Part (marge)</th>
          <template v-for="s in SERIES" :key="s.serie"><th class="nombre">Lois</th><th class="nombre">Part (marge)</th></template></tr>
      </thead>
      <tbody>
        <tr v-for="l in LEGS" :key="l">
          <td>{{ l }}e<span v-if="incomplete(l)" class="source"> (QPC incomplète)</span></td>
          <td class="nombre">{{ k(p(l, 'dc/part_deferees')) }}</td><td class="nombre">{{ part(p(l, 'dc/part_deferees')) }} <span class="source">({{ marge(p(l, 'dc/part_deferees')) }})</span></td>
          <td class="nombre">{{ k(p(l, 'dc/part_promulguees')) }}</td><td class="nombre">{{ part(p(l, 'dc/part_promulguees')) }} <span class="source">({{ marge(p(l, 'dc/part_promulguees')) }})</span></td>
          <template v-for="s in SERIES" :key="s.serie">
            <td class="nombre">{{ k(p(l, 'qpc_5ans/part_promulguees', s.serie)) }}</td>
            <td class="nombre">{{ part(p(l, 'qpc_5ans/part_promulguees', s.serie)) }} <span class="source">({{ marge(p(l, 'qpc_5ans/part_promulguees', s.serie)) }})</span></td>
          </template>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2>Sans limite de délai</h2>
    <p>Les mêmes parts, en comptant toutes les censures QPC connues à ce jour, quel que soit le délai après la
      promulgation. <strong>Elles ne se comparent pas d'une législature à l'autre</strong>&nbsp;: les lois anciennes ont
      eu plus de temps pour être contestées.</p>
    <TableauDefilant class="large" libelle="Sans limite de délai">
      <caption>Lois censurées pour atteinte aux droits et libertés, toutes censures QPC connues à la date du calcul</caption>
      <thead>
        <tr><th rowspan="2">Législature</th><th v-for="s in SERIES" :key="s.serie" colspan="2">{{ s.nom }}</th></tr>
        <tr><template v-for="s in SERIES" :key="s.serie"><th class="nombre">DC et QPC</th><th class="nombre">QPC seules</th></template></tr>
      </thead>
      <tbody>
        <tr v-for="l in LEGS" :key="l">
          <td>{{ l }}e</td>
          <template v-for="s in SERIES" :key="s.serie">
            <td class="nombre">{{ k(p(l, 'ensemble/part_promulguees', s.serie)) }} ({{ part(p(l, 'ensemble/part_promulguees', s.serie)) }})</td>
            <td class="nombre">{{ k(p(l, 'qpc/part_promulguees', s.serie)) }} ({{ part(p(l, 'qpc/part_promulguees', s.serie)) }})</td>
          </template>
        </tr>
      </tbody>
    </TableauDefilant>
    <PiedIndicateur :indicateur="h" donnees="fonds CONSTIT (DILA), tables analytiques du Conseil constitutionnel, liste des lois promulguées du Sénat, historique des articles (Légifrance, API PISTE)" csv="/api/export/indicateurs/H.csv" />

    <h2 id="facteurs">Facteurs confondants</h2>
    <p>Une variation de la part des lois censurées peut aussi venir des facteurs suivants. Ils sont publiés sans
      commentaire, sur les mêmes législatures.</p>

    <h3>Taux de saisine</h3>
    <p>Part des lois ordinaires déférées au Conseil avant leur promulgation. La <Terme slug="saisine">saisine</Terme>
      dépend surtout de l'opposition (soixante députés ou soixante sénateurs). Les lois organiques, toujours examinées,
      sont comptées à part.</p>
    <GraphiqueIntervalles titre="Part des lois ordinaires déférées au Conseil constitutionnel, par législature" unite="lois ordinaires"
      :categories="LEGS.map(libelle)" :max="maxSaisine"
      :series="[{ nom: 'Lois ordinaires déférées', couleur: 'principale', points: LEGS.map(l => pfc(l, 'taux_saisine')) }]" />

    <h3>Volume législatif et activité QPC</h3>
    <TableauDefilant id="facteurs-donnees" class="large" libelle="Facteurs confondants par législature">
      <caption>Facteurs confondants par législature de promulgation (décisions QPC&nbsp;: par date de la décision)</caption>
      <thead><tr><th>Législature</th><th class="nombre">Lois</th><th class="nombre">dont lois ordinaires</th><th class="nombre">Lois ordinaires déférées</th>
        <th class="nombre">Taux de saisine (marge)</th><th class="nombre">Lois organiques</th><th class="nombre">Décisions QPC rendues</th></tr></thead>
      <tbody>
        <tr v-for="l in LEGS" :key="l">
          <td>{{ l }}e</td><td class="nombre">{{ nfc(l, 'lois') }}</td><td class="nombre">{{ nfc(l, 'lois_ordinaires') }}</td>
          <td class="nombre">{{ pfc(l, 'taux_saisine')?.k ?? '—' }}</td>
          <td class="nombre">{{ part(pfc(l, 'taux_saisine')) }} <span class="source">({{ marge(pfc(l, 'taux_saisine')) }})</span></td>
          <td class="nombre">{{ nfc(l, 'lois_organiques') }}</td><td class="nombre">{{ nfc(l, 'decisions_qpc') }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Lois&nbsp;: celles de la série principale de cette page, plus les lois déférées censurées en totalité, jamais promulguées. La 13e
      législature est comptée à partir du 1er janvier 2010, la 17e jusqu'à la date du calcul.</p>

    <h3>Composition du Conseil constitutionnel</h3>
    <p>Membres qui ont siégé dans au moins une décision depuis 2010, lus dans chaque décision («&nbsp;où siégeaient&nbsp;»),
      avec les dates officielles de leurs fonctions publiées par le
      <a href="https://www.conseil-constitutionnel.fr/les-membres-depuis-1959" rel="external">Conseil constitutionnel</a>.
      Chaque nom mène à la page du membre sur le site du Conseil. La composition à une date choisie figure sur la
      page <NuxtLink to="/composition#conseil">Composition</NuxtLink>&nbsp;; l'autorité qui a nommé chaque membre
      depuis 1959, son parcours et le vote des commissions des lois, sur la page
      <NuxtLink to="/indicateurs/conseil-constitutionnel/nominations">Nominations au Conseil constitutionnel</NuxtLink>.</p>
    <TableauDefilant class="large" libelle="Membres du Conseil constitutionnel">
      <caption>Membres du Conseil constitutionnel ayant siégé depuis 2010, par date de première décision</caption>
      <thead><tr><th>Membre</th><th>Nomination</th><th>En fonction (dates officielles)</th><th>A siégé (décisions depuis 2010)</th>
        <th class="nombre">Décisions</th><th class="nombre">Présidences de séance</th></tr></thead>
      <tbody>
        <tr v-for="m in membres" :key="m.nom">
          <td><a :href="m.source_officielle" rel="external">{{ m.nom }}</a></td><td>{{ autorite(m) }}</td>
          <td class="date">{{ m.qualite === 'de_droit' && !m.date_debut_officielle ? 'de droit' : dateOuTiret(m.date_debut_officielle) }} – {{ m.date_fin_officielle ? dateCourte(m.date_fin_officielle) : 'en fonction' }}</td>
          <td class="date">{{ dateOuTiret(m.premiere_seance) }} – {{ dateOuTiret(m.derniere_seance) }}</td>
          <td class="nombre">{{ m.decisions }}</td><td class="nombre">{{ m.presidences || '—' }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Présidences de séance&nbsp;: décisions où le membre a présidé, comme président du Conseil ou en
      exerçant les fonctions de président.</p>

    <h3>Changements de jurisprudence</h3>
    <p>Le site ne signale que les changements que le Conseil décrit lui-même dans ses commentaires ou ses
      bilans, cités avec leur source et leur date. <strong>Aucun n'est signalé pour l'instant</strong>&nbsp;: cette
      lecture n'a pas encore été faite.</p>
    <PiedIndicateur :indicateur="fc" donnees="fonds CONSTIT (DILA), liste des lois promulguées du Sénat, liste officielle des membres du Conseil constitutionnel" csv="/api/export/indicateurs/FC.csv" />
  </div>
</template>

<style scoped>
.deux-graphiques { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; }
@media (max-width: 52rem) { .deux-graphiques { grid-template-columns: minmax(0, 1fr); } }
</style>
