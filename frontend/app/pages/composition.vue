<script setup lang="ts">
import type { Depute, GroupeSenat, MembreConseil, Senateur } from '~/composables/useObservatoire'
// Composition de l'Assemblée nationale, du Sénat (23/11/2026) et du Conseil constitutionnel à une date choisie
// (/composition?date=AAAA-MM-JJ), sans commentaire. Partie Conseil ajoutée au jalon 2 : l'entrée « Composition »
// du menu ne concernait que l'Assemblée (décision du porteur du 15/11/2026).
const route = useRoute()
const aujourdhui = aujourdhuiParis()
const date = ref<string>((route.query.date as string) || aujourdhui)
// Groupe choisi (clic sur l'hémicycle ou sur un groupe) : /composition?date=…&groupe=PO845413
const groupe = ref<string | undefined>((route.query.groupe as string) || undefined)
const { data: groupes, error: erreurGroupes } = await useComposition(date)
const { data: deputes, error: erreurDeputes } = await useFetch<Depute[]>('/api/deputes', {
  query: { date }, key: computed(() => `deputes-${date.value}`),
})
const { data: membres, error: erreurMembres } = await useFetch<MembreConseil[]>('/api/conseil/membres', { key: 'conseil-membres' })
const { data: groupesSenat, error: erreurSenat } = await useFetch<GroupeSenat[]>('/api/senat/composition', {
  query: { date }, key: computed(() => `senat-composition-${date.value}`),
})
const { data: senateurs, error: erreurSenateurs } = await useFetch<Senateur[]>('/api/senateurs', {
  query: { date }, key: computed(() => `senateurs-${date.value}`),
})
exigerDonnees(erreurGroupes, erreurDeputes, erreurMembres, erreurSenat, erreurSenateurs)
const totalSenat = computed(() => (groupesSenat.value ?? []).reduce((s, g) => s + g.effectif, 0))
const nbGroupesSenat = computed(() => (groupesSenat.value ?? []).filter(g => g.code !== 'NI').length)
// Groupe absent à la nouvelle date : filtre retiré
watch(groupes, g => { if (groupe.value && !g?.some(x => x.uid === groupe.value)) groupe.value = undefined })
watch([date, groupe], ([d, g]) => navigateTo({ query: { date: d, ...(g ? { groupe: g } : {}) }, hash: route.hash }, { replace: true }))
const choisir = (uid: string | undefined) => { groupe.value = uid && uid !== groupe.value ? uid : undefined }
const total = computed(() => (groupes.value ?? []).reduce((s, g) => s + g.effectif, 0))
// Réponse en tête (jalon 4, lot 7) : groupes politiques, sans les non-inscrits
const nbGroupes = computed(() => (groupes.value ?? []).filter(g => g.abrege !== 'NI').length)

// Conseil constitutionnel à la date choisie. Membres nommés : dates officielles de fonction (début inclus, fin
// incluse). Membres de droit (anciens présidents de la République) : sans date de début officielle ; listés s'ils
// ont déjà siégé à cette date et sont encore membres (fin = décès), avec leur dernière séance connue.
const AUTORITES = ['Président de la République', 'Président du Sénat', "Président de l'Assemblée nationale"]
const enFonction = (m: MembreConseil) => (m.date_fin_officielle ?? '9999') >= date.value
const nommes = computed(() => (membres.value ?? [])
  .filter(m => m.qualite !== 'de_droit' && m.date_debut_officielle && m.date_debut_officielle <= date.value && enFonction(m))
  .sort((a, b) => AUTORITES.indexOf(a.autorite_nomination) - AUTORITES.indexOf(b.autorite_nomination)
    || a.date_debut_officielle!.localeCompare(b.date_debut_officielle!)))
const deDroit = computed(() => (membres.value ?? [])
  .filter(m => m.qualite === 'de_droit' && m.premiere_seance && m.premiere_seance <= date.value && enFonction(m)))
// Dernière séance connue à la date choisie : seulement si elle la précède (sinon le membre siège encore ensuite)
const derniereAvant = (m: MembreConseil) => m.derniere_seance && m.derniere_seance < date.value ? dateCourte(m.derniere_seance) : null

// Titre et description (plan de communication, C1, 19/12/2026) : la page est trouvée sur « composition assemblée
// nationale 2026 », « combien de députés », « répartition », « composition conseil constitutionnel » ; l'Assemblée et
// l'année en tête, les nombres du jour dans la description
useSeoMeta({
  title: () => `Composition de l'Assemblée nationale ${date.value.slice(0, 4)} : sièges par groupe, Sénat et Conseil constitutionnel`,
  description: () => groupes.value?.length
    ? `Au ${dateFr(date.value)} : ${total.value} députés en ${nbGroupes.value} groupes politiques et non-inscrits, sièges par groupe et liste des députés${totalSenat.value ? ` ; ${totalSenat.value} sénateurs en ${nbGroupesSenat.value} groupes` : ''} ; membres du Conseil constitutionnel. D'après les données publiées par ces institutions.`
    : "Effectifs des groupes politiques de l'Assemblée nationale et du Sénat, et membres du Conseil constitutionnel à une date donnée, d'après les données publiées par ces trois institutions.",
})
</script>

