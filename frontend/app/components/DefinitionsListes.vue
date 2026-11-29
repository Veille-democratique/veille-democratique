<script setup lang="ts">
import { ancienneAncre, ancreIndicateur, indicateurParCode } from '#shared/utils/indicateurs'
// Définitions des indicateurs des listes de mots (jalon 3), source unique pour la page de méthode (liste)
// et la page Méthodologie (encadrés, comme les autres indicateurs) : relecture du porteur du 20/11/2026.
const props = defineProps<{ forme: 'liste' | 'cartes' }>()
const METHODE = '/methodologie/listes-de-mots'
// Ancre de la fiabilité : sur la page de méthode elle-même, ou depuis la page Méthodologie.
const fiabilite = computed(() => (props.forme === 'liste' ? '#fiabilite' : `${METHODE}#fiabilite`))

// Codes publics (jalon 4, § 3.4) ; `ancien` ne sert qu'aux ancres, que d'autres pages citent (D4 et d4, ajoutés
// le 26/11/2026, n'ont pas de code de travail : ancre en mots).
const INDICATEURS: { code: string; ancien: string; intitule: string; texte: string; relu?: string }[] = [
  {
    code: 'd1', ancien: 'L1',
    intitule: "trajectoire d'une expression (premier emploi)",
    texte: "Le premier emploi et le premier emploi par un membre du Gouvernement, avec la date, l'orateur et le lien "
      + 'vers le compte rendu. Le corpus commence en juin 2017 : une date n\'est donnée qu\'à partir du 1er janvier 2018 '
      + '(avant, c\'est le début des données, pas l\'apparition du mot : « \u00a0dès le début du corpus\u00a0 »). C\'est le premier '
      + 'emploi depuis juin 2017, jamais une « \u00a0première fois\u00a0 ». Chaque date publiée a été relue une seconde fois par une IA.',
  },
  { code: 'd2', ancien: 'L3', intitule: 'emplois comptés', texte: "Le nombre d'emplois, et pour un million de mots prononcés en séance." },
  {
    code: 'd3', ancien: 'L4',
    intitule: 'nombre de groupes',
    texte: "Le nombre de groupes politiques dont au moins un député a employé l'expression dans l'année. Les groupes ne "
      + "sont pas nommés. Un groupe renommé (qui commence, dans la même législature, le lendemain de la fin d'un autre) "
      + 'compte comme le groupe qu\'il suit ; les années de changement de législature (2022, 2024) sont données par '
      + 'législature.',
  },
  {
    code: 'd4', ancien: 'seances',
    intitule: 'séances distinctes',
    texte: "Le nombre de séances différentes où l'expression ou le terme est employé : dix emplois dans un même débat "
      + 'ne pèsent pas comme dix emplois dans dix séances.',
  },
  {
    code: 'D1', ancien: 'L6',
    intitule: 'familles de termes',
    texte: 'Par année, la part de chaque terme dans les emplois de sa famille. Les parts ne sont données que si la famille '
      + "compte au moins 50 emplois dans l'année, et pour les termes d'au moins 20 emplois sur toute la période ; sinon, "
      + 'les nombres seuls. Pour chaque terme, en complément : ses emplois pour un '
      + "million de mots prononcés en séance dans l'année, toutes les années.",
  },
  {
    code: 'D2', ancien: 'L7',
    intitule: 'disqualifier les arbitres',
    texte: '30 emplois environ en neuf ans : comptes par législature (emplois, mises à distance, Gouvernement) et tous '
      + 'les extraits, sans série ni nombre de groupes. Toutes les occurrences sont relues une seconde fois par une IA, les nouvelles chaque nuit.',
  },
  {
    code: 'D3', ancien: 'L8 a',
    intitule: 'placer un adversaire hors de la communauté politique',
    texte: 'Pour la liste entière, par année : emplois, emplois pour un million de mots (calculés sur les mots de toute '
      + "l'année, répartis par législature en 2022 et 2024), nombre de groupes (d3) et Gouvernement. Pour chaque "
      + 'expression : comptes par législature et trajectoire (d1). Pas de série mensuelle : les effectifs (1,5 emploi par mois en '
      + 'médiane) la rendraient sensible à une seule erreur. Tous les emplois sont relus une seconde fois par une IA, les nouveaux '
      + 'chaque nuit',
    relu: 'voir la fiabilité',
  },
  {
    code: 'D4', ancien: 'reception',
    intitule: 'réception en séance',
    texte: "Après chaque emploi, le compte rendu de l'Assemblée nationale note parfois la réaction de la salle "
      + '(« Applaudissements », « Protestations », « Exclamations »…). On lit la première de ces notes dans les deux phrases '
      + "qui suivent l'expression (300 caractères au plus). L'indice rapporte la part des emplois suivis d'une réaction à "
      + 'celle de passages ordinaires de la même législature (20 000 mots tirés au sort) : 1, autant qu\'un passage '
      + "ordinaire ; 2, deux fois plus. Il n'est donné qu'à partir de 50 emplois dans la législature, toujours avec le "
      + "nombre de cas. Une exclamation peut approuver : l'indice mesure l'agitation de la salle, pas le désaccord. "
      + "Assemblée seulement. Règle éprouvée sur 100 cas tirés au sort avant publication : 100 réactions bien attribuées.",
  },  {
    code: 'D5', ancien: 'L9',
    intitule: "cadres de la guerre et de l'exception",
    texte: "Quatre cadres de la guerre ou de l'exception appliqués à la vie civile : « état d'urgence » et « réarmement » "
      + "suivis d'un domaine (« état d'urgence sociale », « réarmement démographique »), « nous sommes en guerre », « union "
      + "sacrée ». Les emplois au sens propre (guerres armées, défense, état d'urgence de la loi de 1955 ou sanitaire) sont "
      + "hors sujet. Pour la liste entière, par année : emplois et emplois pour un million de mots, nombre de groupes (d3) et "
      + "Gouvernement. Pour les deux cadres suivis d'un domaine : le nombre de domaines différents par année, et pour chaque "
      + "domaine son premier emploi et son premier emploi par un membre du Gouvernement. Le domaine est le dernier mot de "
      + "l'expression, lu par une règle fixe ; un adjectif est ramené au masculin singulier. Inscrite le 26 novembre 2026 : "
      + "les emplois antérieurs sont retrouvés après coup.",
  },
]
// Page des chiffres (D1 à D5 ; d1 à d3 n'ont pas de page propre)
const pageDe = (code: string) => indicateurParCode(code)?.page ?? null
</script>

