<script setup lang="ts">
// « Comment ces chiffres sont produits » pour les listes de mots (jalon 3), sur le modèle des pages /methode/<code>
// des jalons 1 et 2 : parcours des données et fichiers sources (demande du porteur du 20/11/2026). Pas de « code
// du calcul » : la chaîne tourne sur le poste (relevé, classement) et les comptes sont calculés par l'API.
import { NOMS_CLASSES, type Classe } from '~/utils/listes'

interface Source {
  source: string; legislature: number | null; fichier: string; url: string; last_modified: string
  md5_publie: string; md5_calcule: string; verifie_le?: string; version_plus_recente?: string | null
}
interface Production {
  consignes: string; import: string; modele: string; version: string
  sources: Source[]
  fichiers: { nom: string; sha256: string }[]
  volumes: { seances: number; occurrences: number; expressions: number; classes: Record<Classe, number>; corriges: number; mots: number; mois: number }
  // Jalon 5 : volumes du Sénat, donnés à part (jamais additionnés à ceux de l'Assemblée)
  volumes_senat?: { seances: number; occurrences: number; mots: number; mois: number }
}
const { data: p, error } = await useFetch<Production>('/api/listes/production', { key: 'listes-production' })
exigerDonnees(error)
const n = (x: number) => x.toLocaleString('fr-FR')
const millions = (x: number) => (x / 1e6).toLocaleString('fr-FR', { maximumFractionDigits: 0 })
const archivesCR = computed(() => (p.value?.sources ?? []).filter(s => s.legislature !== null).length)
const senat = computed(() => (p.value?.sources ?? []).some(s => s.source.startsWith('SENAT_')))
const titre = 'Comment ces chiffres sont produits : listes de mots'
useSeoMeta({ title: titre, description: "Parcours des données des listes de mots, des comptes rendus de l'Assemblée nationale et du Sénat au chiffre affiché, avec les volumes à chaque étape et les fichiers sources." })
</script>

