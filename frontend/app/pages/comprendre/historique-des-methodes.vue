<script setup lang="ts">
// Historique des méthodes (jalon 4, lot 6 ; docs/jalon4/etude-et-plan.md, § 3.3 et 3.4) : seule page où figurent les
// anciens codes (table de correspondance, pour qui cite une version antérieure) et les changements de méthode datés.
// Changements repris du journal des décisions (docs/cadrage.md, § 9 ; registre des listes de mots), réécrits sans
// noms ni vocabulaire de travail. Page exemptée du contrôle « cuisine interne » (shared/utils/cuisineInterne.ts).
import type { Definition } from '~/composables/useObservatoire'
import { INDICATEURS, RUBRIQUES, indicateurParAncien } from '#shared/utils/indicateurs'

const { data: definitions, error } = await useFetch<Definition[]>('/api/indicateurs', { key: 'definitions' })
exigerDonnees(error)
const versions = computed(() => (definitions.value ?? []).map(d => ({
  nom: indicateurParAncien(d.code)?.nom ?? (d.code === 'FC' ? 'Facteurs confondants' : d.intitule),
  code: indicateurParAncien(d.code)?.code ?? '', ancien: d.code, version: d.version, date: d.date,
})))

const CHANGEMENTS: { date: string; texte: string }[] = [
  { date: '2026-10-31', texte: "Premiers indicateurs retenus : engagements de responsabilité (49.3), motions de censure, contrôle des lois par le Conseil constitutionnel avant leur promulgation. On compte les engagements (le nombre de textes en complément) ; les motions sont comptées à part, avec un lien vers l'engagement qui les a provoquées ; la part des lois censurées est publiée sur deux dénominateurs, lois déférées et lois promulguées." },
  { date: '2026-11-01', texte: "Session déterminée par la date (article 28 de la Constitution) ; ventilation par session ordinaire et extraordinaire, lue dans chaque scrutin. Motions de la 15e législature rattachées à l'engagement par dossier et date de dépôt, faute d'identifiant dans les données." },
  { date: '2026-11-01', texte: "Contrôle des lois (C1) : taux calculés sur les lois ordinaires et organiques ; lois autorisant la ratification d'un traité exclues du dénominateur et présentées à part ; classement par issue principale, réserves comptées à part ; rattachement à la législature selon la date de la décision." },
  { date: '2026-11-08', texte: "Nouveaux indicateurs sur le respect du bloc de constitutionnalité, tel que constaté par le Conseil constitutionnel (le site ne qualifie aucune loi d'inconstitutionnelle) : atteintes aux droits et libertés, censures par famille de normes, lois jamais examinées, lois censurées sans contrôle préalable, cavaliers législatifs. Période : depuis 2010. Hypothèse et hypothèse contraire publiées avant tout calcul, sans critère de verdict. Les élections sont classées selon ce qui est protégé (égalité des électeurs : famille « égalité » ; organisation du scrutin : « organisation des pouvoirs »)." },
  { date: '2026-11-11', texte: "Après relecture des définitions par un juriste : indépendance de la justice et statut des magistrats en « organisation des pouvoirs », droit au recours en « garanties pénales et procédurales » ; une censure rangée sous deux droits compte dans chacune de leurs familles (séries non additives) ; cavaliers : total en tête, puis les trois motifs ; changements de jurisprudence signalés seulement quand le Conseil les décrit lui-même ; lois jamais examinées et lois censurées sans contrôle préalable deviennent deux indicateurs distincts." },
  { date: '2026-11-12', texte: "Les non-conformités « de date à date » (disposition contraire à la Constitution pour une période seulement) comptent comme censures au fond, comme dans le bilan statistique du Conseil. Les décisions absentes du fonds CONSTIT sont lues sur le site du Conseil et marquées comme telles ; la décision 2022-847 DC entre ainsi dans le contrôle des lois (C1, version 2)." },
  { date: '2026-11-13', texte: "Issue des non-conformités de date à date : partielle si une autre disposition est déclarée conforme sans borne de date, totale sinon." },
  { date: '2026-11-14', texte: "Avant toute publication : chaque article censuré en QPC est rattaché à la loi qui lui a donné sa rédaction ; une saisine irrecevable ne fait pas d'une loi une loi examinée ; 32 lois de traités, classées par erreur lois ordinaires, sont retirées (14e législature) ; la part des cavaliers parmi toutes les censures est reportée tant que les censures au fond ne sont pas comptées par article. Les pages sont publiées avant la relecture juridique, ligne à ligne, de la table de correspondance des normes, et le disent." },
  { date: '2026-11-19', texte: "Listes de mots : la sous-liste des comparaisons avec un régime autoritaire est écartée (sens propre dominant, incertitude de 20 à 30 % sur les comptes) ; ses expressions restent au registre avec la raison du retrait. Les emplois de la liste « hors de la communauté politique » sont tous relus une seconde fois par une IA." },
  { date: '2026-11-21', texte: "Ouverture du registre des listes de mots : une expression inscrite après cette date n'est comptée qu'à partir de son inscription." },
  { date: '2026-11-22', texte: "Codes des indicateurs renumérotés par rubrique (table ci-dessus) ; les hypothèses et les facteurs confondants sont nommés en mots. Les définitions, leurs versions et les calculs ne changent pas." },
  { date: '2026-12-04', texte: "Retrait des textes « ce qu'on devrait observer », publiés le 29/11/2026 sur la synthèse et en tête des pages d'indicateur : écrits après la publication de la plupart des séries, ils ne pouvaient pas servir de test. Ils sont remplacés par ce que chaque série mesure, ce qu'elle ne mesure pas et ce qui peut la faire varier ; la synthèse devient une vue d'ensemble. Les indicateurs et leurs calculs ne changent pas." },
  { date: '2026-12-04', texte: "Droits et libertés : l'hypothèse et l'hypothèse contraire, publiées le 8 novembre 2026, sont retirées des définitions (nouvelles versions datées) ; elles orientaient la lecture vers une seule explication des variations. Restent ce qui est mesuré et les facteurs qui peuvent faire varier les séries. Les calculs ne changent pas." },
  { date: '2026-12-04', texte: "Nouvel indicateur : lois adoptées en procédure accélérée (G7), depuis la 15e législature ; lois ordinaires et organiques, les traités, les lois financières et les lois constitutionnelles étant comptés à part." },
  { date: '2026-12-04', texte: "Nouvel indicateur : recours du Gouvernement à l'article 44 de la Constitution à l'Assemblée nationale (G8), amendements écartés (alinéa 2) et vote bloqué (alinéa 3), depuis 2017. Chaque recours est lu dans le compte rendu de la séance ; un recours par texte et par jour." },
  { date: '2026-12-05', texte: "Articles 47 et 47-1 de la Constitution (budget mis en vigueur par ordonnance, faute de vote du Parlement dans le délai) : vérifiés dans le Journal officiel et écrits sur la page du 49.3, sans série. Les ordonnances budgétaires de 1958 et 1959, prises sur les dispositions transitoires de la Constitution, ne comptent pas." },
  { date: '2026-12-07', texte: "Registre des actes : la phrase citée commence après le texte inséré par l'article (entre guillemets), et non plus dans ce texte. Un texte de la liste seulement cité dans un texte inséré n'est plus pris pour un texte modifié, comme le veut le critère d'inscription : 22 rattachements faux sont retirés, et 10 lois ou ordonnances, qui n'en avaient pas d'autre, quittent le registre (449 actes à 439)." },
  { date: '2026-12-18', texte: "Nouvel indicateur : arrêts de la Cour européenne des droits de l'homme contre la France (R1), depuis 2010, par année et par article violé. Tableaux annuels de la Cour jusqu'à la dernière année publiée, puis fiches HUDOC ; chaque arrêt lié à HUDOC, avec l'état de son exécution publié par le Conseil de l'Europe." },
]

