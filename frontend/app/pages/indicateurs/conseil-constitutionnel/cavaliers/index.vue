<script setup lang="ts">
// C5 : articles censurés parce qu'ils n'avaient pas leur place dans la loi (cavaliers législatifs, cavaliers
// financiers ou sociaux, règle de l'entonnoir), décisions DC depuis 2010, par législature de la décision
// (définitions du jalon 2 v0.6, § 4). Total en tête, puis les trois catégories, jamais additionnées sans le dire
// (décision du porteur du 11/11/2026). Indicateur de qualité de la procédure législative, hors de H : rangé avec
// le Conseil constitutionnel, pas avec les pages droits et libertés.
const BASE = '/indicateurs/conseil-constitutionnel/cavaliers'
const LEGS = ['13', '14', '15', '16', '17']
const CATEGORIES = [
  { cle: 'cavalier', nom: 'Cavaliers législatifs' },
  { cle: 'cavalier_financier', nom: 'Cavaliers financiers ou sociaux' },
  { cle: 'entonnoir', nom: "Règle de l'entonnoir" },
]
const { data: c5, error } = await useIndicateur('C5', 'legislature')
const { data: legislatures } = await useLegislatures()
exigerDonnees(error)

const libelle = (l: string) => l === '13' ? '13e\n2010–2012' : libelleLegislature(l, legislatures.value)
const n = (l: string, v: string) => nombre(c5.value, l, v)
const p = (l: string, v: string) => pointPart(c5.value, l, v)
// Ligne « Total » (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const somme = (v: string) => LEGS.reduce((t, l) => t + n(l, v), 0)
const partTotale = computed(() => somme('lois_deferees') ? pourcent(somme('lois_avec/total') / somme('lois_deferees')) : '—')
const partLois = (l: string) => { const x = p(l, 'lois_avec/total/part_deferees'); return x ? pourcent(x.part) : '—' }
const totalArticles = computed(() => LEGS.reduce((t, l) => t + n(l, 'articles/total'), 0))
const ouvrir = (i: number) => navigateTo(`${BASE}/${LEGS[i]}`)
// Clic sur le second graphique : la page de la législature s'ouvre sur son second graphique (ancre #part,
// demande du porteur du 14/11/2026)
const ouvrirPart = (i: number) => navigateTo(`${BASE}/${LEGS[i]}#part`)
function choisir(categorie: string) {
  const i = LEGS.findIndex(l => libelle(l) === categorie)
  if (i >= 0) ouvrir(i)
}

useDataset({ nom: () => "Articles censurés parce qu'ils n'avaient pas leur place dans la loi", description: () => 'Articles de lois censurés par le Conseil constitutionnel comme cavaliers législatifs, cavaliers financiers ou sociaux, ou pour la règle de l\'entonnoir, décisions DC depuis 2010, par législature.', csv: '/api/export/indicateurs/C5.csv', methode: () => c5.value?.definition.texte_methode })
useSeoMeta({ title: "Articles censurés parce qu'ils n'avaient pas leur place dans la loi", description: "Cavaliers législatifs, cavaliers financiers ou sociaux et règle de l'entonnoir : articles censurés par le Conseil constitutionnel dans ses décisions DC depuis 2010, par législature." })
</script>

