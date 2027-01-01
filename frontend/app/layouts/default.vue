<script setup lang="ts">
// Menu principal en 5 entrées (jalon 4, lot 2 ; docs/jalon4/etude-et-plan.md, § 3.1) : entrée active selon la
// rubrique de la page (une page d'indicateur allume sa rubrique).
import { MENU, entreeDuChemin } from '#shared/utils/indicateurs'

// Menu burger : fermé au changement de page et par la touche Échap
const ouvert = ref(false)
const route = useRoute()
watch(() => route.fullPath, () => { ouvert.value = false })
const active = computed(() => entreeDuChemin(route.path))
// Signaler une erreur (plan de communication, S19) : courriel prérempli avec l'adresse de la page, sans formulaire
const signaler = computed(() => {
  const page = `https://${DOMAINE}${route.path}`
  const sujet = `Erreur sur la page ${route.path}`
  const corps = `Page : ${page}\n\nCe qui est faux, et la source qui le montre :\n`
  return `mailto:${CONTACT}?subject=${encodeURIComponent(sujet)}&body=${encodeURIComponent(corps)}`
})
const fermer = (e: KeyboardEvent) => { if (e.key === 'Escape') ouvert.value = false }
onMounted(() => window.addEventListener('keydown', fermer))
onBeforeUnmount(() => window.removeEventListener('keydown', fermer))
</script>

<template>
  <div>
    <div class="bandeau" role="note">
      <div class="conteneur">
        Site citoyen <strong>non officiel</strong> — sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel.
      </div>
    </div>
    <!-- Lien d'évitement (RGAA 12.7, audit du 13/12/2026, O1) : visible seulement au clavier -->
    <a href="#contenu" class="evitement">Aller au contenu</a>
    <header class="entete">
      <div class="conteneur entete-ligne">
        <NuxtLink to="/" class="titre-site">
          <!-- Logo décoratif (le titre suit) : une variante par thème, affichée par la feuille de style -->
          <img src="/images/logo-clair-96.png" alt="" width="48" height="48" class="logo logo-clair">
          <img src="/images/logo-sombre-96.png" alt="" width="48" height="48" class="logo logo-sombre">
          <span class="nom">{{ NOM_SITE }}<span>{{ SOUS_TITRE }}</span></span>
        </NuxtLink>
        <!-- Menu burger (téléphone, demande du porteur du 06/11/2026) : replie la navigation sous 48rem -->
        <button type="button" class="burger" :aria-expanded="ouvert" aria-controls="menu-principal"
          :aria-label="ouvert ? 'Fermer le menu' : 'Ouvrir le menu'" @click="ouvert = !ouvert">
          <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
            <path v-if="!ouvert" d="M4 7h16M4 12h16M4 17h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            <path v-else d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
          </svg>
          <span>Menu</span>
        </button>
        <nav id="menu-principal" aria-label="Navigation principale" :class="{ ouvert }">
          <NuxtLink v-for="m in MENU" :key="m.cle" :to="m.chemin" :class="{ actif: active === m.cle }"
            :aria-current="active === m.cle && route.path !== m.chemin ? 'true' : undefined">{{ m.libelle }}</NuxtLink>
        </nav>
        <BasculeTheme class="theme" />
      </div>
    </header>
    <main id="contenu" class="conteneur" tabindex="-1">
      <slot />
    </main>
    <footer class="pied">
      <div class="conteneur">
        <p class="signaler"><a :href="signaler">Signaler une erreur sur cette page</a></p>
        <p>
          Sources&nbsp;: Assemblée nationale (data.assemblee-nationale.fr, Licence ouverte)&nbsp;; Conseil constitutionnel et
          dossiers législatifs via la DILA (fonds CONSTIT et DOLE, Licence ouverte 2.0), complétés par le site du Conseil
          constitutionnel&nbsp;; Légifrance (DILA, via l'API Légifrance, Licence ouverte 2.0)&nbsp;; Sénat (data.senat.fr, Licence ouverte).
          Contenus et données du site sous <a :href="LICENCE.url">{{ LICENCE.nom }}</a>, compatible
          {{ LICENCE.compatible }}.
          <NuxtLink to="/a-propos">À propos</NuxtLink> ·
          <NuxtLink to="/questions-frequentes">Questions fréquentes</NuxtLink> ·
          <NuxtLink to="/ligne-editoriale">Ligne éditoriale</NuxtLink> ·
          <NuxtLink to="/contribuer">Contribuer</NuxtLink> ·
          <NuxtLink to="/presse">Presse</NuxtLink> ·
          <NuxtLink to="/citer">Citer le site</NuxtLink> ·
          <NuxtLink to="/methodologie">Méthodologie</NuxtLink> ·
          <NuxtLink to="/sources-et-corrections">Sources et corrections</NuxtLink> ·
          <NuxtLink to="/glossaire">Glossaire</NuxtLink> ·
          <NuxtLink to="/donnees">Données et API</NuxtLink> ·
          <NuxtLink to="/donnees#suivre">Suivre le site (fil Atom)</NuxtLink> ·
          <a :href="CODE_SOURCE.url">Code source</a> ·
          <NuxtLink to="/credits">Crédits</NuxtLink> ·
          <NuxtLink to="/mentions-legales">Mentions légales</NuxtLink> ·
          <NuxtLink to="/donnees-personnelles">Données personnelles</NuxtLink>
        </p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.bandeau { background: var(--fond-alerte); color: var(--alerte); font-size: .9rem; padding: .35rem 0; }
.entete { border-bottom: 3px solid var(--accent); background: var(--fond); }
.entete-ligne { display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: .8rem 1.5rem;
  padding-top: .8rem; padding-bottom: .8rem; }
.titre-site { display: inline-flex; align-items: center; gap: .6rem; font-weight: 700; font-size: 1.15rem;
  color: var(--encre); text-decoration: none; }
.logo { width: 48px; height: 48px; flex: none; }
.logo-sombre { display: none; }
:root[data-theme="sombre"] .logo-clair { display: none; }
:root[data-theme="sombre"] .logo-sombre { display: block; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="clair"]) .logo-clair { display: none; }
  :root:not([data-theme="clair"]) .logo-sombre { display: block; }
}
.nom { display: flex; flex-direction: column; line-height: 1.2; white-space: nowrap; }
.nom span { font-weight: 400; font-size: .85rem; color: var(--encre-douce); }
nav { display: flex; flex-wrap: nowrap; white-space: nowrap; justify-content: flex-end; gap: 1rem; }
.theme { grid-column: 3; grid-row: 1; }
nav { grid-column: 2; grid-row: 1; }
nav a { text-decoration: none; font-weight: 500; padding: .35rem 0; }
nav a.actif { text-decoration: underline; text-underline-offset: .3rem; }
/* Petit écran : titre et bouton sur la première ligne, navigation sur une seule ligne défilante. Seuil relevé de
   75rem à 86rem le 15/11/2026 : avec l'entrée « Droits et libertés » (jalon 2), le menu ne tenait plus sur une ligne
   entre 1 201 et 1 360 px, et le bouton du thème sortait de la page (trouvé par les tests de parcours E6). Ramené à
   70rem le 22/11/2026 : le menu n'a plus que 5 entrées (jalon 4). Relevé à 80rem le 05/12/2026 : avec les libellés
   actuels, la ligne demande environ 1 256 px, et le bouton du thème sortait de la page entre 1 121 et 1 279 px.
   Relevé à 90rem le 18/12/2026 : « Regards extérieurs » remplace « Thèmes », la ligne demande environ 1 393 px. */
