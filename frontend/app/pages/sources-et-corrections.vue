<script setup lang="ts">
import { STATUTS_COLLECTE, type Collecte, type Correction } from '~/composables/useObservatoire'
const { data: collectes, error: erreurCollectes } = await useFetch<Collecte[]>('/api/collectes', { key: 'collectes' })
const { data: corrections, error: erreurCorrections } = await useFetch<Correction[]>('/api/corrections', { key: 'corrections' })
exigerDonnees(erreurCollectes, erreurCorrections)
useSeoMeta({ title: 'Sources et corrections', description: "Fichiers sources collectés (dates, empreintes MD5) et corrections appliquées aux données publiées par les sources." })
</script>

<template>
  <div>
    <FilAriane page="Sources et corrections" />
    <h1>Sources et corrections</h1>
    <h2>Sources</h2>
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
    <h2>Dernières collectes</h2>
    <TableauDefilant libelle="Dernières collectes">
      <thead><tr><th>Source</th><th>Fichier</th><th>Collecté le</th><th>MD5 publié</th><th>MD5 calculé</th><th>Statut</th></tr></thead>
      <tbody>
        <tr v-for="c in collectes" :key="c.url + c.date_collecte">
          <td>{{ c.source }}{{ c.legislature ? ` (${c.legislature}e)` : '' }}</td>
          <td><a :href="c.url" rel="external">{{ c.nom_fichier }}</a></td>
          <td class="date">{{ dateFr(c.date_collecte) }}</td>
          <td class="empreinte">{{ c.md5_publie || '—' }}</td><td class="empreinte">{{ c.md5_calcule }}</td>
          <td>{{ STATUTS_COLLECTE[c.statut] ?? c.statut }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p v-if="collectes?.some(c => c.statut === 'md5_discordant')" class="source">Une empreinte discordante signifie que le fichier téléchargé ne correspond pas à l'empreinte MD5 publiée par la source&nbsp;: il est écarté et la version précédente, vérifiée, reste utilisée.</p>
    <h2>Corrections appliquées</h2>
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
  </div>
</template>