<template>
  <div>
    <FilAriane page="Composition" />
    <h1>Composition de l'Assemblée nationale, du Sénat et du Conseil constitutionnel</h1>
    <ReponseIndicateur>
      <template v-if="groupes?.length">Au {{ dateFr(date) }}, <strong>{{ total }}</strong> députés siègent à
        l'Assemblée nationale, répartis en <strong>{{ nbGroupes }}</strong> groupes politiques et parmi les
        non-inscrits&nbsp;; <template v-if="totalSenat"><strong>{{ totalSenat }}</strong> sénateurs siègent au Sénat,
        répartis en <strong>{{ nbGroupesSenat }}</strong> groupes et parmi les non-inscrits&nbsp;; </template>le Conseil
        constitutionnel compte {{ nommes.length }} membres nommés.</template>
      <template v-else>Qui siège à la date choisie&nbsp;: les groupes politiques de l'Assemblée nationale et du Sénat,
        avec leurs membres, puis les membres du Conseil constitutionnel.</template>
    </ReponseIndicateur>
    <label>Date&nbsp;: <input v-model="date" type="date" min="2017-06-21" :max="aujourdhui"></label>
    <p class="sommaire"><a href="#assemblee">Assemblée nationale</a> · <a href="#senat">Sénat</a> · <a href="#conseil">Conseil constitutionnel</a></p>

    <h2 id="assemblee">Assemblée nationale</h2>
    <p>Effectif de chaque groupe politique, d'après les mandats de groupe datés publiés par l'Assemblée nationale. Les
      couleurs sont celles publiées par l'Assemblée.</p>
    <template v-if="groupes?.length">
      <Hemicycle :groupes="groupes" :titre="`Composition au ${dateFr(date)}`" :choisi="groupe" @choisir="choisir" />
      <GroupesDeputes :groupes="groupes" :deputes="deputes ?? []" :date="date" :choisi="groupe" @choisir="choisir" />
    </template>
    <p v-else>Aucune donnée pour cette date.</p>
    <p class="source">{{ total }} députés membres d'un groupe ou non inscrits&nbsp;; les sièges vacants ne sont pas comptés.
      Les groupes sont placés comme dans l'hémicycle (siège moyen de leurs membres d'après l'Assemblée nationale), de gauche à droite vu du fauteuil du président.</p>

    <h2 id="senat">Sénat</h2>
    <p>Effectif de chaque groupe politique, d'après les appartenances et les mandats datés publiés par le Sénat.</p>
    <GroupesSenateurs v-if="groupesSenat?.length" :groupes="groupesSenat" :senateurs="senateurs ?? []" :date="date" />
    <p v-else>Aucune donnée pour cette date.</p>

    <h2 id="conseil">Conseil constitutionnel</h2>
    <p>Neuf membres nommés pour neuf ans, renouvelés par tiers tous les trois ans&nbsp;: trois par le Président de la
      République, trois par le président du Sénat, trois par le président de l'Assemblée nationale. Les anciens
      Présidents de la République en sont membres de droit. Chaque nom mène à la page du membre sur le site du Conseil.</p>
    <TableauDefilant libelle="Membres du Conseil constitutionnel">
      <caption>Membres nommés du Conseil constitutionnel en fonction le {{ dateFr(date) }} ({{ nommes.length }})</caption>
      <thead><tr><th>Membre</th><th>Nommé par</th><th>En fonction (dates officielles)</th></tr></thead>
      <tbody>
        <tr v-for="m in nommes" :key="m.nom">
          <td><a :href="m.source_officielle" rel="external">{{ m.nom }}</a></td><td>{{ m.autorite_nomination }}</td>
          <td class="date">{{ dateCourte(m.date_debut_officielle!) }} – {{ m.date_fin_officielle ? dateCourte(m.date_fin_officielle) : 'en fonction' }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <template v-if="deDroit.length">
      <p>Membres de droit qui avaient déjà siégé à cette date&nbsp;:</p>
      <ul>
        <li v-for="m in deDroit" :key="m.nom"><a :href="m.source_officielle" rel="external">{{ m.nom }}</a><template
          v-if="derniereAvant(m)">, dernière séance le {{ derniereAvant(m) }}</template></li>
      </ul>
    </template>
    <p class="source">Dates officielles de fonction&nbsp;: <a href="https://www.conseil-constitutionnel.fr/les-membres-depuis-1959" rel="external">Conseil
      constitutionnel</a>. Les membres de droit n'y ont pas de date de début&nbsp;; seuls figurent ceux qui ont siégé dans au
      moins une décision depuis 2010, avec leur dernière séance lue dans les décisions («&nbsp;où siégeaient&nbsp;»). Détail des
      séances&nbsp;: <NuxtLink to="/indicateurs/droits-et-libertes">Droits et libertés</NuxtLink>, facteurs confondants.</p>
  </div>
</template>

<style scoped>
.sommaire { margin: .5rem 0 0; }
</style>
