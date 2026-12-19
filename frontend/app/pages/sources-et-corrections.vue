<script setup lang="ts">
import { STATUTS_COLLECTE, type Collecte, type Correction, type SourceFigee } from '~/composables/useObservatoire'
const { data: collectes, error: erreurCollectes } = await useFetch<Collecte[]>('/api/collectes', { key: 'collectes' })
const { data: corrections, error: erreurCorrections } = await useFetch<Correction[]>('/api/corrections', { key: 'corrections' })
exigerDonnees(erreurCollectes, erreurCorrections)
// Fichiers que la source n'a pas republiés depuis au moins 3 jours (17/12/2026) ; sans réponse, aucune mention
const { data: figees } = await useFetch<SourceFigee[]>('/api/sources-figees', { key: 'sources-figees' })
const figee = (c: Collecte) => (figees.value ?? []).find(f => f.fichier === c.nom_fichier && f.legislature === c.legislature)
// Collectes regroupées par source (13/12/2026 : 6 filtres du JO × 69 archives quotidiennes = plus de 500 lignes) :
// une ligne rétractable par source, ordre de l'API (plus récente d'abord)
const parSource = computed(() => {
  const groupes = new Map<string, Collecte[]>()
  for (const c of collectes.value ?? []) groupes.set(c.source, [...(groupes.get(c.source) ?? []), c])
  return [...groupes].map(([source, fichiers]) => ({
    source,
    libelle: fichiers[0]!.source_libelle || source,
    fichiers,
    derniere: fichiers.reduce((a, c) => (c.date_collecte > a ? c.date_collecte : a), fichiers[0]!.date_collecte),
    anomalies: fichiers.filter(c => c.statut !== 'ok').length,
    successives: Math.max(0, ...fichiers.map(c => c.echecs_successifs ?? 0)),
    // Fichiers que la source n'a pas republiés (avis « source figée ») : signalés sur la ligne repliée, comme les
    // anomalies (demande du porteur du 19/12/2026 : l'information n'était visible qu'en ouvrant la source)
    figes: fichiers.filter(c => figee(c)).length,
    joursFige: Math.max(0, ...fichiers.map(c => figee(c)?.jours ?? 0)),
  }))
})
const anomalies = computed(() => parSource.value.reduce((n, g) => n + g.anomalies, 0))
const derniere = computed(() => parSource.value.reduce((a, g) => (g.derniere > a ? g.derniere : a), ''))
useSeoMeta({ title: 'Sources et corrections', description: "Fichiers sources collectés (dates, empreintes MD5) et corrections appliquées aux données publiées par les sources." })
</script>