useSeoMeta({
  title: 'Historique des méthodes',
  description: "Changements de méthode datés et justifiés, versions des définitions, et correspondance entre les anciens et les nouveaux codes des indicateurs.",
})
</script>

<template>
  <div>
    <FilAriane page="Historique des méthodes" />
    <h1>Historique des méthodes</h1>
    <p class="chapo">Les indicateurs sont définis avant d'être calculés. Quand une méthode change, le changement est
      daté et justifié ici&nbsp;; la définition prend une nouvelle version. Cette page sert à qui cite une version
      antérieure ou veut vérifier qu'une règle n'a pas été ajustée après coup.</p>

    <h2 id="codes">Correspondance des codes</h2>
    <p>Depuis le 22 novembre 2026, les codes suivent les rubriques du site&nbsp;: G (Gouvernement et Parlement),
      C (Conseil constitutionnel), D (Débats)&nbsp;; en minuscule, un indicateur qui n'a pas sa propre page. Les fichiers
      de données, l'API et les définitions publiées avant cette date gardent les anciens codes.</p>
    <TableauDefilant libelle="Correspondance des codes">
      <caption>Codes des indicateurs&nbsp;: code actuel et ancien code</caption>
      <thead><tr><th>Code</th><th>Indicateur</th><th>Rubrique</th><th>Ancien code</th></tr></thead>
      <tbody>
        <tr v-for="i in INDICATEURS" :key="i.code">
          <td>{{ i.code }}</td>
          <td><NuxtLink v-if="i.page" :to="i.page">{{ i.nom }}</NuxtLink><template v-else>{{ i.nom }}</template></td>
          <td>{{ RUBRIQUES[i.rubrique] }}</td><td>{{ i.ancien ?? '—' }}</td>
        </tr>
        <tr><td>—</td><td>Hypothèse, hypothèse contraire</td><td>{{ RUBRIQUES.C }}</td><td>H, H0</td></tr>
        <tr><td>—</td><td><NuxtLink to="/indicateurs/droits-et-libertes#facteurs">Facteurs confondants</NuxtLink></td><td>{{ RUBRIQUES.C }}</td><td>FC</td></tr>
      </tbody>
    </TableauDefilant>

    <h2 id="versions">Versions des définitions</h2>
    <TableauDefilant libelle="Versions des définitions">
      <caption>Version en vigueur de chaque définition, et sa date</caption>
      <thead><tr><th>Indicateur</th><th>Code</th><th class="nombre">Version</th><th>Date</th></tr></thead>
      <tbody>
        <tr v-for="v in versions" :key="v.ancien">
          <td><NuxtLink :to="`/methodologie#indicateur-${v.ancien}`">{{ v.nom }}</NuxtLink></td>
          <td>{{ v.code || '—' }}</td><td class="nombre">{{ v.version }}</td><td class="date">{{ dateCourte(v.date) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Listes de mots&nbsp;: chaque inscription, retrait ou changement est daté dans le
      <NuxtLink to="/indicateurs/listes-de-mots/registre#historique">registre</NuxtLink>&nbsp;; les versions des consignes
      du modèle sont décrites dans la <NuxtLink to="/methodologie/listes-de-mots">méthode des listes</NuxtLink>.</p>

    <h2 id="changements">Changements de méthode</h2>
    <ol class="changements" reversed>
      <li v-for="(c, i) in [...CHANGEMENTS].reverse()" :key="i"><strong>{{ dateFr(c.date) }}</strong>&nbsp;: {{ typo(c.texte) }}</li>
    </ol>
    <p class="source">Les corrections de données (écart entre une source et la valeur retenue) sont listées à part,
      sur la page <NuxtLink to="/sources-et-corrections">sources et corrections</NuxtLink>.</p>
  </div>
</template>

<style scoped>
.changements { max-width: 50rem; padding-left: 1.2rem; }
.changements li { margin: .6rem 0; }
</style>
