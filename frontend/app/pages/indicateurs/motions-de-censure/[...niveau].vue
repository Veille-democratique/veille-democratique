<script setup lang="ts">
// Indicateur 2 : motions de censure. Niveaux : législatures → années parlementaires → motions d'une année
// (niveau année ajouté le 06/11/2026, décision H2 : même structure que le 49.3 et le Conseil constitutionnel).
// URL : /indicateurs/motions-de-censure, …/17, …/17/2024-2025 ; au premier niveau, ?detail=annees : toutes les années
// parlementaires, toutes législatures (demande du porteur du 04/12/2026).
import type { Motion } from '~/composables/useObservatoire'
import { LIBELLE_DESCENDRE, anneesDesLegislatures, clesAnnees, enVueAnnees, libelleAnnee, sansVueAnnees, versVueAnnees } from '~/utils/annees'

definePageMeta({ validate: route => niveauValide(route.params.niveau, 2) })

const BASE = '/indicateurs/motions-de-censure'
const route = useRoute()
const niveau = computed(() => (route.params.niveau as string[] | undefined)?.filter(Boolean) ?? [])
const legislature = computed(() => (niveau.value[0] ? Number(niveau.value[0]) : undefined))
const annee = computed(() => niveau.value[1])
const vueAnnees = computed(() => !legislature.value && enVueAnnees(route))
const { data: i2, error: erreurI2 } = await useIndicateur('I2', 'legislature')
// Total depuis 1958 (indicateur HI, même série que la section « Depuis 1958 ») : réponse et titre de la page principale
// (plan de communication, C1, lot 2, 19/12/2026 : « combien de 49.3 », « combien de motions de censure »). Sans
// réponse de l'API, la phrase est omise (la section « Depuis 1958 » plus bas signale l'erreur).
const { data: hi } = await useIndicateur('HI', 'legislature')
const depuis1958 = (v: string) => (hi.value?.valeurs ?? []).filter(x => x.ventilation === v).reduce((t, x) => t + (x.numerateur ?? 0), 0)
const { data: i2Annees, error: erreurI2Annees } = await useIndicateur('I2', 'legislature_annee')
const { data: legislatures } = await useLegislatures()
const { data: gouvernements } = await useGouvernements()
const { data: motions, error: erreurMotions } = await useFetch<Motion[]>('/api/motions', { query: { legislature }, key: computed(() => `motions-${legislature.value ?? 'toutes'}`) })
exigerDonnees(erreurI2, erreurI2Annees, erreurMotions)
exigerNiveau(() => !annee.value || (motions.value ?? []).some(m => m.annee_parlementaire === annee.value), motions)

// Catégories du niveau affiché (législatures, ou années de la législature)
const niveaux = computed(() => {
  if (vueAnnees.value) {
    const cles = clesAnnees([...anneesDesLegislatures(legislatures.value, LEGISLATURES), ...(i2Annees.value?.valeurs ?? []).map(x => x.periode)], LEGISLATURES)
    return cles.map(c => ({ cle: c, periode: c, libelle: libelleAnnee(c, cles) }))
  }
  if (!legislature.value) return LEGISLATURES.map(l => ({ cle: l, periode: l, libelle: libelleLegislature(l, legislatures.value) }))
  const prefixe = `${legislature.value}/`
  return [...new Set((i2Annees.value?.valeurs ?? []).filter(x => x.periode.startsWith(prefixe)).map(x => x.periode.slice(prefixe.length)))]
    .sort().map(a => ({ cle: a, periode: prefixe + a, libelle: a }))
})
const v = (p: string, x: string) => nombre(legislature.value || vueAnnees.value ? i2Annees.value : i2.value, p, x)
// Ligne « Total » du tableau (relecture œil neuf du 22/11/2026 : éviter les additions au lecteur)
const somme = (x: string) => niveaux.value.reduce((t, n) => t + v(n.periode, x), 0)
const selection = computed(() => (motions.value ?? []).filter(m => !annee.value || m.annee_parlementaire === annee.value))
const votees = computed(() => selection.value.filter(m => m.scrutin))
// Gouvernements en place pendant chaque période du tableau, et pendant la période affichée (phase C)
const gouvCle = (cle: string) => gouvernementsDe(gouvernements.value, legislature.value
  ? bornesPeriode(legislature.value, legislatures.value, cle)
  : bornesPeriode(Number(cle.split('/')[0]), legislatures.value, cle.split('/')[1]))
