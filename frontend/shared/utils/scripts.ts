// Scripts en ligne du site (étape 19) : partagés entre la configuration Nuxt, les pages et la CSP du serveur.

// Thème choisi par le visiteur, appliqué avant l'affichage (évite un flash du mauvais thème) ; classe « js » : le
// menu burger ne replie la navigation que si JavaScript est actif (sans JavaScript, elle reste visible).
export const SCRIPT_THEME =
  "document.documentElement.classList.add('js');try{var t=localStorage.getItem('theme');if(t==='clair'||t==='sombre')document.documentElement.dataset.theme=t}catch(e){}"

// Données structurées (JSON-LD) : « < » échappé, pour qu'aucun texte (titre, définition…) ne puisse fermer
// la balise <script> et injecter du HTML (revue du 04/11/2026, I3).
export const jsonLd = (donnees: unknown) => JSON.stringify(donnees).replace(/</g, '\\u003c')
