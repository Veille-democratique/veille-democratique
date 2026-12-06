<script setup lang="ts">
// Textes du Journal officiel dont le titre emploie un mot du registre des listes (étude du 06/12/2026,
// docs/jalon3/titres-journal-officiel.md ; décision du porteur : liste sans courbe, publiée après relecture).
// Peu de textes par an (0 à 17) : pas de série, pas de comptage annuel. Les titres écartés sont comptés par raison.
import { guillemets } from '#shared/utils/typographie'

interface Mot { liste: string; expression: string; slug: string }
interface Texte { nature: string; numero: string; date: string | null; date_publication: string | null; titre: string; url: string; mots: Mot[] }
interface Ecart { classe: string; raison: string; nombre: number }
interface Titres { textes: Texte[]; ecartes: Ecart[]; a_relire: { identifiant: string }[] }

const { data, error } = await useFetch<Titres>('/api/journal-officiel/titres', { key: 'journal-officiel-titres' })
exigerDonnees(error)

// Titre cité tel que le publie la DILA (data-texte-cite) ; nom de liste avec espaces insécables
const nomGroupe = (l: string) => guillemets(nomGroupeRegistre(l))
const textes = computed(() => data.value?.textes ?? [])
const listesDe = (t: Texte) => [...new Set(t.mots.map(m => m.liste))]
// Listes du registre, de la plus représentée à la moins représentée ; un texte compte dans chacune de ses listes
const listes = computed(() => {
  const n = new Map<string, number>()
  for (const t of textes.value) for (const l of listesDe(t)) n.set(l, (n.get(l) ?? 0) + 1)
  return [...n.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'fr'))
    .map(([liste, nombre]) => ({ liste, nombre, cle: ancreRegistre(liste), nom: nomGroupe(liste) }))
})
const ecartes = computed(() => data.value?.ecartes ?? [])
const totalEcartes = computed(() => ecartes.value.reduce((s, e) => s + e.nombre, 0))
const aRelire = computed(() => data.value?.a_relire.length ?? 0)
// Raisons écrites à la relecture (docs/jalon3/titres-jo-relecture.csv) : majuscule et espace insécable avant « : »
const raison = (e: Ecart) => (e.classe === 'indécis' ? `Sens incertain : ${e.raison}` : e.raison.replace(/^./, c => c.toUpperCase()))
  .replace(/ :/g, '\u00a0:')
const premiere = computed(() => textes.value.at(-1)?.date_publication?.slice(0, 4) ?? '1990')

// Filtre de la liste (modèle G4) : dans l'adresse, nombres cliquables, étiquette retirable
const route = useRoute()
const choisie = computed(() => listes.value.find(l => l.cle === route.query.liste))
const vers = (cle?: string) => ({ query: cle ? { liste: cle } : {}, hash: '#liste' })
const liste = computed(() => choisie.value
  ? textes.value.filter(t => listesDe(t).includes(choisie.value!.liste)) : textes.value)

useSeoMeta({
  title: 'Mots des listes dans les titres du Journal officiel',
  description: "Lois, décrets, arrêtés et autres textes publiés au Journal officiel depuis 1990 dont le titre emploie une expression des listes de mots (vidéoprotection, délinquance, immigration irrégulière…), avec le lien de chacun vers Légifrance.",
})
</script>