const gouvPeriode = computed(() => legislature.value
  ? gouvernementsDe(gouvernements.value, bornesPeriode(legislature.value, legislatures.value, annee.value)) : '')
const lien = (cle: string) => `${BASE}/${[...niveau.value, cle].join('/')}`
function choisir(categorie: string) {
  const n = niveaux.value.find(x => x.libelle === categorie)
  if (n) navigateTo(lien(n.cle))
}
const dateReference = computed(() => dateComposition(selection.value[0]?.date_depot, legislature.value, annee.value, legislatures.value))
const parent = computed(() => annee.value ? `${BASE}/${legislature.value}` : legislature.value ? BASE
  : vueAnnees.value ? sansVueAnnees(route) : undefined)
const descendre = computed(() => legislature.value || vueAnnees.value ? undefined : versVueAnnees(route))
const titre = computed(() => annee.value ? `Motions de censure — ${annee.value} (${legislature.value}e législature)`
  : legislature.value ? `Motions de censure — ${legislature.value}e législature` : 'Motions de censure')
const parNiveau = computed(() => legislature.value ? 'par année parlementaire'
  : vueAnnees.value ? 'par année parlementaire, toutes législatures' : 'par législature')
const deposees = computed(() => annee.value || legislature.value ? selection.value.length : LEGISLATURES.reduce((s, l) => s + v(l, 'deposees'), 0))
const adoptees = computed(() => annee.value || legislature.value
  ? selection.value.filter(m => m.scrutin?.sort === 'adopté').length : LEGISLATURES.reduce((s, l) => s + v(l, 'adoptees'), 0))

useDataset({ nom: () => titre.value, description: () => `Motions de censure : ${deposees.value} ${pl(deposees.value, 'déposée')}, ${adoptees.value} ${pl(adoptees.value, 'adoptée')} ; voix et seuils lus dans les scrutins de l'Assemblée nationale.`, csv: '/api/export/motions.csv', methode: () => i2.value?.definition.texte_methode })
const principale = computed(() => !legislature.value && !annee.value)
const motions1958 = computed(() => depuis1958('motions_alinea_2') + depuis1958('motions_alinea_3'))
useSeoMeta({
  title: () => principale.value ? 'Motions de censure : combien depuis 1958 ? Liste et résultats des votes' : titre.value,
  description: () => `${deposees.value} ${pl(deposees.value, 'motion')} de censure ${pl(deposees.value, 'déposée')}, ${adoptees.value} ${pl(adoptees.value, 'adoptée')}${principale.value ? ' depuis juin 2017' : ''}${principale.value && motions1958.value ? ` ; ${motions1958.value} depuis 1958, dont ${depuis1958('motions_adoptees')} ${pl(depuis1958('motions_adoptees'), 'adoptée')}` : ''} — voix et seuils lus dans les scrutins de l'Assemblée nationale.`,
})
const libelleRattachement: Record<string, string> = { structurel: 'lu dans la source', vote_ref: 'référence de scrutin', sequentiel: 'ordre chronologique', dossier_date: 'dossier et date', sans_objet: '—' }
</script>

