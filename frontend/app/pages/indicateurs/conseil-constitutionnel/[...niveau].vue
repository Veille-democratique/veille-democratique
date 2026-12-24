<script setup lang="ts">
// Indicateur 3 : décisions DC sur les lois. Niveaux : législatures → années parlementaires → décisions d'une année.
// Chaque niveau a sa propre URL : /indicateurs/conseil-constitutionnel, …/17, …/17/2024-2025.
// Les deux graphiques (issues, part des censures) suivent le même niveau : un clic sur l'un ou l'autre descend,
// la flèche « remonter » remonte les deux (demande du porteur du 05/11/2026).
// Traités (article 54) et règlements des assemblées : page « autres décisions », hors taux (décision du 01/11/2026).
// Au premier niveau, ?detail=annees : toutes les années parlementaires, toutes législatures (demande du 04/12/2026).
import type { Decision } from '~/composables/useObservatoire'
import { LIBELLE_DESCENDRE, clesAnnees, enVueAnnees, libelleAnnee, sansVueAnnees, versVueAnnees } from '~/utils/annees'

definePageMeta({ validate: route => niveauValide(route.params.niveau, 2) })

const BASE = '/indicateurs/conseil-constitutionnel'
const route = useRoute()
const niveau = computed(() => (route.params.niveau as string[] | undefined)?.filter(Boolean) ?? [])
const legislature = computed(() => (niveau.value[0] ? Number(niveau.value[0]) : undefined))
const annee = computed(() => niveau.value[1])
const vueAnnees = computed(() => !legislature.value && enVueAnnees(route))
const denominateur = ref<'deferees' | 'promulguees'>('deferees')
const { data: i3, error: erreurI3 } = await useIndicateur('I3', 'legislature')
// Années DANS la législature (« 17/2023-2024 ») : une année à cheval sur deux législatures n'y compte que sa part
const { data: i3Annees, error: erreurI3Annees } = await useIndicateur('I3', 'legislature_annee')
// Sessions dans la législature (« 17/2024-2025/ordinaire ») : niveau année (décision H11 du 06/11/2026)
const { data: i3Sessions, error: erreurI3Sessions } = await useIndicateur('I3', 'legislature_session')
const { data: legislatures } = await useLegislatures()
const { data: decisions, error: erreurDecisions } = await useFetch<Decision[]>('/api/decisions', {
  query: { legislature }, key: computed(() => `decisions-${legislature.value ?? 'toutes'}`), immediate: !!legislature.value,
})
// Dispositions censurées puis adoptées de nouveau (fiche 4, réponses du porteur du 30/11/2026 : liste dans
// cette page, au premier niveau) ; filtre « reprise » dans l'adresse, étiquette retirable
interface Reprise { numero: string; date: string; titre: string; url: string; statut: 'jugee' | 'invoquee'; phrase: string; decisions_citees: string[] }
const { data: reprises, error: erreurReprises } = await useFetch<Reprise[]>('/api/conseil-constitutionnel/reprises',
  { key: 'reprises-censures' })
exigerDonnees(erreurI3, erreurI3Annees, erreurI3Sessions, erreurDecisions, erreurReprises)
const filtreReprise = computed(() => (['jugee', 'invoquee'] as const).find(x => x === route.query.reprise))
const NOMS_REPRISE = { jugee: 'reprises jugées contraires', invoquee: 'reprises invoquées et écartées' } as const
const repriseVers = (statut?: Reprise['statut']) => ({ query: statut ? { reprise: statut } : {}, hash: '#reprises' })
const toutesReprises = computed(() => reprises.value ?? [])
const reprisesListe = computed(() => toutesReprises.value.filter(x => !filtreReprise.value || x.statut === filtreReprise.value))
const nbReprises = (statut: Reprise['statut']) => toutesReprises.value.filter(x => x.statut === statut).length
exigerNiveau(() => !annee.value || (i3Annees.value?.valeurs ?? []).some(x => x.periode === `${legislature.value}/${annee.value}`), i3Annees)

// Catégories du niveau affiché : clé dans l'URL, période de l'indicateur, libellé du graphique
const source = computed(() => annee.value ? i3Sessions.value : legislature.value || vueAnnees.value ? i3Annees.value : i3.value)
const v = (periode: string, x: string) => nombre(source.value, periode, x)
// Période sans décision (lois promulguées seulement) : gardée, avec la mention « aucune décision » (décision H12)
const avecMention = (n: { cle: string; periode: string; libelle: string }) =>
  ({ ...n, libelle: v(n.periode, 'deferees') ? n.libelle : `${n.libelle}\n(aucune décision)` })
