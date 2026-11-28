<script setup lang="ts">
// Rubrique « Comprendre » (jalon 4, lot 2) : porte d'entrée des pages d'explication. Le lot 6 la complète
// (Comment lire les chiffres, Documentation, Historique des méthodes ; docs/jalon4/etude-et-plan.md, § 3.3).
import { MENU } from '#shared/utils/indicateurs'

const entree = MENU.find(m => m.cle === 'X')!
useSeoMeta({ title: entree.libelle, description: entree.question })
const pages = [
  { chemin: '/a-propos', titre: 'À propos', texte: "Qui fait ce site, pourquoi, avec quelles règles, et le rôle de l'intelligence artificielle." },
  { chemin: '/comprendre/comment-lire-les-chiffres', titre: 'Comment lire les chiffres', texte: "Ce que les chiffres disent et ne disent pas : faits et interprétations, marges, périodes comparables." },
  { chemin: '/methodologie', titre: 'Méthodologie', texte: 'Comment chaque chiffre est défini et calculé, et ses limites.' },
  { chemin: '/glossaire', titre: 'Glossaire', texte: 'Les termes juridiques et parlementaires employés sur le site, expliqués simplement.' },
  { chemin: '/sources-et-corrections', titre: 'Sources et corrections', texte: 'Les fichiers officiels utilisés, leur date, et les corrections apportées aux données.' },
  { chemin: '/donnees', titre: 'Données et API', texte: 'Télécharger les données ou les interroger par programme.' },
]
// Documentation de fond (§ 3.3) : pour qui veut vérifier le détail d'une méthode
const documentation = [
  { chemin: '/methodologie/droits-et-libertes', titre: 'Droits et libertés : question étudiée et méthode', texte: "Hypothèse, hypothèse contraire, familles de normes, facteurs confondants et table de correspondance avec les tables du Conseil constitutionnel." },
  { chemin: '/methodologie/listes-de-mots', titre: 'Listes de mots : méthode', texte: "Choix des expressions, classement par l'IA et ses consignes, fiabilité mesurée, limites." },
  { chemin: '/indicateurs/listes-de-mots/registre', titre: 'Registre des listes de mots', texte: "Chaque expression comptée, inscrite et datée avant d'être comptée ; aucune fiche n'est effacée." },
  { chemin: '/comprendre/historique-des-methodes', titre: 'Historique des méthodes', texte: "Changements de méthode datés et justifiés, versions des définitions, correspondance des anciens codes." },
]
</script>

<template>
  <div>
    <FilAriane />
    <h1>{{ entree.libelle }}</h1>
    <p class="chapo">{{ entree.question }}</p>
    <ul class="pages">
      <li v-for="p in pages" :key="p.chemin" class="carte">
        <h2><NuxtLink :to="p.chemin">{{ p.titre }}</NuxtLink></h2>
        <p>{{ p.texte }}</p>
      </li>
    </ul>
    <h2 class="titre-doc">Documentation</h2>
    <ul class="pages">
      <li v-for="p in documentation" :key="p.chemin" class="carte">
        <h3><NuxtLink :to="p.chemin">{{ p.titre }}</NuxtLink></h3>
        <p>{{ p.texte }}</p>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.pages { list-style: none; padding: 0; display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); margin-top: 1.5rem; }
.pages h2, .pages h3 { margin: 0 0 .4rem; font-size: 1.15rem; }
.titre-doc { margin-top: 2rem; }
.pages p { margin: 0; color: var(--encre-douce); }
</style>
