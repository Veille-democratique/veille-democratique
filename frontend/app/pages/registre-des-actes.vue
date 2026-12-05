<script setup lang="ts">
// Registre des actes qui changent les règles (étude du 05/12/2026, docs/synthese/etude-registre-actes.md ;
// réponses du porteur du 05/12 : critère « texte modifié » strict, liste de 12 textes, décrets hors registre,
// depuis 1990). Une liste, pas un indicateur : ni score, ni importance, ni qualification. Le registre dit qu'un
// acte touche une matière choisie d'avance, et cite la phrase qui la change.
import { guillemets } from '#shared/utils/typographie'

interface Resume { annee: number; nature: Nature; textes: string[] }
interface Modification { texte: string; article: string; phrase: string; url: string }
interface Decision { numero: string; date: string; issue: string; url: string }
interface Acte {
  nature: Nature; numero: string; date: string | null; date_publication: string | null; titre: string; url: string
  modifications: Modification[]; decisions: Decision[]
}
type Nature = 'LOI_CONSTIT' | 'LOI_ORGANIQUE' | 'LOI' | 'ORDONNANCE'

// Liste fixée le 05/12/2026 : mêmes clés et libellés que donnees/actes.py (CIBLES) et ModificationActe.Cible
const TEXTES: Record<string, string> = {
  '58-1067': 'ordonnance n° 58-1067 (Conseil constitutionnel)',
  '2011-333': 'loi organique n° 2011-333 (Défenseur des droits)',
  '2017-55': 'loi n° 2017-55 (autorités administratives et publiques indépendantes)',
  'code-electoral': 'code électoral',
  '88-227': 'loi n° 88-227 (transparence financière de la vie politique)',
  'csi': 'code de la sécurité intérieure',
  '55-385': "loi n° 55-385 (état d'urgence)",
  '1901': "loi du 1er juillet 1901 (contrat d'association)",
  '1881-reunions': 'loi du 30 juin 1881 (liberté de réunion)',
  '1881-presse': 'loi du 29 juillet 1881 (liberté de la presse)',
  '86-1067': 'loi n° 86-1067 (liberté de communication)',
  '78-17': 'loi n° 78-17 (informatique, fichiers et libertés)',
}
const NATURES: { cle: Nature; nom: string; pluriel: string; couleur: CouleurDonnee }[] = [
  { cle: 'LOI_CONSTIT', nom: 'loi constitutionnelle', pluriel: 'Lois constitutionnelles', couleur: 'cat1' },
  { cle: 'LOI_ORGANIQUE', nom: 'loi organique', pluriel: 'Lois organiques', couleur: 'cat2' },
  { cle: 'LOI', nom: 'loi', pluriel: 'Lois', couleur: 'cat3' },
  { cle: 'ORDONNANCE', nom: 'ordonnance', pluriel: 'Ordonnances', couleur: 'cat4' },
]
const nomNature = (n: Nature) => NATURES.find(x => x.cle === n)?.nom ?? n

const { data: resume, error: e1 } = await useFetch<Resume[]>('/api/registre-actes/resume', { key: 'registre-actes-resume' })
exigerDonnees(e1)

const DEBUT = 1990
const ANNEE_EN_COURS = Number(aujourdhuiParis().slice(0, 4))
const annees = Array.from({ length: ANNEE_EN_COURS - DEBUT + 1 }, (_, i) => String(DEBUT + i))
const actes = computed(() => resume.value ?? [])
const compte = (f: (r: Resume) => boolean) => actes.value.filter(f).length
const parAnnee = (a: string, n?: Nature) => compte(r => String(r.annee) === a && (!n || r.nature === n))
const parTexte = (t: string, depuis?: number) => compte(r => r.textes.includes(t) && (!depuis || r.annee >= depuis))
const parNature = (n: Nature) => compte(r => r.nature === n)
const SERIES = computed(() => NATURES.map(n => ({ nom: n.pluriel, valeurs: annees.map(a => parAnnee(a, n.cle)), couleur: n.couleur })))
const textesParCompte = computed(() => Object.keys(TEXTES).sort((a, b) => parTexte(b) - parTexte(a)))
const derniere = computed(() => String(actes.value.filter(r => r.annee < ANNEE_EN_COURS).at(0)?.annee ?? ''))