const niveaux = computed(() => {
  if (vueAnnees.value) {
    const cles = clesAnnees((i3Annees.value?.valeurs ?? []).filter(x => x.ventilation === 'deferees' || x.ventilation === 'lois_promulguees')
      .map(x => x.periode), LEGISLATURES)
    return cles.map(c => avecMention({ cle: c, periode: c, libelle: libelleAnnee(c, cles) }))
  }
  if (!legislature.value) return LEGISLATURES.map(l => avecMention({ cle: l, periode: l, libelle: libelleLegislature(l, legislatures.value) }))
  const prefixe = annee.value ? `${legislature.value}/${annee.value}/` : `${legislature.value}/`
  const cles = [...new Set((source.value?.valeurs ?? []).filter(x => x.periode.startsWith(prefixe)
    && (x.ventilation === 'deferees' || x.ventilation === 'lois_promulguees')).map(x => x.periode.slice(prefixe.length)))].sort()
  const ordre = annee.value ? cles.reverse() : cles // années croissantes ; sessions : ordinaire (octobre-juin) puis extraordinaire
  return ordre.map(c => avecMention({ cle: c, periode: prefixe + c, libelle: annee.value ? `Session ${c}` : c }))
})
const nomCourt = (cle: string) => annee.value ? `Session ${cle}` : legislature.value ? cle
  : vueAnnees.value ? libelleAnnee(cle, niveaux.value.map(n => n.cle)) : `${cle}e`
const somme = (x: string) => niveaux.value.reduce((t, n) => t + v(n.periode, x), 0)
const part = (p: string) => v(p, denominateur.value === 'deferees' ? 'part_censures_deferees' : 'part_censures_promulguees')
// Part sur l'ensemble du tableau : censures / dénominateur choisi, comme la réponse en tête
const partTotale = computed(() => {
  const d = somme(denominateur.value === 'deferees' ? 'deferees' : 'lois_promulguees')
  return d ? pourcent(somme('censures') / d) : '—'
})
const lien = (cle: string) => `${BASE}/${[...niveau.value, cle].join('/')}`
function choisir(categorie: string) {
  if (annee.value) return
  const n = niveaux.value.find(x => x.libelle === categorie)
  if (n) navigateTo(lien(n.cle))
}

const lois = computed(() => (decisions.value ?? []).filter(d => (d.nature === 'DC03' || d.nature === 'DC04')
  && (!annee.value || d.annee_parlementaire === annee.value)))
// Titres sur un même modèle pour les trois indicateurs (décision H1 du 06/11/2026)
const titre = computed(() => annee.value
  ? `Contrôle des lois — ${annee.value} (${legislature.value}e législature)`
  : legislature.value ? `Contrôle des lois — ${legislature.value}e législature`
  : 'Contrôle des lois par le Conseil constitutionnel')
const parNiveau = computed(() => annee.value ? 'par session' : legislature.value ? 'par année parlementaire'
  : vueAnnees.value ? 'par année parlementaire, toutes législatures' : 'par législature')
// Niveau précédent du fil d'Ariane (raccourci « remonter » sous chaque graphique)
const parent = computed(() => annee.value ? `${BASE}/${legislature.value}` : legislature.value ? BASE
  : vueAnnees.value ? sansVueAnnees(route) : undefined)
const descendre = computed(() => legislature.value || vueAnnees.value ? undefined : versVueAnnees(route))
const entete = computed(() => annee.value ? 'Session' : legislature.value || vueAnnees.value ? 'Année parlementaire' : 'Législature')
// Invite au-dessus de chaque graphique (demande du porteur du 05/11/2026) ; absente au dernier niveau
const invite = 'Cliquez sur une barre pour voir la liste.'
// Filtre de la liste par thème du Sénat (n'agit pas sur les graphiques ni sur les chiffres de l'indicateur)
const theme = ref('')
watch(() => route.path, () => { theme.value = '' })
const liste = computed(() => lois.value.filter(d => !theme.value || d.themes.some(t => t.slug === theme.value)))
const dateReference = computed(() => dateComposition(lois.value[0]?.date, legislature.value, annee.value, legislatures.value))
const nomPart = computed(() => denominateur.value === 'deferees' ? 'déférées' : 'promulguées')

useDataset({ nom: () => titre.value, description: () => 'Décisions de conformité (DC) du Conseil constitutionnel sur les lois : issues, réserves, part des censures rapportée aux lois déférées et promulguées.', csv: '/api/export/decisions.csv', methode: () => i3.value?.definition.texte_methode })
useSeoMeta({ title: titre, description: () => `Décisions de conformité (DC) du Conseil constitutionnel sur les lois : issues, réserves, part des censures rapportée aux lois déférées et promulguées.` })
</script>

