<script setup lang="ts">
// Index des thèmes attribués aux lois par le Sénat (data.senat.fr), décision du porteur du 06/11/2026.
// Jalon 2 (décision du porteur du 15/11/2026) : lois avec cavaliers (C5), lois censurées en QPC (C3b, deux séries)
const { data: themes, error } = await useFetch<{ slug: string; libelle: string; lois: number; lois_49_3: number; lois_deferees: number
  lois_cavaliers: number; lois_qpc: number; lois_qpc_probables: number }[]>('/api/themes', { key: 'themes' })
const { data: figees } = await useSourcesFigees()
const arret = computed(() => arretSource(figees.value, ['49-3']))
const { data: engagements, error: errEng } = await useEngagements(ref(undefined))
exigerDonnees(error, errEng)
// Engagements et textes concernés, pour ne pas confondre le nombre d'engagements et le nombre de lois (porteur, 08/11/2026)
const textes493 = computed(() => {
  const parTexte = new Map<string, { promulgue: boolean; budgetaire: boolean }>()
  for (const e of engagements.value ?? []) {
    if (!e.texte_uid) continue
    const t = parTexte.get(e.texte_uid) ?? { promulgue: false, budgetaire: false }
    t.promulgue ||= e.lois.length > 0
    t.budgetaire ||= e.budgetaire
    parTexte.set(e.texte_uid, t)
  }
  const liste = [...parTexte.values()]
  return { engagements: (engagements.value ?? []).length, textes: liste.length, promulgues: liste.filter(t => t.promulgue).length, budgetaires: liste.filter(t => t.budgetaire).length }
})
const total = computed(() => (themes.value ?? []).filter(t => t.lois).length)
useSeoMeta({ title: 'Thèmes des lois', description: `Lois promulguées des ${periodeEnumeree()} législatures classées selon les thèmes attribués par le Sénat, avec le recours au 49.3 et les décisions du Conseil constitutionnel.` })
</script>

<template>
  <div>
    <FilAriane />
    <h1>Thèmes des lois</h1>
    <p class="chapo">Les lois promulguées pendant les {{ periodeEnumeree() }} législatures, classées selon les
      <strong>thèmes attribués par le Sénat</strong> (données ouvertes du Sénat). Une loi peut relever de plusieurs
      thèmes&nbsp;: elle figure alors dans chacun, et les nombres ne s'additionnent pas.</p>
    <p>Pour chaque thème, le tableau indique combien de ces lois ont eu au moins un
      <Terme slug="article-49-alinea-3">engagement de responsabilité (49.3)</Terme> sur leur texte, et combien ont été
      déférées au <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme>, combien ont eu au moins un article
      censuré comme <Terme slug="cavalier-legislatif">cavalier</Terme> ou pour la
      <Terme slug="regle-de-l-entonnoir">règle de l'entonnoir</Terme>, et combien ont été censurées au moins en partie
      après leur promulgation, sur une <Terme slug="qpc">question prioritaire de constitutionnalité</Terme> (QPC).</p>
    <TableauDefilant class="etroit" libelle="Thèmes des lois">
      <caption>{{ total }} thèmes, nombre de lois promulguées ({{ periodeBornes() }} législature)</caption>
      <thead><tr><th>Thème</th><th class="nombre">Lois</th><th class="nombre">dont<br>49.3</th><th class="nombre">dont déférées<br>au Conseil</th>
        <th class="nombre">dont avec<br>cavaliers</th><th class="nombre">dont censurées<br>en QPC</th></tr></thead>
      <tbody>
        <tr v-for="t in (themes ?? []).filter(x => x.lois)" :key="t.slug">
          <td><NuxtLink :to="`/themes/${t.slug}`">{{ t.libelle }}</NuxtLink></td><td class="nombre">{{ t.lois }}</td>
          <td class="nombre">{{ t.lois_49_3 }}</td><td class="nombre">{{ t.lois_deferees }}</td>
          <td class="nombre">{{ t.lois_cavaliers }}</td>
          <td class="nombre">{{ t.lois_qpc }}<span v-if="t.lois_qpc_probables !== t.lois_qpc" class="source"> ({{ t.lois_qpc_probables }}*)</span></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p>Les {{ textes493.engagements }} engagements de responsabilité (49.3) de la période<template v-if="arret"> connus au {{ dateFr(arret.date) }}, date des dernières données publiées par l'Assemblée,</template> portent sur
      {{ textes493.textes }} {{ pl(textes493.textes, 'texte') }}, dont {{ textes493.promulgues }} {{ pl(textes493.promulgues, 'promulgué') }}&nbsp;;
      {{ textes493.budgetaires }} de ces textes {{ pl(textes493.budgetaires, 'est budgétaire', 'sont budgétaires') }}
      (projets de loi de finances ou de financement de la sécurité sociale).</p>
    <p class="source">Source&nbsp;: Sénat, liste des lois promulguées et de leurs thèmes
      (<a href="https://data.senat.fr/dosleg/" rel="external">data.senat.fr</a>, Licence ouverte), rattachée aux lois par leur numéro.
      49.3 et décisions&nbsp;: Assemblée nationale et Conseil constitutionnel, voir la <NuxtLink to="/methodologie">méthodologie</NuxtLink>.
      Cavaliers&nbsp;: articles comptés par l'indicateur «&nbsp;<NuxtLink to="/indicateurs/conseil-constitutionnel/cavaliers">Cavaliers législatifs</NuxtLink>&nbsp;».
      QPC&nbsp;: censures au fond comptées par l'indicateur «&nbsp;<NuxtLink to="/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable">Lois censurées sans contrôle préalable</NuxtLink>&nbsp;»,
      quand la décision désigne la loi&nbsp;; (*)&nbsp;: en comptant aussi les rattachements probables, déduits de l'historique des
      articles sur Légifrance.</p>
  </div>
</template>