<template>
  <div>
    <FilAriane page="Titres du Journal officiel" />
    <h1>Mots des listes dans les titres du Journal officiel</h1>
    <p class="chapo">Les listes de mots comptent des expressions dans les débats du Parlement. Cette page relève les
      textes publiés au Journal officiel (lois, ordonnances, décrets, arrêtés…) dont le titre emploie l'une de ces
      expressions. C'est une liste, sans courbe&nbsp;: d'une année à l'autre, il y a trop peu de textes (de 0 à 17)
      pour en tirer une tendance.</p>
    <p v-if="textes.length">Depuis {{ premiere }}, <strong>{{ nombreFr(textes.length) }}</strong>
      {{ pl(textes.length, 'texte') }} {{ pl(textes.length, 'emploie', 'emploient') }} dans {{ pl(textes.length, 'son', 'leur') }} titre une expression du
      <NuxtLink to="/indicateurs/listes-de-mots/registre">registre des listes</NuxtLink>.</p>

    <h2 id="listes">Textes par liste</h2>
    <p>Un texte dont le titre emploie les mots de plusieurs listes est compté dans chacune.</p>
    <TableauDefilant libelle="Textes par liste">
      <caption>Textes publiés au Journal officiel dont le titre emploie une expression de chaque liste</caption>
      <thead><tr><th>Liste</th><th class="nombre">Textes</th></tr></thead>
      <tbody>
        <tr v-for="l in listes" :key="l.cle">
          <td>{{ l.nom }}</td>
          <td class="nombre"><LienNombre :n="l.nombre" :to="vers(l.cle)" quoi="filtrer la liste" /></td>
        </tr>
      </tbody>
    </TableauDefilant>

    <h2 id="liste">Les textes</h2>
    <p>Du plus récent au plus ancien. Le titre mène au texte sur Légifrance&nbsp;; l'expression, à sa page.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtre appliqué">
      <span>{{ nombreFr(liste.length) }} {{ pl(liste.length, 'texte') }}<template v-if="choisie">&nbsp;; filtre&nbsp;:</template></span>
      <NuxtLink v-if="choisie" :to="vers()" class="filtre" :title="`Retirer le filtre ${choisie.nom}`">
        {{ choisie.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
    </div>
    <ol class="textes">
      <li v-for="t in liste" :key="t.url" class="texte">
        <p data-texte-cite><a :href="t.url" rel="external">{{ t.titre }}</a></p>
        <p class="source"><template v-if="t.date_publication">Publié le {{ dateFr(t.date_publication) }}&nbsp;; </template>
          <template v-for="(m, i) in t.mots" :key="m.slug + m.liste"><template v-if="i">, </template>
            <NuxtLink :to="`/indicateurs/listes-de-mots/expressions/${m.slug}`">«&nbsp;{{ m.expression }}&nbsp;»</NuxtLink>
            ({{ nomGroupe(m.liste).toLowerCase() }})</template></p>
      </li>
    </ol>

    <h2 id="regle">Ce qui est relevé, ce qui est écarté</h2>
    <p>Les titres sont cherchés avec les mêmes motifs que dans les débats, puis chacun est lu. Un titre est publié
      quand il emploie l'expression pour désigner l'objet du texte, y compris dans le nom du dispositif que le texte
      crée ou règle (loi relative à la prévention de la délinquance). Il est écarté quand l'expression a un autre
      sens (Vichy la ville, les déportations de la Seconde Guerre mondiale, l'expulsion d'un locataire), quand le
      texte nomme une personne dans un organisme qui porte le mot dans son nom, ou quand il ne fait que citer le
      titre d'un autre texte. Un titre nouveau n'est publié qu'après avoir été lu.</p>
    <TableauDefilant v-if="ecartes.length" libelle="Titres écartés">
      <caption>Titres trouvés et écartés, par raison ({{ nombreFr(totalEcartes) }} titres)</caption>
      <thead><tr><th>Raison</th><th class="nombre">Titres</th></tr></thead>
      <tbody>
        <tr v-for="e in ecartes" :key="e.classe + e.raison">
          <td>{{ raison(e) }}</td>
          <td class="nombre">{{ nombreFr(e.nombre) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p v-if="aRelire" class="source">{{ nombreFr(aRelire) }} {{ pl(aRelire, 'titre trouvé', 'titres trouvés') }}
      depuis la dernière lecture {{ pl(aRelire, 'attend', 'attendent') }} d'être lu{{ aRelire > 1 ? 's' : '' }}.</p>
    <p class="limite"><strong>Limite&nbsp;:</strong> la liste reprend le titre tel que le publie la DILA, qui met
      parfois à jour celui d'un texte ancien. Le décret n°&nbsp;96-926 du 17&nbsp;octobre 1996 y figure ainsi
      «&nbsp;relatif à la vidéoprotection&nbsp;», un terme entré dans la loi en 2011.</p>

    <CommentLire>
      <li>Le titre d'un texte dit son objet, pas son contenu&nbsp;: un texte qui traite d'un sujet sans employer
        l'expression dans son titre n'est pas relevé.</li>
      <li>Le nombre de textes dépend aussi des habitudes de rédaction&nbsp;: un même sujet peut faire l'objet d'une
        loi et de plusieurs décrets et arrêtés, ou d'un seul texte.</li>
    </CommentLire>

    <p class="source">Données&nbsp;: Journal officiel (fonds JORF de la DILA), Licence ouverte 2.0&nbsp;; liste
      complète&nbsp;: <a href="/api/journal-officiel/titres">données (JSON)</a>.</p>
  </div>
</template>

<style scoped>
.limite { max-width: 50rem; padding: .6rem .8rem; border-left: 3px solid var(--bordure); background: var(--fond-doux); }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.textes { list-style: none; padding: 0; max-width: 50rem; }
.texte { border-top: 1px solid var(--bordure); padding: .6rem 0; }
.texte p { margin: .2rem 0; }
</style>
