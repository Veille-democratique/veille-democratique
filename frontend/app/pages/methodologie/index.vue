<script setup lang="ts">
import type { Definition } from '~/composables/useObservatoire'
import { ancienneAncre, ancreIndicateur, indicateurParAncien, cheminMethode } from '#shared/utils/indicateurs'
const { data: definitions, error: erreurDefinitions } = await useFetch<Definition[]>('/api/indicateurs', { key: 'definitions' })
exigerDonnees(erreurDefinitions)
// Jalon 1 : parcours « comment ce chiffre est produit » ; jalon 2 : méthode publiée avant les résultats.
// Jalon 4, lot 6 : nom et code public en titre ; références de décision renvoyées à l'historique des méthodes.
const titreDefinition = (d: Definition) => {
  const i = indicateurParAncien(d.code)
  return i ? `${i.nom} (${i.code})` : d.code === 'FC' ? 'Facteurs confondants' : d.intitule
}
// Page des chiffres de chaque indicateur (demande du porteur du 22/11/2026 : de la définition vers les mesures)
const pageDefinition = (d: Definition) => indicateurParAncien(d.code)?.page ?? (d.code === 'FC' ? '/indicateurs/droits-et-libertes#facteurs' : d.code === 'HI' ? '/indicateurs/49-3#depuis-1958' : d.code === 'HC' ? '/indicateurs/conseil-constitutionnel#depuis-1959' : null)
// HI : série depuis 1958 des pages 49.3 et motions de censure (phase E, 30/11/2026) ; HC : censures en DC depuis
// 1959, page « Contrôle des lois » (phase E, 01/12/2026)
const JALON1 = ['I1', 'I2', 'HI', 'I3', 'HC']
const jalon1 = computed(() => (definitions.value ?? []).filter(d => JALON1.includes(d.code)))
// Actes du Gouvernement (phase D, 29/11/2026) : section à part, hors des droits et libertés
const ACTES = ['DS', 'OR', 'RE']
const jalon2 = computed(() => (definitions.value ?? []).filter(d => !JALON1.includes(d.code) && !ACTES.includes(d.code)))
const actes = computed(() => (definitions.value ?? []).filter(d => ACTES.includes(d.code)))
useSeoMeta({ title: 'Méthodologie', description: "Définitions des indicateurs, règles de calcul, sources, corrections et principes de présentation du site." })
</script>