// ---------- Filtres de la liste (modèle G4) : dans l'adresse, nombres et barres cliquables, étiquettes retirables
interface Filtres { annee?: string; depuis?: string; texte?: string; nature?: Nature; page?: string }
const route = useRoute()
const q = (k: string) => typeof route.query[k] === 'string' ? route.query[k] as string : undefined
const filtres = computed<Filtres>(() => ({
  annee: annees.find(a => a === q('annee')),
  depuis: annees.find(a => a === q('depuis')),
  texte: Object.keys(TEXTES).find(t => t === q('texte')),
  nature: NATURES.find(n => n.cle === q('nature'))?.cle,
  page: /^[2-9]$|^[1-9]\d+$/.test(q('page') ?? '') ? q('page') : undefined,
}))
const vers = (f: Filtres) => ({ query: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), hash: '#liste' })
const actifs = computed(() => {
  const f = { ...filtres.value, page: undefined }
  const res: { nom: string; sans: Filtres }[] = []
  if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
  if (f.depuis) res.push({ nom: `depuis ${f.depuis}`, sans: { ...f, depuis: undefined } })
  if (f.texte) res.push({ nom: TEXTES[f.texte]!, sans: { ...f, texte: undefined } })
  if (f.nature) res.push({ nom: NATURES.find(n => n.cle === f.nature)!.pluriel.toLowerCase(), sans: { ...f, nature: undefined } })
  return res
})
// Sans filtre, la liste montre la dernière année avec des actes : le registre entier, phrases citées comprises,
// pèserait trop lourd dans la page (comme la liste des ordonnances, une année à la fois)
const parDefaut = computed(() => actifs.value.length ? undefined : String(actes.value.at(0)?.annee ?? ''))
// Pages de 50 textes (API) : nombre de textes de la liste compté sur le résumé, mêmes règles que l'API
const TAILLE_PAGE = 50
const nombreListe = computed(() => {
  const f = filtres.value
  const annee = f.annee ?? parDefaut.value
  return compte(r => (!annee || String(r.annee) === annee) && (!f.depuis || String(r.annee) >= f.depuis)
    && (!f.nature || r.nature === f.nature) && (!f.texte || r.textes.includes(f.texte)))
})
const pages = computed(() => Array.from({ length: Math.ceil(nombreListe.value / TAILLE_PAGE) }, (_, i) => String(i + 1)))
const pageCourante = computed(() => filtres.value.page ?? '1')
const versPage = (p: string) => vers({ ...filtres.value, page: p === '1' ? undefined : p })
const requete = computed(() => {
  const f = filtres.value
  return Object.fromEntries(Object.entries({ ...f, annee: f.annee ?? parDefaut.value }).filter(([, v]) => v))
})
const { data: liste, error: e2 } = await useFetch<Acte[]>('/api/registre-actes',
  { query: requete, key: computed(() => `registre-actes-${JSON.stringify(requete.value)}`) })
exigerDonnees(e2)

let anneeCliquee: string | undefined
function choisirAnnee(a: string) { anneeCliquee = a }
function choisirSerie(s: string) { navigateTo(vers({ annee: anneeCliquee, nature: NATURES.find(n => n.pluriel === s)?.cle })) }

const titreActe = (a: Acte) => `${nomNature(a.nature).replace(/^./, c => c.toUpperCase())} n° ${a.numero}${a.date ? ` du ${dateFr(a.date)}` : ''}`
const cite = (m: Modification) => guillemets(`« ${m.phrase} »`)

useSeoMeta({ title: 'Registre des actes qui changent les règles', description: "Lois constitutionnelles et organiques, lois et ordonnances qui modifient un texte d'une liste fixée d'avance (code électoral, code de la sécurité intérieure, loi de 1881 sur la presse…), publiées au Journal officiel depuis 1990, avec la phrase qui modifie chaque texte." })
</script>