<template>
  <div class="graphique-premier">
    <FilAriane>
      <NuxtLink :to="BASE">Motions de censure</NuxtLink>
      <template v-if="legislature"> › <NuxtLink :to="`${BASE}/${legislature}`">{{ legislature }}e législature</NuxtLink></template>
      <template v-if="annee"> › {{ annee }}</template>
    </FilAriane>
    <h1>{{ titre }}</h1>
    <ReponseIndicateur :date="i2?.date_calcul" page="motions-de-censure" :legislature="legislature">
      {{ periodeAffichee(legislature, annee) }}, <strong>{{ deposees }}</strong> {{ pl(deposees, 'motion') }} de censure
      {{ pl(deposees, 'a', 'ont') }} été {{ pl(deposees, 'déposée') }} à l'Assemblée nationale, et <strong>{{ adoptees }}</strong>
      {{ pl(adoptees, 'adoptée') }}.
      <template v-if="principale && motions1958">Depuis 1958&nbsp;: <strong>{{ motions1958 }}</strong>&nbsp;motions de censure,
        dont <strong>{{ depuis1958('motions_adoptees') }}</strong>&nbsp;{{ pl(depuis1958('motions_adoptees'), 'adoptée') }}.</template>
    </ReponseIndicateur>
    <AvisSourceFigee court page="motions-de-censure" :legislature="legislature" />
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <div class="grille"><section id="graphique" aria-label="Graphique">
      <template v-if="!annee">
        <p class="invite">Cliquez sur une barre pour voir la liste.</p>
        <GraphiqueBarres :titre="`Motions de censure déposées ${parNiveau}`" :categories="niveaux.map(n => n.libelle)" cliquable @choisir="choisir"
          :series="[{ nom: 'Spontanées (al. 2)', valeurs: niveaux.map(n => v(n.periode, 'deposees_alinea_2')), couleur: 'secondaire' },
                    { nom: 'Provoquées par un 49.3 (al. 3)', valeurs: niveaux.map(n => v(n.periode, 'deposees_alinea_3')), couleur: 'principale' }]" />
      </template>
      <GraphiqueSeuil v-else :titre="`Voix pour et seuil d'adoption — motions votées en ${annee}`" :etiquettes="votees.map(m => dateCourte(m.scrutin!.date))" :pour="votees.map(m => m.scrutin!.pour)"
        :seuils="votees.map(m => m.scrutin!.seuil)" :adoptees="votees.map(m => m.scrutin!.sort === 'adopté')" />
      <p v-if="gouvPeriode" class="source">Gouvernements de la période&nbsp;: {{ gouvPeriode }}.</p>
      <ActionsGraphique :descendre="descendre" :descendre-libelle="LIBELLE_DESCENDRE" :parent="parent" :tableau="annee ? '#detail' : '#donnees'" methode="/methodologie#indicateur-motions-de-censure" />
    </section><aside><CompositionContexte :date="dateReference" /></aside></div>

    <AvisSourceFigee page="motions-de-censure" :legislature="legislature" />
    <MesureIndicateur v-if="!legislature" code="G2" />

    <TableauDefilant v-if="!annee" id="donnees" :libelle="`Motions de censure ${parNiveau}`">
      <caption>Motions de censure {{ parNiveau }}</caption>
      <thead><tr><th>{{ legislature || vueAnnees ? 'Année parlementaire' : 'Législature' }}</th><th class="nombre serie-secondaire"><span class="pastille-serie" aria-hidden="true" />Spontanées</th><th class="nombre serie-principale"><span class="pastille-serie" aria-hidden="true" />Provoquées</th><th class="nombre">Déposées</th><th class="nombre">Votées</th><th class="nombre">Adoptées</th><th>Gouvernements</th></tr></thead>
      <tbody>
        <tr v-for="n in niveaux" :key="n.cle">
          <td><NuxtLink :to="lien(n.cle)">{{ legislature ? n.cle : `${n.cle}e` }}</NuxtLink></td>
          <td class="nombre serie-secondaire">{{ v(n.periode, 'deposees_alinea_2') }}</td><td class="nombre serie-principale">{{ v(n.periode, 'deposees_alinea_3') }}</td>
          <td class="nombre">{{ v(n.periode, 'deposees_alinea_2') + v(n.periode, 'deposees_alinea_3') }}</td>
          <td class="nombre">{{ v(n.periode, 'votees') }}</td><td class="nombre">{{ v(n.periode, 'adoptees') }}</td><td>{{ gouvCle(n.cle) }}</td>
        </tr>
      </tbody>
      <tfoot v-if="niveaux.length > 1"><tr><th scope="row">Total</th>
        <td class="nombre">{{ somme('deposees_alinea_2') }}</td><td class="nombre">{{ somme('deposees_alinea_3') }}</td>
        <td class="nombre">{{ somme('deposees_alinea_2') + somme('deposees_alinea_3') }}</td>
        <td class="nombre">{{ somme('votees') }}</td><td class="nombre">{{ somme('adoptees') }}</td><td /></tr></tfoot>
    </TableauDefilant>

    <template v-if="legislature">
      <h2 id="detail">Liste des motions</h2>
      <TableauDefilant class="large" libelle="Liste des motions">
        <caption>Motions de censure {{ annee ? `déposées en ${annee}` : `de la ${legislature}e législature` }}</caption>
        <thead><tr><th>Dépôt</th><th>Gouvernement</th><th class="nombre">Sièges des groupes non déclarés d'opposition</th><th>Type</th><th>Vote</th><th class="nombre">Pour</th><th class="nombre">Seuil</th><th class="nombre">Manque</th><th>Issue</th><th>Rattachement du scrutin</th><th>Source</th></tr></thead>
        <tbody>
          <tr v-for="m in selection" :key="m.source.identifiant">
            <td class="date">{{ dateCourte(m.date_depot) }}</td><td>{{ m.gouvernement ?? '—' }}</td>
            <td class="nombre">{{ horsOpposition(m) }}</td><td>{{ m.alinea === 3 ? '49.3 (al. 3)' : 'Spontanée (al. 2)' }}</td>
            <td class="date"><a v-if="m.scrutin?.url" :href="m.scrutin.url" rel="external" :title="`Scrutin n° ${m.scrutin.numero} sur le site de l'Assemblée`">{{ dateCourte(m.scrutin.date) }}</a><span v-else>non votée</span></td>
            <td class="nombre">{{ m.scrutin?.pour ?? '—' }}</td><td class="nombre">{{ m.scrutin?.seuil ?? '—' }}</td>
            <td class="nombre">{{ m.scrutin?.ecart_au_seuil != null ? Math.max(m.scrutin.ecart_au_seuil, 0) : '—' }}</td>
            <td>{{ m.scrutin ? (m.scrutin.sort === 'adopté' ? 'Adoptée' : 'Rejetée') : '—' }}</td>
            <td class="source">{{ libelleRattachement[m.rattachement_scrutin] }}</td>
            <CelluleSource :source="m.source" />
          </tr>
        </tbody>
      </TableauDefilant>
    </template>

    <Depuis1958 v-if="!legislature" quoi="motions" />

    <CommentLire>
      <li>Une <Terme slug="motion-de-censure">motion de censure</Terme> est déposée soit à l'initiative des députés (article 49, alinéa 2), soit en réponse à un <Terme slug="article-49-alinea-3">engagement de responsabilité</Terme> du Gouvernement (alinéa 3).</li>
      <li>Elle n'est adoptée que si elle réunit la majorité absolue des membres de l'Assemblée&nbsp;; le seuil est lu dans chaque scrutin, jamais fixé à l'avance.</li>
      <li>Une motion adoptée renverse le Gouvernement.</li>
      <li>Une motion déposée n'est pas toujours votée&nbsp;: quand une motion est adoptée, le Gouvernement tombe et les autres motions déposées sur le même texte ne sont pas mises aux voix. C'est le cas d'une motion déposée le 2&nbsp;décembre 2024 sur le projet de loi de financement de la sécurité sociale pour 2025&nbsp;: une autre motion, déposée le même jour, a été adoptée le 4&nbsp;décembre 2024.</li>
      <li>Gouvernement en place au dépôt de la motion, tel que l'Assemblée le publie. Sièges des groupes non déclarés d'opposition&nbsp;: députés des groupes que l'Assemblée publie comme «&nbsp;majoritaire&nbsp;» ou «&nbsp;minoritaire&nbsp;» (article 19 de son règlement), à cette date. L'Assemblée ne publie pas ces positions pour la 17e législature&nbsp;: rien n'est déduit.</li>
      <li>Depuis 1958&nbsp;: avant 2017, la série vient de la liste tenue par l'Assemblée sur son site, lue telle qu'elle est écrite. Une motion y est adoptée quand ses voix pour atteignent la majorité requise. Avant 2017, une seule l'a été, le 4 octobre 1962.</li>
      <li>Pour la 15e législature, les données de l'Assemblée relient mal les motions à leur engagement&nbsp;: le rattachement est fait par dossier et par date.</li>
    </CommentLire>
    <PiedIndicateur :indicateur="i2" donnees="dossiers législatifs et scrutins de l'Assemblée nationale" csv="/api/export/motions.csv" />
  </div>
</template>