<template>
  <dl v-if="forme === 'liste'" class="indicateurs">
    <template v-for="i in INDICATEURS" :key="i.code">
      <dt><strong>{{ i.code }}</strong> — <NuxtLink v-if="pageDe(i.code)" :to="pageDe(i.code)!">{{ i.intitule }}</NuxtLink><template v-else>{{ i.intitule }}</template></dt>
      <dd>{{ typo(i.texte) }}<template v-if="i.relu"> (<NuxtLink :to="fiabilite">{{ i.relu }}</NuxtLink>).</template></dd>
    </template>
  </dl>
  <template v-else>
    <article v-for="i in INDICATEURS" :key="i.code" class="carte definition">
      <h3 :id="ancreIndicateur(i.ancien)"><span v-if="ancienneAncre(i.ancien) !== ancreIndicateur(i.ancien)" :id="ancienneAncre(i.ancien)" /><NuxtLink v-if="pageDe(i.code)" :to="pageDe(i.code)!">{{ i.code }} — {{ i.intitule }}</NuxtLink><template v-else>{{ i.code }} — {{ i.intitule }}</template></h3>
      <p>{{ typo(i.texte) }}<template v-if="i.relu"> (<NuxtLink :to="fiabilite">{{ i.relu }}</NuxtLink>).</template></p>
      <p><NuxtLink to="/methode/listes-de-mots">Comment ce chiffre est produit&nbsp;: parcours des données et fichiers
        sources</NuxtLink></p>
    </article>
  </template>
</template>

<style scoped>
.indicateurs dt { margin-top: .8rem; }
.indicateurs dd { margin-left: 1.2rem; max-width: 50rem; }
.definition { margin: 1rem 0; }
.definition h3 { margin-top: 0; }
</style>