@media (max-width: 90rem) {
  .entete-ligne { grid-template-columns: 1fr auto; }
  .theme { grid-column: 2; }
  nav { grid-column: 1 / -1; grid-row: 2; flex-wrap: nowrap; justify-content: flex-start; overflow-x: auto;
    white-space: nowrap; gap: 1.2rem; padding-bottom: .2rem; }
}
.burger { display: none; }
/* Téléphone : menu burger. La navigation n'est repliée que si JavaScript est actif (classe « js » posée par le script
   de thème avant l'affichage) ; sans JavaScript, elle reste visible sur une ligne défilante. */
@media (max-width: 48rem) {
  .entete-ligne { grid-template-columns: minmax(0, 1fr) auto auto; column-gap: .5rem; }
  .burger { display: inline-flex; align-items: center; gap: .35rem; grid-column: 2; grid-row: 1; font: inherit; font-weight: 500;
    color: var(--accent); background: none; border: 1px solid var(--bordure); border-radius: .4rem; padding: .35rem .6rem; cursor: pointer; }
  .burger:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .theme { grid-column: 3; }
  nav.ouvert a { padding: .7rem .2rem; border-top: 1px solid var(--bordure); }
}
@media (max-width: 30rem) { .nom span { display: none; } .logo { width: 40px; height: 40px; } .burger span { display: none; }
  .titre-site { font-size: 1.05rem; gap: .45rem; } .nom { white-space: normal; } }
.signaler { margin: 0 0 .6rem; font-weight: 500; }
.pied { margin-top: 3rem; border-top: 1px solid var(--bordure); background: var(--fond-doux); font-size: .9rem;
  color: var(--encre-douce); padding: 1rem 0; }
</style>

<style>
/* Règles qui dépendent de la classe « js » de <html> (posée par le script de thème) : hors du style « scoped »,
   où :global() ne s'applique pas à un sélecteur composé. */
@media (max-width: 48rem) {
  html:not(.js) .entete .burger { display: none; }
  html.js .entete nav { display: none; }
  html.js .entete nav.ouvert { display: flex; flex-direction: column; gap: 0; overflow: visible; white-space: normal;
    padding-bottom: 0; }
}
</style>