<template>
  <div>
    <FilAriane>
      Cavaliers législatifs
    </FilAriane>
    <h1>Articles censurés parce qu'ils n'avaient pas leur place dans la loi</h1>
    <ReponseIndicateur :date="c5?.date_calcul">
      Depuis 2010, <strong>{{ totalArticles }}</strong> articles de lois ont été censurés par le
      <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>, non pour leur contenu, mais parce qu'ils
      n'avaient pas leur place dans la loi ou y avaient été introduits trop tard.
    </ReponseIndicateur>
    <PredictionsIndicateur code="C6" />

    <h2>Articles censurés, par législature</h2>
    <p class="invite">Cliquez sur une barre pour afficher les années de cette législature.</p>
    <GraphiqueBarres titre="Articles censurés comme cavaliers ou pour la règle de l'entonnoir (total des trois motifs), par législature"
      :categories="LEGS.map(libelle)" :series="[{ nom: 'Articles censurés (total)', valeurs: LEGS.map(l => n(l, 'articles/total')), couleur: 'principale' }]"
      cliquable @choisir="choisir" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-cavaliers" />
    <p class="source">Les législatures n'ont pas la même durée (13e comptée à partir de 2010, 16e de deux ans, 17e en cours)&nbsp;:
      les nombres d'articles ne se comparent pas directement d'une législature à l'autre. La part des lois déférées,
      plus bas, est rapportée au nombre de lois de chaque législature.</p>

    <TableauDefilant id="donnees" class="large" libelle="Articles censurés par législature">
      <caption>Articles censurés parce qu'ils n'avaient pas leur place dans la loi, par législature de la décision</caption>
      <thead><tr><th>Législature</th><th class="nombre">Lois déférées</th><th class="nombre">Articles (total)</th>
        <th v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ c.nom }}</th><th class="nombre">Lois concernées (part des lois déférées)</th></tr></thead>
      <tbody>
        <tr v-for="l in LEGS" :key="l">
          <td><NuxtLink :to="`${BASE}/${l}`">{{ l }}e</NuxtLink></td>
          <td class="nombre">{{ n(l, 'lois_deferees') }}</td><td class="nombre"><strong>{{ n(l, 'articles/total') }}</strong></td>
          <td v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ n(l, `articles/${c.cle}`) }} <span class="source">({{ n(l, `lois_avec/${c.cle}`) }} {{ pl(n(l, `lois_avec/${c.cle}`), 'loi') }})</span></td>
          <td class="nombre">{{ n(l, 'lois_avec/total') }} ({{ partLois(l) }}) <span class="source">{{ marge(p(l, 'lois_avec/total/part_deferees')) }}</span></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 2010</th>
        <td class="nombre">{{ somme('lois_deferees') }}</td><td class="nombre">{{ somme('articles/total') }}</td>
        <td v-for="c in CATEGORIES" :key="c.cle" class="nombre">{{ somme(`articles/${c.cle}`) }} <span class="source">({{ somme(`lois_avec/${c.cle}`) }} {{ pl(somme(`lois_avec/${c.cle}`), 'loi') }})</span></td>
        <td class="nombre">{{ somme('lois_avec/total') }} ({{ partTotale }})</td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Unité&nbsp;: l'article de la loi déférée visé au dispositif de la décision. Entre parenthèses, le nombre
      de lois concernées par chaque motif. Lois déférées&nbsp;: décisions DC sur les lois ordinaires et organiques. La 13e
      législature est comptée à partir du 1er janvier 2010.</p>

    <h2 id="part">Part des lois déférées avec au moins un tel article</h2>
    <!-- Échelle fixe de 0 à 100 % à tous les niveaux, comme l'indicateur 3 (principe 2.6) -->
    <GraphiqueIntervalles titre="Part des lois déférées avec au moins un article censuré comme cavalier ou pour la règle de l'entonnoir, par législature"
      :categories="LEGS.map(libelle)" :max="1" cliquable @choisir="ouvrirPart"
      :series="[{ nom: 'Lois déférées concernées', couleur: 'principale', points: LEGS.map(l => p(l, 'lois_avec/total/part_deferees')) }]" />
    <ActionsGraphique tableau="#donnees" methode="/methodologie#indicateur-cavaliers" />
    <p class="source">Marge à 95&nbsp;% (<Terme slug="marge-d-incertitude">méthode de Wilson</Terme>). La part des cavaliers parmi
      toutes les censures n'est pas encore publiée&nbsp;: les censures pour d'autres motifs ne sont pas encore comptées par
      article.</p>
    <CommentLire>
      <li><Terme slug="cavalier-legislatif">Cavalier législatif</Terme>&nbsp;: disposition sans lien, même indirect, avec le texte déposé (article 45, alinéa 1, de la Constitution). Cavalier financier ou social&nbsp;: disposition étrangère au domaine des lois de finances ou de financement de la sécurité sociale.</li>
      <li><Terme slug="regle-de-l-entonnoir">Règle de l'entonnoir</Terme>&nbsp;: disposition ajoutée après la première lecture sans relation directe avec une disposition encore en discussion.</li>
      <li>Ces motifs sont juridiquement distincts&nbsp;; le total les réunit, et un article relevé pour deux motifs ne compte qu'une fois.</li>
      <li>C'est un indicateur de qualité de la procédure législative, pas d'atteinte aux droits et libertés.</li>
      <li>Le Conseil peut prononcer ces censures de lui-même, sans qu'on les lui demande&nbsp;: l'évolution de sa jurisprudence peut peser sur ces chiffres.</li>
    </CommentLire>
    <PiedIndicateur :indicateur="c5" donnees="fonds CONSTIT (DILA), complété par le site du Conseil constitutionnel" csv="/api/export/indicateurs/C5.csv" />
  </div>
</template>