<template>
  <div>
    <FilAriane page="Sources et corrections" />
    <h1>Sources et corrections</h1>
    <p class="chapo">{{ parSource.length }} sources collectées, dernière collecte le {{ derniere ? dateFr(derniere) : '—' }}&nbsp;;
      {{ anomalies ? `${anomalies} fichier${anomalies > 1 ? 's' : ''} en anomalie` : 'aucun fichier en anomalie' }}&nbsp;;
      {{ corrections?.length ?? 0 }} corrections appliquées aux données des sources.</p>
    <p v-for="f in figees ?? []" :key="f.fichier" class="avertissement" role="note">
      <strong>Source non mise à jour.</strong> L'{{ f.source }} n'a pas republié le fichier {{ f.fichier }}
      ({{ f.legislature }}e législature) depuis le {{ dateFr(f.publie_le) }}, il y a {{ f.jours }}&nbsp;jours, alors qu'elle le
      republie d'habitude chaque nuit. La collecte le retrouve inchangé&nbsp;: {{ f.manque }} manquent donc au site.
    </p>
    <nav aria-label="Parties de la page" class="sommaire">
      <a href="#sources">Sources</a> · <a href="#corrections">Corrections appliquées</a> · <a href="#collectes">Dernières collectes</a>
    </nav>
    <h2 id="sources">Sources</h2>
    <ul>
      <li>Assemblée nationale — dossiers législatifs, scrutins, acteurs, mandats et organes, comptes rendus intégraux de la séance publique (data.assemblee-nationale.fr), Licence ouverte.</li>
      <li>DILA — fonds CONSTIT (décisions du Conseil constitutionnel) et DOLE (dossiers législatifs), Licence ouverte 2.0.</li>
      <li>DILA — fonds JORF (textes publiés au Journal officiel)&nbsp;: seuls sont gardés les décrets de dissolution d'associations et de
        groupements de fait et leurs articles, les ordonnances, et les articles de loi qui ratifient des ordonnances ou
        habilitent le Gouvernement à en prendre, et les articles de loi ou de décret qui déclarent, prorogent ou lèvent
        l'état d'urgence ou l'état d'urgence sanitaire, Licence ouverte 2.0.</li>
      <li>Conseil d'État — décisions en données ouvertes (opendata.justice-administrative.fr, depuis le 30 septembre 2021)&nbsp;:
        seules les décisions sur un décret de dissolution sont gardées, Licence ouverte 2.0.</li>
      <li>DILA — fonds JADE (jurisprudence administrative publiée sur Légifrance)&nbsp;: adresse sur Légifrance des mêmes
        décisions, Licence ouverte 2.0.</li>
      <li>DILA — <a href="https://www.legifrance.gouv.fr/" rel="external">Légifrance</a>, via l'API Légifrance (plateforme
        PISTE), Licence ouverte 2.0&nbsp;: versions des articles de code, consultées au fil des collectes de nuit pour les
        rattachements probables&nbsp;; la date de consultation et le lien vers l'article figurent à côté de chacun.</li>
      <li>Conseil constitutionnel — pages des décisions absentes du fonds CONSTIT, tables analytiques, liste des membres
        (conseil-constitutionnel.fr).</li>
      <li>Sénat — liste des lois promulguées et thèmes des lois&nbsp;; comptes rendus intégraux de la séance publique, appartenances des sénateurs aux groupes et base des sénateurs, pour les listes de mots (data.senat.fr), Licence ouverte.</li>
    </ul>
    <h2 id="corrections">Corrections appliquées</h2>
    <p>Écarts entre la valeur publiée par une source et la valeur retenue par le site, avec leur justification.</p>
    <TableauDefilant libelle="Corrections appliquées">
      <thead><tr><th>Objet</th><th>Champ</th><th>Valeur de la source</th><th>Valeur retenue</th><th>Justification</th></tr></thead>
      <tbody>
        <tr v-for="c in corrections" :key="c.entite + c.identifiant + c.champ">
          <td>{{ c.entite }} {{ c.identifiant }}</td><td>{{ c.champ }}</td><td><code>{{ c.valeur_source }}</code></td>
          <td><code>{{ c.valeur_retenue }}</code></td><td>{{ typo(c.justification) }}<br><span class="source">{{ typo(c.preuve) }}</span></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <h2 id="collectes">Dernières collectes</h2>
    <p>Fichiers téléchargés lors des collectes de nuit, regroupés par source. Ouvrir une source pour voir ses fichiers, leurs
      empreintes MD5 et leur statut. « Publié le »&nbsp;: date de publication du fichier par la source (en-tête
      <code>Last-Modified</code>), quand elle la donne&nbsp;; « Collecté le »&nbsp;: date de notre téléchargement. Heures de Paris.</p>
    <details v-for="g in parSource" :key="g.source" class="collecte">
      <summary><strong>{{ g.libelle }}</strong> · dernière collecte le {{ dateFr(g.derniere) }} ·
        {{ g.fichiers.length }} {{ g.fichiers.length > 1 ? 'fichiers' : 'fichier' }} ·
        <span :class="{ anomalie: g.anomalies }">{{ g.anomalies ? `${g.anomalies} en anomalie${g.successives > 1 ? ` (jusqu’à ${g.successives} successives)` : ''}` : (g.fichiers.length > 1 ? 'tous vérifiés' : 'vérifié') }}</span><template v-if="g.figes"> ·
          <span class="anomalie">{{ g.figes }} {{ g.figes > 1 ? 'fichiers non republiés' : 'fichier non republié' }} depuis {{ g.joursFige }}&nbsp;jours</span></template></summary>
      <TableauDefilant :libelle="`Collectes : ${g.libelle}`">
        <thead><tr><th>Fichier</th><th>Publié le</th><th>Collecté le</th><th>MD5 publié</th><th>MD5 calculé</th><th>Statut</th></tr></thead>
        <tbody>
          <template v-for="c in g.fichiers" :key="c.url + c.date_collecte">
          <tr>
            <td><a :href="c.url" rel="external">{{ c.nom_fichier }}</a>{{ c.legislature ? ` (${c.legislature}e)` : '' }}</td>
            <td class="date">{{ c.last_modified ? dateHeureFr(c.last_modified) : '—' }}<template v-if="figee(c)"><br><span class="anomalie">non republié depuis {{ figee(c)!.jours }}&nbsp;jours</span></template></td>
            <td class="date">{{ dateHeureFr(c.date_collecte) }}</td>
            <td class="empreinte">{{ c.md5_publie || '—' }}</td><td class="empreinte">{{ c.md5_calcule || '—' }}</td>
            <td>{{ STATUTS_COLLECTE[c.statut] ?? c.statut }}</td>
          </tr>
          <tr v-if="c.statut !== 'ok'" class="reussie">
            <td colspan="6">
              <template v-if="c.derniere_reussie">↳ Le site utilise encore le téléchargement vérifié précédent, du
                {{ dateHeureFr(c.derniere_reussie.date_collecte) }}<template v-if="c.derniere_reussie.md5_calcule || c.derniere_reussie.md5_publie"> (MD5 <span class="empreinte">{{ c.derniere_reussie.md5_calcule || c.derniere_reussie.md5_publie }}</span>)</template>.
                {{ c.echecs_successifs > 1 ? `${c.echecs_successifs} téléchargements en anomalie depuis.` : 'Un seul téléchargement en anomalie depuis.' }}</template>
              <template v-else>↳ Aucun téléchargement vérifié de ce fichier&nbsp;: le site n'en a pas de version
                ({{ c.echecs_successifs }} {{ c.echecs_successifs > 1 ? 'téléchargements en anomalie' : 'téléchargement en anomalie' }}).</template>
            </td>
          </tr>
          </template>
        </tbody>
      </TableauDefilant>
    </details>
    <p v-if="collectes?.some(c => c.statut === 'md5_discordant')" class="source">Une empreinte discordante signifie que le fichier téléchargé ne correspond pas à l'empreinte MD5 publiée par la source&nbsp;: il est écarté et la version précédente, vérifiée, reste utilisée.</p>
  </div>
</template>

<style scoped>
.sommaire { margin: .5rem 0 1rem; }
.collecte { border-top: 1px solid var(--bordure); padding: .3rem 0; }
.collecte:last-of-type { border-bottom: 1px solid var(--bordure); }
.collecte summary { cursor: pointer; }
.collecte summary strong { color: var(--accent); }
.collecte[open] summary { margin-bottom: .4rem; }
.anomalie { color: var(--alerte); font-weight: 600; }
.reussie td { color: var(--encre-douce); font-size: .9em; border-top: 0; }
</style>