<template>
  <div>
    <FilAriane page="Registre des actes qui changent les règles" />
    <h1>Registre des actes qui changent les règles</h1>
    <p class="chapo">Les séries du site comptent des usages répétés&nbsp;; un changement des règles se fait souvent par
      un seul texte, qui ne fait bouger aucune série. Ce registre relève, depuis 1990, les textes qui modifient les
      règles de quelques matières choisies d'avance, et cite la phrase qui les modifie. Il ne dit pas qu'un acte est
      important, ni dans quel sens il change les règles.</p>
    <p>Depuis 1990, <strong>{{ nombreFr(actes.length) }}</strong> textes sont inscrits&nbsp;:
      <template v-for="(n, i) in NATURES" :key="n.cle"><template v-if="i">{{ i === NATURES.length - 1 ? ' et ' : ', ' }}</template><LienNombre :n="parNature(n.cle)" :to="vers({ nature: n.cle })" quoi="filtrer la liste" />&nbsp;{{ n.pluriel.toLowerCase() }}</template><template v-if="derniere">,
        dont <strong>{{ parAnnee(derniere) }}</strong> en {{ derniere }}</template>.</p>

    <h2 id="regle">Ce qui est inscrit</h2>
    <p>Est inscrit tout texte publié au Journal officiel depuis le 1er&nbsp;janvier 1990 qui est&nbsp;:</p>
    <ol>
      <li>une loi constitutionnelle&nbsp;;</li>
      <li>une loi organique&nbsp;;</li>
      <li>une loi ou une ordonnance dont un article modifie l'un des textes de la liste ci-dessous. Le texte de la
        liste doit être nommé dans la phrase qui le modifie («&nbsp;Le code électoral est ainsi modifié&nbsp;»,
        «&nbsp;L'article&nbsp;3 de la loi n°&nbsp;55-385 … est complété&nbsp;»), et pas seulement cité ailleurs dans l'article.</li>
    </ol>
    <p>La liste a été fixée le 5&nbsp;décembre 2026, avant de compter les textes&nbsp;: saisine et nomination des
      contre-pouvoirs, police administrative, droit électoral, libertés d'association, de réunion et de la presse,
      surveillance. Toute modification de la liste sera datée et s'appliquera à toute la période. Les décrets ne
      sont pas inscrits&nbsp;; les plus marquants ont leur page&nbsp;: <NuxtLink to="/indicateurs/dissolutions">dissolutions</NuxtLink>,
      <NuxtLink to="/indicateurs/regimes-exception">régimes d'exception</NuxtLink>.</p>
    <p class="limite"><strong>Limite&nbsp;:</strong> un acte qui change les règles par un texte à part, sans modifier
      un texte de la liste, n'est pas inscrit. Par exemple, une loi qui reporte des élections sans modifier le code
      électoral, ou la loi du 23&nbsp;mars 2020 qui crée l'état d'urgence sanitaire dans le code de la santé
      publique.</p>

    <h2>Textes inscrits, par année de publication</h2>
    <p class="invite">Cliquez sur une barre, ou sur un nombre des tableaux, pour afficher les textes qu'il compte.</p>
    <GraphiqueBarres titre="Textes inscrits au registre, par année de publication au Journal officiel et par nature, depuis 1990"
      :categories="annees" :series="SERIES" cliquable @choisir="choisirAnnee" @choisir-serie="choisirSerie" />
    <ActionsGraphique tableau="#donnees" methode="#regle" />
    <p class="source">L'année {{ ANNEE_EN_COURS }} est en cours.</p>

    <TableauDefilant id="donnees" libelle="Textes inscrits par année">
      <caption>Textes inscrits au registre, par année de publication et par nature</caption>
      <thead><tr><th>Année</th><th class="nombre">Textes</th><th v-for="n in NATURES" :key="n.cle" class="nombre">{{ n.pluriel }}</th></tr></thead>
      <tbody>
        <tr v-for="a in [...annees].reverse()" :key="a">
          <td>{{ a }}<span v-if="a === String(ANNEE_EN_COURS)" class="source"> (en cours)</span></td>
          <td class="nombre"><strong><LienNombre :n="parAnnee(a)" :to="vers({ annee: a })" quoi="filtrer la liste" /></strong></td>
          <td v-for="n in NATURES" :key="n.cle" class="nombre"><LienNombre :n="parAnnee(a, n.cle)" :to="vers({ annee: a, nature: n.cle })" quoi="filtrer la liste" /></td>
        </tr>
      </tbody>
      <tfoot><tr><th scope="row">Total depuis 1990</th><td class="nombre"><LienNombre :n="actes.length" :to="vers({ depuis: '1990' })" quoi="filtrer la liste" /></td>
        <td v-for="n in NATURES" :key="n.cle" class="nombre"><LienNombre :n="parNature(n.cle)" :to="vers({ nature: n.cle })" quoi="filtrer la liste" /></td></tr></tfoot>
    </TableauDefilant>

    <h2 id="textes">Textes de la liste, et lois et ordonnances qui les modifient</h2>
    <p>Un même acte peut modifier plusieurs textes de la liste&nbsp;: il est compté dans chacun. Les lois
      constitutionnelles et organiques ne sont comptées ici que si elles modifient un texte de la liste.</p>
    <TableauDefilant libelle="Actes par texte modifié">
      <caption>Actes qui modifient chaque texte de la liste, depuis 1990 et depuis 2000</caption>
      <thead><tr><th>Texte modifié</th><th class="nombre">Depuis 1990</th><th class="nombre">Depuis 2000</th></tr></thead>
      <tbody>
        <tr v-for="t in textesParCompte" :key="t">
          <td>{{ TEXTES[t] }}</td>
          <td class="nombre"><LienNombre :n="parTexte(t)" :to="vers({ texte: t })" quoi="filtrer la liste" /></td>
          <td class="nombre"><LienNombre :n="parTexte(t, 2000)" :to="vers({ texte: t, depuis: '2000' })" quoi="filtrer la liste" /></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">Le code de la sécurité intérieure existe depuis 2012&nbsp;: auparavant, ses règles étaient
      dans d'autres textes, hors de la liste.</p>

    <h2 id="liste">Les textes inscrits</h2>
    <p>Du plus récent au plus ancien. Le numéro mène au texte publié au Journal officiel, l'article à l'article qui
      modifie&nbsp;; la phrase est citée telle quelle. Pour une loi, la décision du Conseil constitutionnel est
      indiquée s'il en a rendu une avant la promulgation.</p>
    <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
      <span>{{ nombreListe }} {{ pl(nombreListe, 'texte') }}<template v-if="actifs.length">&nbsp;; filtres&nbsp;:</template><template v-else>, année {{ parDefaut }} (la plus récente)&nbsp;; cliquez sur un nombre pour en afficher d'autres</template></span>
      <NuxtLink v-for="a in actifs" :key="a.nom" :to="vers(a.sans)" class="filtre" :title="`Retirer le filtre ${a.nom}`">
        {{ a.nom }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      <NuxtLink v-if="actifs.length" :to="vers({})">Retirer les filtres</NuxtLink>
    </div>
    <nav v-if="pages.length > 1" class="pages" aria-label="Pages de la liste">Page&nbsp;:
      <NuxtLink v-for="p in pages" :key="p" :to="versPage(p)" :aria-current="p === pageCourante ? 'page' : undefined">{{ p }}</NuxtLink>
      <span class="source">(50 textes par page)</span></nav>
    <ol class="actes">
      <li v-for="a in liste ?? []" :key="a.url" class="acte">
        <p class="entete"><a :href="a.url" rel="external"><strong>{{ titreActe(a) }}</strong></a>
          <span v-if="a.date_publication" class="source"> (publiée le {{ dateFr(a.date_publication) }})</span></p>
        <p class="titre">{{ a.titre }}</p>
        <ul v-if="a.modifications.length" class="modifications">
          <li v-for="m in a.modifications" :key="m.url + m.texte"><strong>{{ TEXTES[m.texte] ?? m.texte }}</strong>,
            <a :href="m.url" rel="external">article {{ m.article }}</a>&nbsp;: {{ cite(m) }}</li>
        </ul>
        <p v-else class="source">Inscrite par nature ({{ nomNature(a.nature) }}).</p>
        <p v-for="d in a.decisions" :key="d.numero" class="source">Conseil constitutionnel&nbsp;:
          <a :href="d.url" rel="external">décision n°&nbsp;{{ d.numero }} du {{ dateFr(d.date) }}</a>, {{ d.issue.toLowerCase() }}.</p>
      </li>
    </ol>

    <nav v-if="pages.length > 1" class="pages" aria-label="Pages de la liste, bas de liste">Page&nbsp;:
      <NuxtLink v-for="p in pages" :key="p" :to="versPage(p)" :aria-current="p === pageCourante ? 'page' : undefined">{{ p }}</NuxtLink></nav>

    <CommentLire>
      <li>Le registre dit quand et par quel texte les règles de ces matières ont changé. Il ne dit ni le sens du
        changement (une loi peut étendre ou restreindre une liberté), ni son importance, ni son application&nbsp;:
        chaque inscription mène à l'article qui modifie.</li>
      <li>Une loi générale qui modifie un article d'un texte de la liste en passant est inscrite, comme une loi
        consacrée à la matière&nbsp;: la phrase citée permet de juger.</li>
      <li>Le nombre de textes varie avec les codifications (le code de la sécurité intérieure, créé en 2012), les
        transpositions du droit européen, les lois «&nbsp;portant diverses dispositions&nbsp;» et le calendrier
        électoral (le code électoral est modifié avant chaque scrutin).</li>
    </CommentLire>

    <p class="source">Données&nbsp;: Journal officiel (fonds JORF de la DILA), Licence ouverte 2.0. Liste complète,
      une ligne par texte modifié&nbsp;: <a href="/api/export/registre-actes.csv">télécharger (CSV)</a>.</p>
  </div>
</template>

<style scoped>
.limite { max-width: 50rem; padding: .6rem .8rem; border-left: 3px solid var(--bordure); background: var(--fond-doux); }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.pages { display: flex; flex-wrap: wrap; gap: .2rem .6rem; align-items: center; margin: .6rem 0; }
.pages a[aria-current] { font-weight: 600; text-decoration: none; color: var(--encre); }
.actes { list-style: none; padding: 0; max-width: 50rem; }
.acte { border-top: 1px solid var(--bordure); padding: .6rem 0; }
.acte p { margin: .2rem 0; }
.titre { color: var(--encre-douce); }
.modifications { margin: .3rem 0; padding-left: 1.2rem; }
.modifications li { margin: .25rem 0; }
</style>