<template>
  <div>
    <FilAriane page="Méthodologie" />
    <h1>Méthodologie</h1>
    <p class="chapo">Le site présente des faits vérifiables, tirés de sources publiques primaires. Les indicateurs
      sont définis à l'avance&nbsp;; toute modification de méthode crée une nouvelle version, datée et justifiée.</p>

    <h2>Principes</h2>
    <ol>
      <li>Indicateurs définis a priori et documentés publiquement.</li>
      <li>Chaque donnée est traçable jusqu'à sa source primaire (identifiant, lien, date de vérification).</li>
      <li>Séparation stricte entre faits et interprétations.</li>
      <li>Reproductibilité&nbsp;: méthodes publiées, données et code ouverts.</li>
      <li>Ouverture à la critique.</li>
      <li>Présentation au service de la lecture&nbsp;: axes partant de zéro pour les quantités, échelles cohérentes entre
        niveaux de détail, aucun effet qui exagère une variation, respect du réglage «&nbsp;réduire les animations&nbsp;»,
        texte et tableau de données à côté de chaque graphique.</li>
    </ol>

    <h2>Définitions des indicateurs</h2>
    <p>Chaque définition porte sa version et sa date&nbsp;; les changements de méthode sont datés et justifiés dans
      l'<NuxtLink to="/comprendre/historique-des-methodes">historique des méthodes</NuxtLink>.</p>
    <article v-for="d in jalon1" :key="d.code" class="carte definition">
      <h3 :id="ancreIndicateur(d.code)"><span v-if="ancienneAncre(d.code) !== ancreIndicateur(d.code)" :id="ancienneAncre(d.code)" /><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">{{ titreDefinition(d) }}</NuxtLink><template v-else>{{ titreDefinition(d) }}</template> <span class="source">(version {{ d.version }} du {{ dateFr(d.date) }})</span></h3>
      <p><TexteMethode :texte="d.texte_methode" /></p>
      <p><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">Voir les chiffres</NuxtLink><template v-if="pageDefinition(d)"> · </template><NuxtLink :to="cheminMethode(d.code)">Comment ce chiffre est produit&nbsp;: parcours des données et code du calcul</NuxtLink></p>
    </article>

    <template v-if="jalon2.length">
      <h2>Droits et libertés&nbsp;: définitions publiées avant les résultats</h2>
      <p>Ces indicateurs portent sur les censures du Conseil constitutionnel depuis 2010. Leur méthode est publiée
        avant leurs séries&nbsp;: la question étudiée, l'hypothèse, l'hypothèse contraire et les facteurs confondants
        sont présentés sur la page <NuxtLink to="/methodologie/droits-et-libertes">question étudiée et hypothèse</NuxtLink>.</p>
      <article v-for="d in jalon2" :key="d.code" class="carte definition">
        <h3 :id="ancreIndicateur(d.code)"><span v-if="ancienneAncre(d.code) !== ancreIndicateur(d.code)" :id="ancienneAncre(d.code)" /><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">{{ titreDefinition(d) }}</NuxtLink><template v-else>{{ titreDefinition(d) }}</template> <span class="source">(version {{ d.version }} du {{ dateFr(d.date) }})</span></h3>
        <p><TexteMethode :texte="d.texte_methode" /></p>
          <p><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">Voir les chiffres</NuxtLink><template v-if="pageDefinition(d)"> · </template><NuxtLink :to="cheminMethode(d.code)">Comment ce chiffre est produit&nbsp;: parcours des données et code du calcul</NuxtLink></p>
      </article>
    </template>

    <template v-if="actes.length">
      <h2>Actes du Gouvernement</h2>
      <p>Ces indicateurs portent sur des actes du Gouvernement lui-même, publiés au Journal officiel, hors du
        Parlement. Ce que chaque série mesure, ce qu'elle ne mesure pas et ce qui peut la faire varier est écrit en
        tête de chaque page et sur la <NuxtLink to="/synthese">vue d'ensemble</NuxtLink>.</p>
      <article v-for="d in actes" :key="d.code" class="carte definition">
        <h3 :id="ancreIndicateur(d.code)"><span v-if="ancienneAncre(d.code) !== ancreIndicateur(d.code)" :id="ancienneAncre(d.code)" /><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">{{ titreDefinition(d) }}</NuxtLink><template v-else>{{ titreDefinition(d) }}</template> <span class="source">(version {{ d.version }} du {{ dateFr(d.date) }})</span></h3>
        <p><TexteMethode :texte="d.texte_methode" /></p>
        <p><NuxtLink v-if="pageDefinition(d)" :to="pageDefinition(d)!">Voir les chiffres</NuxtLink><template v-if="pageDefinition(d)"> · </template><NuxtLink :to="cheminMethode(d.code)">Comment ce chiffre est produit&nbsp;: parcours des données et code du calcul</NuxtLink></p>
      </article>
    </template>

    <h2>Listes de mots</h2>
    <p>Une partie du site compte certaines expressions dans les débats de l'Assemblée nationale et du Sénat, chaque chambre à part. Elle est
      <strong>moins factuelle</strong> que le reste du site&nbsp;: le choix des mots est en partie arbitraire, et
      chaque occurrence est classée par un modèle de langue (interprétation automatisée). Question étudiée, listes,
      classement, fiabilité mesurée et limites&nbsp;: page <NuxtLink to="/methodologie/listes-de-mots">listes de
      mots&nbsp;: méthode</NuxtLink>. Seuls les <strong>emplois</strong> d'une expression sont comptés&nbsp;; les mises à
      distance sont données à côté, jamais additionnées.</p>
    <DefinitionsListes forme="cartes" />

    <h2>Règles communes</h2>
    <ul>
      <li><strong>Thèmes des lois</strong>&nbsp;: attribués par le Sénat (liste des lois promulguées de
        <a href="https://data.senat.fr/dosleg/" rel="external">data.senat.fr</a>), rattachés à chaque loi par son numéro,
        collectés chaque nuit. Ils servent à filtrer les listes et aux <NuxtLink to="/themes">pages par thème</NuxtLink>&nbsp;;
        ils n'entrent dans le calcul d'aucun indicateur.</li>
      <li><strong>Périodes</strong>&nbsp;: {{ periodeEnumeree() }} législatures (indicateurs droits et libertés&nbsp;: lois
        promulguées de la 13e législature, à partir de 2010, à la 17e)&nbsp;; années parlementaires (octobre à septembre)&nbsp;;
        sessions déterminées par la date selon l'article 28 de la Constitution (session ordinaire du premier jour
        ouvrable d'octobre au dernier jour ouvrable de juin, session extraordinaire en dehors).</li>
      <li><strong>Rattachement des motions aux scrutins</strong>&nbsp;: référence de scrutin lue dans le dossier législatif
        quand elle existe&nbsp;; sinon, ordre chronologique (chaque scrutin est rattaché à la motion non encore rattachée,
        de même alinéa, déposée le plus tôt dans les 10 jours précédant le vote). En 15e législature, les motions sont
        rattachées à l'engagement par dossier et date. Le mode de rattachement est affiché pour chaque motion.</li>
      <li><strong>Décisions du Conseil constitutionnel</strong>&nbsp;: rattachées à la législature selon leur date&nbsp;; issue
        lue dans le champ «&nbsp;solution&nbsp;» de CONSTIT&nbsp;; décisions sur les traités présentées à part. Les rares décisions
        absentes du fonds CONSTIT (par exemple la décision 2022-847 DC sur la loi de finances pour 2023) sont lues sur
        le site du Conseil constitutionnel, jusqu'à leur publication dans le fonds.</li>
      <li><strong>Composition de l'Assemblée</strong>&nbsp;: mandats de groupe datés (référentiel AMO30), affichée sans
        commentaire pour tenir compte de la situation de majorité&nbsp;; groupes placés comme dans l'hémicycle
        (moyenne des numéros de siège de leurs membres), de gauche à droite vu du fauteuil du président.</li>
      <li><strong>Composition du Sénat</strong>&nbsp;: appartenances aux groupes datées, comptées pendant les mandats de
        sénateur (base des sénateurs, data.senat.fr), avec le nom de chaque groupe à la date choisie. Le Sénat ne publie
        ni couleur de groupe ni place dans l'hémicycle&nbsp;: groupes rangés par effectif, d'une seule couleur.</li>
      <li><strong>Corrections</strong>&nbsp;: tout écart entre la valeur publiée par une source et la valeur retenue est
        consigné et justifié — <NuxtLink to="/sources-et-corrections">voir la liste</NuxtLink>.</li>
    </ul>

    <h2>Sources et licences</h2>
    <ul>
      <li>Assemblée nationale — dossiers législatifs, scrutins, acteurs, mandats et organes (data.assemblee-nationale.fr), Licence ouverte.</li>
      <li>DILA — fonds CONSTIT (décisions du Conseil constitutionnel) et DOLE (dossiers législatifs), Licence ouverte 2.0&nbsp;;
        données téléchargées sur echanges.dila.gouv.fr (noms et dates des fichiers&nbsp;: page
        <NuxtLink to="/sources-et-corrections">sources et corrections</NuxtLink>).</li>
      <li>Conseil constitutionnel — pages des décisions absentes du fonds CONSTIT (conseil-constitutionnel.fr), repérées
        par le plan du site.</li>
      <li>Conseil constitutionnel — tables analytiques des décisions (classement des passages par le Conseil) et liste
        officielle des membres depuis 1959, citées sans altération avec leur source.</li>
      <li>Assemblée nationale — comptes rendus intégraux de la séance publique (data.assemblee-nationale.fr),
        Licence ouverte&nbsp;: listes de mots.</li>
      <li>Sénat — liste des lois promulguées et thèmes des lois (<a href="https://data.senat.fr/dosleg/" rel="external">data.senat.fr</a>).</li>
      <li>Sénat — comptes rendus intégraux de la séance publique, appartenances des sénateurs aux groupes et base des
        sénateurs (<a href="https://data.senat.fr/" rel="external">data.senat.fr</a>), Licence ouverte&nbsp;: listes de mots.</li>
      <li>DILA — <a href="https://www.legifrance.gouv.fr/" rel="external">Légifrance</a>, via l'API Légifrance (plateforme
        PISTE), Licence ouverte 2.0&nbsp;: historique des versions des articles de code, pour les rattachements probables des
        décisions QPC&nbsp;; chaque rattachement indique la date de consultation et renvoie à l'article.</li>
    </ul>
  </div>
</template>

<style scoped>
.definition { margin: 1rem 0; }
.definition h3 { margin-top: 0; }
</style>