<template>
  <div v-if="p">
    <FilAriane>
      <NuxtLink to="/methodologie">Méthodologie</NuxtLink> ›
      <NuxtLink to="/methodologie/listes-de-mots">Listes de mots</NuxtLink> › Production des chiffres
    </FilAriane>
    <h1>{{ titre }}</h1>
    <p class="chapo">Chaque étape, des comptes rendus publiés par l'Assemblée nationale et le Sénat jusqu'aux chiffres affichés sur
      les pages <NuxtLink to="/debats">listes de mots</NuxtLink>. Les volumes sont lus dans la base
      au moment de l'affichage (version {{ p.version }}).</p>

    <h2>Parcours des données</h2>
    <!-- Schéma en HTML (rendu côté serveur, lisible sans JavaScript et par les lecteurs d'écran) -->
    <ol class="parcours">
      <li>
        <strong>1. Fichiers sources</strong>
        <span>{{ archivesCR }} archives des comptes rendus de la séance publique (une par législature) et le référentiel
          des députés, publiés par l'Assemblée nationale, téléchargés chaque semaine s'ils ont changé et contrôlés par
          leur empreinte MD5 (<a href="#sources">liste</a>).</span>
        <span v-if="senat">Sénat&nbsp;: l'archive de tous les comptes rendus de la séance publique et les groupes des
          sénateurs, publiés par le Sénat sans empreinte&nbsp;; l'empreinte MD5 est calculée au téléchargement.</span>
      </li>
      <li>
        <strong>2. Relevé des occurrences</strong>
        <span>{{ n(p.volumes.seances) }} séances contenant au moins une expression, {{ n(p.volumes.occurrences) }}
          occurrences relevées pour les {{ p.volumes.expressions }} expressions du
          <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink>, avec l'orateur, son groupe et
          l'extrait.</span>
        <span>Volume de parole&nbsp;: {{ millions(p.volumes.mots) }} millions de mots sur {{ p.volumes.mois }} mois
          (<NuxtLink to="/methodologie/listes-de-mots#volume">mots témoins</NuxtLink>).</span>
        <span v-if="p.volumes_senat">Sénat, compté à part&nbsp;: {{ n(p.volumes_senat.seances) }} jours de séance contenant
          au moins une expression, {{ n(p.volumes_senat.occurrences) }} occurrences, {{ millions(p.volumes_senat.mots) }}
          millions de mots sur {{ p.volumes_senat.mois }} mois.</span>
      </li>
      <li>
        <strong>3. Classement automatisé</strong>
        <span>Chaque occurrence est classée par le modèle {{ p.modele }}, avec les consignes {{ p.consignes }}
          (<NuxtLink to="/methodologie/listes-de-mots#classement">méthode</NuxtLink>)&nbsp;:</span>
        <span v-for="(nombre, c) in p.volumes.classes" :key="c">{{ NOMS_CLASSES[c] }}&nbsp;: <b>{{ n(nombre) }}</b></span>
      </li>
      <li>
        <strong>4. Relecture</strong>
        <span>Classements corrigés à la relecture&nbsp;: {{ p.volumes.corriges }}
          (<NuxtLink to="/methodologie/listes-de-mots#fiabilite">fiabilité mesurée</NuxtLink>).</span>
      </li>
      <li>
        <strong>5. Import sur le serveur</strong>
        <span>Les fichiers produits aux étapes 2 à 4 sont importés en une fois, le {{ dateFr(p.import) }}&nbsp;: en cas
          d'erreur, rien n'est remplacé. Chaque fichier est identifié par son empreinte SHA-256
          (<a href="#importes">liste</a>).</span>
      </li>
      <li>
        <strong>6. Calcul et affichage</strong>
        <span>Les comptes (D1 à D3, d1 à d3) sont calculés à partir de ces tables et servis par l'API
          (<a href="/api/listes/resume">/api/listes/resume</a>), puis affichés avec chaque extrait et son lien vers le
          compte rendu de la séance.</span>
      </li>
    </ol>

    <h2 id="sources">Fichiers sources</h2>
    <TableauDefilant class="large" libelle="Fichiers sources">
      <caption>Archives de l'Assemblée nationale{{ senat ? ' et du Sénat' : '' }} utilisées pour le dernier import</caption>
      <thead><tr><th>Source</th><th>Fichier</th><th class="nombre">Législature</th><th>Publié le</th><th>Vérifié le</th><th>MD5 (publié / calculé)</th></tr></thead>
      <tbody>
        <tr v-for="s in p.sources" :key="s.url">
          <td>{{ s.source }}</td><td><a :href="s.url" rel="external">{{ s.fichier }}</a></td><td class="nombre">{{ s.legislature ?? '—' }}</td>
          <td class="date">{{ dateCourte(s.last_modified) }}</td><td class="date">{{ s.verifie_le ? dateCourte(s.verifie_le) : '—' }}</td>
          <td class="source"><code>{{ s.md5_publie || '—' }}</code><br><code>{{ s.md5_calcule }}</code>
            <template v-if="s.version_plus_recente"><br>Version plus récente publiée le {{ dateCourte(s.version_plus_recente) }}&nbsp;:
              intégrée au prochain import.</template></td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p v-if="!p.sources.length" class="source">La liste des archives sera affichée après le prochain import.</p>

    <h2 id="importes">Fichiers importés</h2>
    <p>Fichiers produits aux étapes 2 à 4 et importés sur le serveur&nbsp;: occurrences, classement, volumes de parole,
      registre des expressions, corrections de relecture et liste des archives sources.</p>
    <TableauDefilant libelle="Fichiers importés">
      <caption>Fichiers du dernier import ({{ dateFr(p.import) }})</caption>
      <thead><tr><th>Fichier</th><th>Empreinte SHA-256</th></tr></thead>
      <tbody>
        <tr v-for="f in p.fichiers" :key="f.nom">
          <td><code>{{ f.nom }}</code></td><td class="source"><code>{{ f.sha256 }}</code></td>
        </tr>
      </tbody>
    </TableauDefilant>
  </div>
</template>

<style scoped>
.parcours { list-style: none; padding: 0; margin: 1rem 0; display: grid; gap: 1.6rem; max-width: 50rem; }
.parcours li { border: 1px solid var(--bordure); border-radius: .4rem; padding: .7rem 1rem; display: flex; flex-direction: column; gap: .2rem; position: relative; background: var(--fond-doux); }
.parcours li + li::before { content: "↓"; position: absolute; top: -1.45rem; left: 1.5rem; color: var(--accent); font-weight: 700; }
.parcours strong { color: var(--accent); }
td code { font-size: .75rem; word-break: break-all; }
</style>