<template>
  <div class="graphique-premier">
    <FilAriane>
      <NuxtLink :to="BASE">Contrôle des lois avant leur promulgation</NuxtLink>
      <template v-if="legislature"> › <NuxtLink :to="`${BASE}/${legislature}`">{{ legislature }}e législature</NuxtLink></template>
      <template v-if="annee"> › {{ annee }}</template>
    </FilAriane>
    <h1>{{ titre }}</h1>
    <ReponseIndicateur :date="i3?.date_calcul">
      <template v-if="somme('deferees')">
        {{ periodeAffichee(legislature, annee) }}, <strong>{{ somme('deferees') }}</strong> {{ pl(somme('deferees'), 'loi a', 'lois ont') }}
        été {{ pl(somme('deferees'), 'soumise') }} au <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme> avant
        leur promulgation&nbsp;; <strong>{{ somme('censures') }}</strong> {{ pl(somme('censures'), 'a', 'ont') }} été
        {{ pl(somme('censures'), 'censurée') }} au moins en partie ({{ pourcent(somme('censures') / somme('deferees')) }}).
      </template>
      <template v-else>{{ periodeAffichee(legislature, annee) }}, aucune loi n'a été soumise au Conseil constitutionnel.</template>
    </ReponseIndicateur>
    <!-- Graphique avant les explications (avis du juriste, 24/12/2026 : règle des 3, 30 et 300 secondes) -->
    <div class="grille"><section id="graphique" aria-label="Graphique">
    <p v-if="!annee" class="invite">{{ invite }}</p>
    <GraphiqueBarres :titre="`Décisions sur les lois par issue, ${parNiveau}`" :categories="niveaux.map(n => n.libelle)" :cliquable="!annee" @choisir="choisir"
      :series="['conformite', 'nc_partielle', 'nc_totale'].map(i => ({ nom: ISSUES[i]!.libelle, valeurs: niveaux.map(n => v(n.periode, i)), couleur: ISSUES[i]!.couleur }))" />
    <ActionsGraphique :descendre="descendre" :descendre-libelle="LIBELLE_DESCENDRE" :parent="parent" tableau="#donnees" methode="/methodologie#indicateur-controle-des-lois" />
    </section><aside><CompositionContexte :date="dateReference" /></aside></div>

    <MesureIndicateur v-if="!legislature" code="C1" />

    <h2>Part des censures</h2>
    <p>Part des lois censurées au moins partiellement, selon deux bases de calcul&nbsp;: parmi les lois
      <strong>déférées</strong> au Conseil (sévérité du contrôle sur les lois examinées) ou parmi toutes les lois
      <strong>promulguées</strong> (part de la production législative touchée par une censure).</p>
    <fieldset class="bascule">
      <legend>Part des censures rapportée aux&nbsp;:</legend>
      <label><input v-model="denominateur" type="radio" value="deferees"> lois déférées au Conseil</label>
      <label><input v-model="denominateur" type="radio" value="promulguees"> lois promulguées</label>
    </fieldset>
    <p v-if="!annee" class="invite">{{ invite }}</p>
    <!-- Échelle fixe de 0 à 100 % pour les deux bases et à tous les niveaux (principe 2.6) -->
    <GraphiqueBarres :titre="`Part des censures rapportée aux lois ${nomPart}, ${parNiveau}`"
      :categories="niveaux.map(n => n.libelle)" pourcent :cliquable="!annee" @choisir="choisir"
      :series="[{ nom: `Part des lois ${nomPart} censurées (%)`,
                  valeurs: niveaux.map(n => Math.round(part(n.periode) * 1000) / 10), couleur: 'nc_partielle' }]" />
    <ActionsGraphique :descendre="descendre" :descendre-libelle="LIBELLE_DESCENDRE" :parent="parent" tableau="#donnees" methode="/methodologie#indicateur-controle-des-lois" />

    <TableauDefilant id="donnees" :libelle="`Décisions par ${entete.toLowerCase()}`">
      <caption>Décisions sur les lois {{ parNiveau }} (lois ordinaires et organiques, hors décisions annexes)</caption>
      <thead><tr><th>{{ entete }}</th><th class="nombre">Lois déférées</th><th class="nombre serie-conformite"><span class="pastille-serie" aria-hidden="true" />Conformité</th><th class="nombre serie-nc_partielle"><span class="pastille-serie" aria-hidden="true" />Non-conf. partielle</th>
        <th class="nombre serie-nc_totale"><span class="pastille-serie" aria-hidden="true" />Non-conf. totale</th><th class="nombre">Avec réserves</th><th class="nombre">Lois promulguées</th><th class="nombre">Part des censures</th></tr></thead>
      <tbody>
        <tr v-for="n in niveaux" :key="n.cle">
          <td><NuxtLink v-if="!annee" :to="lien(n.cle)">{{ nomCourt(n.cle) }}</NuxtLink><span v-else>{{ nomCourt(n.cle) }}</span>
            <span v-if="!v(n.periode, 'deferees')" class="source"> (aucune décision)</span></td>
          <td class="nombre">{{ v(n.periode, 'deferees') }}</td><td class="nombre serie-conformite">{{ v(n.periode, 'conformite') }}</td>
          <td class="nombre serie-nc_partielle">{{ v(n.periode, 'nc_partielle') }}</td><td class="nombre serie-nc_totale">{{ v(n.periode, 'nc_totale') }}</td>
          <td class="nombre">{{ v(n.periode, 'avec_reserves') }}</td><td class="nombre">{{ v(n.periode, 'lois_promulguees') }}</td>
          <td class="nombre"><strong>{{ v(n.periode, 'deferees') || denominateur === 'promulguees' ? pourcent(part(n.periode)) : '—' }}</strong></td>
        </tr>
      </tbody>
      <tfoot v-if="niveaux.length > 1"><tr><th scope="row">Total</th>
        <td class="nombre">{{ somme('deferees') }}</td><td class="nombre">{{ somme('conformite') }}</td>
        <td class="nombre">{{ somme('nc_partielle') }}</td><td class="nombre">{{ somme('nc_totale') }}</td>
        <td class="nombre">{{ somme('avec_reserves') }}</td><td class="nombre">{{ somme('lois_promulguees') }}</td>
        <td class="nombre"><strong>{{ partTotale }}</strong></td></tr></tfoot>
    </TableauDefilant>
    <p class="source">Lois promulguées&nbsp;: lois ordinaires et organiques, hors lois autorisant la ratification d'un traité
      (affichées à part&nbsp;: {{ niveaux.map(n => `${nomCourt(n.cle)} : ${v(n.periode, 'lois_traites_promulguees')}`).join(', ') }}) et hors lois constitutionnelles.
      <template v-if="legislature">Années parlementaires d'octobre à septembre, limitées à la {{ legislature }}e législature.</template></p>

    <template v-if="legislature">
      <h2 id="detail">Liste des décisions</h2>
      <FiltreTheme v-model="theme" :lignes="lois" />
      <p v-if="!lois.length">Aucune décision sur les lois pendant cette période.</p>
      <TableauDefilant v-else class="large" libelle="Liste des décisions">
        <caption>Décisions sur les lois {{ annee ? `rendues en ${annee}` : `de la ${legislature}e législature` }}</caption>
        <thead><tr><th>Date</th><th>Décision</th><th>Loi</th><th>Issue</th><th>Libellé de la source</th><th>Source</th></tr></thead>
        <tbody>
          <tr v-for="d in liste" :key="d.ecli">
            <td class="date">{{ dateCourte(d.date) }}</td>
            <td><a :href="d.url" rel="external">{{ d.numero }} {{ d.nature === 'DC03' ? '(loi organique)' : '' }}</a></td>
            <td><a v-if="d.loi_url && d.loi_titre" :href="d.loi_url" rel="external">{{ d.loi_titre }}</a><span v-else>{{ d.loi_titre ?? '—' }}</span>
              <EtiquettesThemes :themes="d.themes" /></td><td>{{ ISSUES[d.issue]?.libelle }}{{ d.reserves ? ', avec réserves' : '' }}</td>
            <td class="source">{{ d.solution_source }}</td>
            <CelluleSource :source="d.source" />
          </tr>
        </tbody>
      </TableauDefilant>
    </template>

    <Depuis1959 v-if="!legislature" />

    <template v-if="!legislature">
      <h2 id="reprises">Dispositions censurées puis adoptées de nouveau</h2>
      <p>Quand une loi reprend une disposition que le Conseil a déjà censurée, les requérants l'invoquent, ou le
        Conseil le relève lui-même, en citant «&nbsp;l'autorité qui s'attache&nbsp;» à sa décision antérieure
        (article 62 de la Constitution). Depuis 1958, le Conseil a jugé
        <strong><LienNombre :n="nbReprises('jugee')" :to="repriseVers('jugee')" quoi="filtrer la liste" /></strong>
        fois qu'une reprise méconnaissait sa décision&nbsp;; dans
        <LienNombre :n="nbReprises('invoquee')" :to="repriseVers('invoquee')" quoi="filtrer la liste" /> autres
        décisions, il a écarté ce grief.</p>
      <div class="filtres-actifs" role="group" aria-label="Filtres appliqués">
        <span>{{ reprisesListe.length }} décision{{ reprisesListe.length > 1 ? 's' : '' }}<template v-if="filtreReprise">&nbsp;; filtre&nbsp;:</template></span>
        <NuxtLink v-if="filtreReprise" :to="repriseVers()" class="filtre" :title="`Retirer le filtre ${NOMS_REPRISE[filtreReprise]}`">
          {{ NOMS_REPRISE[filtreReprise] }} <span aria-hidden="true">×</span><span class="visuellement-cache"> (retirer)</span></NuxtLink>
      </div>
      <TableauDefilant libelle="Dispositions censurées puis adoptées de nouveau">
        <caption>Décisions sur une disposition déjà censurée puis adoptée de nouveau, de la plus récente à la plus ancienne</caption>
        <thead><tr><th>Décision</th><th>Loi</th><th>Décision antérieure citée</th><th>Ce que dit la décision</th></tr></thead>
        <tbody>
          <tr v-for="x in reprisesListe" :key="x.numero">
            <td><a :href="x.url" rel="external" class="numero">n°&nbsp;{{ x.numero }}&nbsp;DC</a><br><span class="source">{{ dateCourte(x.date) }}</span></td>
            <td>{{ x.titre }}</td>
            <td>{{ x.decisions_citees.join(', ') || '—' }}</td>
            <td><strong>{{ x.statut === 'jugee' ? 'Reprise jugée contraire' : 'Grief invoqué, écarté' }}</strong>
              <span class="source">&nbsp;: «&nbsp;{{ x.phrase }}&nbsp;»</span></td>
          </tr>
        </tbody>
      </TableauDefilant>
      <p class="source">Repérage par les mots de la décision, dans le fonds CONSTIT&nbsp;: seules les reprises de
        nouveau soumises au Conseil sont vues. Les articles censurés parce qu'ils n'avaient pas leur place dans la loi
        (cavaliers) peuvent être adoptés de nouveau dans un autre texte, légalement&nbsp;: ils ne sont pas comptés
        ici.</p>
    </template>

    <CommentLire>
      <li>Avant leur <Terme slug="promulgation">promulgation</Terme>, les lois peuvent être <Terme slug="saisine">soumises</Terme> au Conseil (obligatoirement pour les <Terme slug="loi-organique">lois organiques</Terme>), qui rend une <Terme slug="decision-dc">décision DC</Terme>.</li>
      <li>Censure au moins partielle&nbsp;: au moins une disposition est déclarée <Terme slug="non-conformite">non conforme</Terme> à la Constitution.</li>
      <li>Une <Terme slug="reserve-d-interpretation">réserve</Terme> encadre l'interprétation d'une disposition jugée <Terme slug="conformite">conforme</Terme>&nbsp;: ce n'est pas une censure.</li>
      <li>La part est calculée sur les lois soumises au Conseil, pas sur toutes les lois votées&nbsp;: la plupart des lois ne lui sont jamais soumises.</li>
    </CommentLire>
    <p>Voir aussi&nbsp;: <NuxtLink :to="`${BASE}/autres-decisions`">les décisions sur les traités et les règlements des
      assemblées</NuxtLink> (hors taux de censure) et <NuxtLink :to="`${BASE}/cavaliers`">les articles censurés parce
      qu'ils n'avaient pas leur place dans la loi</NuxtLink> (cavaliers législatifs).</p>
    <PiedIndicateur :indicateur="i3" donnees="fonds CONSTIT (DILA), complété par le site du Conseil constitutionnel pour les décisions absentes du fonds, et lois promulguées (Assemblée nationale, contrôlé par DOLE)" csv="/api/export/decisions.csv" />
  </div>
</template>

<style scoped>
.numero { white-space: nowrap; }
.filtres-actifs { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; margin: .6rem 0 0; }
.filtre { display: inline-flex; align-items: center; gap: .3rem; padding: .2rem .6rem; border: 1px solid var(--accent);
  border-radius: .4rem; background: var(--accent-clair); color: var(--accent); text-decoration: none; min-height: 2rem; }
.filtre:hover { text-decoration: underline; }
.bascule { border: 1px solid var(--bordure); border-radius: .4rem; margin: 1rem 0; display: flex; gap: 1.2rem; flex-wrap: wrap; }
</style>
