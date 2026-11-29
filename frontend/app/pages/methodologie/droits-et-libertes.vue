<script setup lang="ts">
// Jalon 2 : question étudiée, hypothèse H, hypothèse contraire H0, définitions et facteurs confondants, publiés
// AVANT les séries (définitions du jalon 2 v0.6, § 1 ; décision du porteur du 08/11/2026 : aucun verdict).
// Texte de référence : docs/jalon2/jalon2-definitions.md ; textes de méthode des indicateurs lus dans l'API.
import type { Definition } from '~/composables/useObservatoire'
import { ancienneAncre, ancreIndicateur, indicateurParAncien } from '#shared/utils/indicateurs'

const { data: definitions, error } = await useFetch<Definition[]>('/api/indicateurs', { key: 'definitions' })
const { data: correspondance, error: eCorr } = await useFetch<{ titre: string; chemin: string; famille: string; note: string }[]>(
  '/api/droits-et-libertes/correspondance', { key: 'correspondance' })
exigerDonnees(error, eCorr)
const nomFamille = (f: string) => f === 'article' ? "selon l'article cité (règles de lecture)"
  : f === 'ignorée' ? 'ignorée (ne désigne pas une norme)' : `${f}. ${FAMILLES_NORMES.find(x => String(x.n) === f)?.nom ?? ''}`
const ORDRE = ['H', 'C1', 'C3a', 'C3b', 'C5', 'FC']
// Jalon 4, lot 4 : codes publics (C2…) à la place des codes de travail ; références de décision et dates de
// travail réservées à l'historique des méthodes. La table de correspondance est un document daté, cité tel quel,
// sauf la mention de qui a décidé (anonymat, charte § 6 bis).
const codePublic = (d: Definition) => indicateurParAncien(d.code)?.code ?? ''
const intitule = (d: Definition) => indicateurParAncien(d.code)?.nom ?? (d.code === 'FC' ? 'Facteurs confondants' : d.intitule)
const net = (t: string) => t
  .replace(/\s*\(relecture juridique, décision du porteur du [\d/]+\s*\)?/, ' (après relecture juridique)')
  .replace(/décision du porteur du [\d/]+\s*:\s*/, '')
  .replace(/\s*\(\d{2}\/\d{2}\/\d{4}\)/, '')
const indicateurs = computed(() => ORDRE.map(c => (definitions.value ?? []).find(d => d.code === c)).filter(Boolean) as Definition[])


useSeoMeta({
  title: 'Droits et libertés : question étudiée et hypothèse',
  description: "Question étudiée, hypothèse publiée, hypothèse contraire, définitions et facteurs confondants des indicateurs sur les censures du Conseil constitutionnel depuis 2010, publiés avant les résultats.",
})
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink to="/methodologie">Méthodologie</NuxtLink> › Droits et libertés
    </FilAriane>
    <h1>Droits et libertés&nbsp;: question étudiée et hypothèse</h1>
    <p class="chapo">Cette page présente ce que le site cherche à mesurer sur les censures du
      <Terme slug="conseil-constitutionnel">Conseil constitutionnel</Terme> depuis 2010, et comment. Elle est publiée
      avant les résultats&nbsp;: les définitions ont été fixées avant tout calcul, et toute modification ultérieure
      est datée et justifiée.</p>

    <h2>Question étudiée</h2>
    <p class="question">Depuis 2010, les lois votées par le Parlement méconnaissent-elles plus souvent les droits et
      libertés garantis par le bloc de constitutionnalité, <strong>selon les constats du Conseil constitutionnel</strong>&nbsp;?</p>
    <p>Le site ne qualifie aucune loi d'inconstitutionnelle de lui-même&nbsp;: il compte ce que le juge
      compétent a jugé, et mesure ce qui a échappé à son contrôle. Le bloc de constitutionnalité réunit la
      Constitution du 4 octobre 1958, la Déclaration des droits de l'homme et du citoyen de 1789, le Préambule de la
      Constitution de 1946 et la Charte de l'environnement.</p>

    <h2>Hypothèse et hypothèse contraire</h2>
    <div class="hypotheses">
      <section class="carte" aria-labelledby="h">
        <h3 id="h">Hypothèse publiée</h3>
        <p>La part des lois promulguées dont au moins une disposition a été déclarée contraire aux droits et libertés
          (familles 1, 2, 3 et 5 ci-dessous), en <Terme slug="decision-dc">DC</Terme> ou en
          <Terme slug="qpc">QPC</Terme> dans les 5 ans suivant la promulgation, augmente d'une législature à l'autre,
          de la 13e (à partir de 2010) à la 17e.</p>
      </section>
      <section class="carte" aria-labelledby="h0">
        <h3 id="h0">Hypothèse contraire</h3>
        <p>Cette part est stable ou baisse.</p>
      </section>
    </div>
    <p><strong>Le site ne tranche pas entre l'hypothèse et l'hypothèse contraire</strong> et ne fixe aucun critère de verdict&nbsp;: il publie les
      séries, avec leurs effectifs, leur <Terme slug="marge-d-incertitude">marge d'incertitude</Terme> et les facteurs confondants. C'est au lecteur
      d'en tirer ses conclusions.</p>

    <h2>Facteurs confondants</h2>
    <p>Une variation du nombre de censures ne vient pas forcément de la qualité des lois. Elle peut aussi venir de
      l'un des facteurs suivants, publiés à côté des séries, sans commentaire&nbsp;:</p>
    <ul>
      <li><strong>Taux de saisine</strong>&nbsp;: la part des lois déférées au Conseil avant leur promulgation dépend de
        l'opposition (il faut soixante députés ou soixante sénateurs, <Terme slug="saisine">article 61</Terme> de la
        Constitution). Moins de saisines, c'est moins d'occasions de censure en DC.</li>
      <li><strong>Composition du Conseil</strong>&nbsp;: membres qui ont siégé, lus dans chaque décision («&nbsp;où
        siégeaient&nbsp;»), avec les dates officielles de leurs fonctions publiées par le Conseil.</li>
      <li><strong>Jurisprudence</strong>&nbsp;: seuls sont signalés les changements que le Conseil décrit lui-même dans
        ses commentaires ou ses bilans, cités avec leur source et leur date. Le site n'en choisit aucun, et le
        dit s'il n'en trouve pas.</li>
      <li><strong>Volume législatif</strong>&nbsp;: le nombre de lois promulguées.</li>
      <li><strong>Activité QPC</strong>&nbsp;: le nombre de décisions QPC rendues chaque année.</li>
    </ul>

    <h2>Les indicateurs</h2>
    <dl class="indicateurs">
      <dt><NuxtLink to="/indicateurs/droits-et-libertes">Atteintes aux droits et libertés</NuxtLink> (C2)</dt>
      <dd>Part des lois censurées pour atteinte aux droits et libertés&nbsp;: la série qui correspond à l'hypothèse, par
        législature de promulgation.</dd>
      <dt><NuxtLink to="/indicateurs/droits-et-libertes/familles">Censures par famille de normes</NuxtLink> (C3)</dt>
      <dd>Lois censurées au fond, toutes les familles, y compris celles qui n'entrent pas dans C2&nbsp;; DC et QPC
        séparément et ensemble.</dd>
      <dt><NuxtLink to="/indicateurs/droits-et-libertes/lois-jamais-examinees">Lois jamais examinées</NuxtLink> (C4)</dt>
      <dd>Part des lois promulguées dont aucune disposition n'a été examinée, ni en DC ni en QPC.</dd>
      <dt><NuxtLink to="/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable">Lois censurées sans contrôle préalable</NuxtLink> (C5)</dt>
      <dd>Parmi les lois censurées en QPC, part de celles qui n'avaient jamais été déférées avant leur promulgation,
        par époque de la loi. Une loi jamais déférée n'est pas pour autant inconstitutionnelle ni illégitime&nbsp;:
        elle tient sa légitimité de la Constitution et de son adoption par le Parlement, composé d'élus. C5 mesure
        ce que le contrôle avant promulgation n'a pas vu.</dd>
      <dt><NuxtLink to="/indicateurs/conseil-constitutionnel/cavaliers">Cavaliers législatifs</NuxtLink> (C6)</dt>
      <dd>Cavaliers législatifs, cavaliers financiers ou sociaux et règle de l'entonnoir. C'est un indicateur de
        qualité de la procédure législative, pas un signe d'atteinte aux libertés&nbsp;: il n'entre pas dans C2.</dd>
      <dt><NuxtLink to="/indicateurs/droits-et-libertes#facteurs">Facteurs confondants</NuxtLink></dt>
      <dd>Taux de saisine, volume législatif et activité QPC, sur les mêmes périodes que C2.</dd>
    </dl>
    <p>Le texte complet de chaque définition, avec sa version et sa date, figure plus bas et sur la page
      <NuxtLink to="/methodologie">méthodologie</NuxtLink>.</p>

    <h2>Ce qui est compté</h2>
    <p>Une <strong>censure au fond</strong> est un article, ou une partie d'article, déclaré «&nbsp;contraire à la
      Constitution&nbsp;» dans le dispositif d'une décision, pour un motif autre que la procédure. Les cavaliers (comptés
      dans C6), les autres vices de procédure et les déclassements sont exclus. Chaque censure est rattachée à la loi
      qui a écrit la disposition («&nbsp;dans sa rédaction résultant de la loi n°&nbsp;…&nbsp;»), à sa date de promulgation.</p>
    <ul>
      <li><strong>Décisions DC</strong>&nbsp;: contrôle avant promulgation, lois ordinaires et organiques.</li>
      <li><strong>Décisions QPC</strong>&nbsp;: contrôle après promulgation, depuis le 1er mars 2010&nbsp;; non-conformités
        totales, partielles et de date à date. Les dispositions écrites par une ordonnance sont comptées à part&nbsp;:
        le texte n'a pas été voté article par article.</li>
    </ul>

    <h3>Familles de normes</h3>
    <p>La norme méconnue est lue dans les <strong>tables analytiques</strong> du Conseil constitutionnel, où le
      Conseil range lui-même chaque passage de ses décisions dans son plan de classement. Une table de correspondance
      relie chaque rubrique de ce plan à l'une des familles ci-dessous&nbsp;; elle a été écrite avant tout calcul et
      elle est <a href="#correspondance">publiée plus bas</a>. Les familles sont un regroupement établi par le site, proche des
      classements de la doctrine (G.&nbsp;Drago&nbsp;; L.&nbsp;Favoreu et al.), et relu par un juriste. Les décisions que les tables ne couvrent pas encore sont classées par des
      règles de lecture du texte, avec la mention «&nbsp;classement provisoire&nbsp;».</p>
    <TableauDefilant libelle="Familles de normes">
      <caption>Familles de normes du bloc de constitutionnalité</caption>
      <thead><tr><th>Famille</th><th>Normes</th><th>Droits et libertés (C2)</th></tr></thead>
      <tbody>
        <tr v-for="f in FAMILLES_NORMES" :key="f.n">
          <td>{{ f.n }}. {{ f.nom }}</td><td>{{ typo(f.normes) }}</td><td>{{ f.h ? 'oui' : 'non' }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <ul>
      <li>Une censure rangée à la fois sous un droit (familles 1 à 5) et sous une règle d'organisation (famille 6)
        compte dans la famille du droit.</li>
      <li>Une censure rangée sous deux droits de familles différentes compte dans chacune&nbsp;: les séries par
        famille ne s'additionnent donc pas. Une loi entre dans C2 dès qu'une de ses censures relève d'une des
        familles 1, 2, 3 ou 5.</li>
    </ul>

    <h3>Deux séries côte à côte</h3>
    <p>Environ un tiers des décisions QPC avec censure au fond ne désignent pas la loi qui a écrit la disposition,
      seulement l'article d'un code. Leur loi est alors retrouvée par l'historique des versions de l'article
      (<a href="https://www.legifrance.gouv.fr/" rel="external">Légifrance</a>)&nbsp;: c'est un <strong>rattachement
      probable</strong>, juste dans 72 à 80&nbsp;% des cas relus. C2 et C3 sont donc publiés en deux séries, sans série
      principale&nbsp;: l'une avec les seules QPC dont la décision cite la loi, l'autre qui y ajoute les rattachements
      probables. Ces décisions datent surtout de 2010 à 2013&nbsp;: les écarter réduirait les censures des premières
      législatures observées, les inclure introduit des erreurs. Les deux séries permettent de voir si une tendance
      résiste à ce choix.</p>

    <h3>Horizon de 5 ans</h3>
    <p>Une loi récente a eu moins de temps pour être contestée en QPC. Pour comparer les législatures à âge égal,
      C2 et C3 ne comptent que les censures QPC intervenues dans les <strong>5 ans</strong> suivant la promulgation
      (le délai médian constaté est de 5,2 ans). Une législature dont les lois n'ont pas toutes atteint 5 ans est
      signalée comme incomplète pour sa partie QPC&nbsp;: les lois de la 17e législature ne seront comparables qu'à
      partir de 2029-2031. La partie DC est disponible immédiatement. La série sans limite de délai est donnée à
      côté.</p>

    <h3>Effectifs et marge d'incertitude</h3>
    <p>Chaque part est publiée avec ses effectifs (par exemple «&nbsp;12 lois sur 150&nbsp;») et une <Terme slug="marge-d-incertitude">marge
      à 95&nbsp;%</Terme> calculée par la méthode de Wilson, adaptée aux petits effectifs. Quand les marges de deux législatures se recouvrent
      largement, l'écart entre elles peut venir du seul hasard. Cette marge n'est pas un critère de verdict&nbsp;; elle
      est distincte de la précision des règles de lecture, publiée à part.</p>

    <h2>Croiser des mesures aux biais différents</h2>
    <p>Aucun indicateur ne prouve quelque chose à lui seul. Les mesures sont croisées parce que leurs biais
      diffèrent&nbsp;: un même sens d'évolution renforce un constat, une divergence est publiée comme telle.</p>
    <TableauDefilant libelle="Mesures croisées">
      <caption>Qui déclenche le contrôle, et ce que chaque mesure neutralise</caption>
      <thead><tr><th>Mesure</th><th>Qui déclenche le contrôle</th><th>Biais principal</th><th>Ce qu'elle neutralise</th></tr></thead>
      <tbody>
        <tr><td>C3, partie DC, rapportée aux lois déférées</td><td>l'opposition (60 députés ou 60 sénateurs), le Premier ministre, les présidents des assemblées</td><td>jurisprudence et composition du Conseil</td><td>le taux de saisine</td></tr>
        <tr><td>C3, partie QPC</td><td>des justiciables, à l'occasion d'un procès, après filtrage par le Conseil d'État ou la Cour de cassation</td><td>délai, filtrage des cours suprêmes, même juge</td><td>le comportement de l'opposition</td></tr>
        <tr><td>Arrêts de la Cour européenne des droits de l'homme (suite prévue)</td><td>des requérants, après épuisement des recours internes</td><td>délai de plusieurs années</td><td>le juge lui-même (juge extérieur, autre texte)</td></tr>
      </tbody>
    </TableauDefilant>

    <h2>Sources</h2>
    <ul>
      <li>DILA — fonds CONSTIT&nbsp;: texte intégral des décisions DC et QPC depuis 1959, Licence ouverte 2.0.</li>
      <li>Conseil constitutionnel — tables analytiques (classement des passages des décisions) et liste officielle
        des membres depuis 1959, <a href="https://www.conseil-constitutionnel.fr/" rel="external">conseil-constitutionnel.fr</a>&nbsp;;
        les tables sont citées avec leur source, sans altération.</li>
      <li>Sénat — liste des lois promulguées (<a href="https://data.senat.fr/dosleg/" rel="external">data.senat.fr</a>),
        contrôlée par DOLE et les dossiers législatifs de l'Assemblée nationale.</li>
      <li>DILA — Légifrance, par l'API PISTE&nbsp;: historique des versions des articles de code, pour les
        rattachements probables.</li>
    </ul>
    <p>Aucune lecture automatisée par intelligence artificielle n'est utilisée&nbsp;: les règles de lecture sont
      écrites, testées sur des décisions réelles, et leur précision mesurée est publiée. Les définitions ont été
      relues par un juriste avant tout calcul&nbsp;; la table de correspondance n'a pas encore été relue ligne à ligne.</p>

    <h2 id="correspondance">Table de correspondance</h2>
    <p>Chaque rubrique des tables analytiques du Conseil constitutionnel (intitulés, du deuxième niveau vers le bas) est
      rattachée à une famille. La ligne la plus précise l'emporte&nbsp;; une rubrique absente prend la famille de sa
      rubrique parente. Version du 11 novembre 2026, révisée après la relecture juridique.</p>
    <details class="correspondance">
      <summary>Afficher les {{ correspondance?.length }} lignes de la table</summary>
      <TableauDefilant class="large" libelle="Table de correspondance">
        <caption>Rubriques des tables analytiques du Conseil constitutionnel et familles de normes</caption>
        <thead><tr><th>Titre des tables</th><th>Rubrique</th><th>Famille</th><th>Note</th></tr></thead>
        <tbody>
          <tr v-for="(c, i) in correspondance" :key="i">
            <td class="source">{{ typo(net(c.titre.replace(/^Titres? /, ''))) }}</td><td>{{ typo(c.chemin) }}</td><td>{{ nomFamille(c.famille) }}</td><td class="source">{{ typo(net(c.note)) }}</td>
          </tr>
        </tbody>
      </TableauDefilant>
    </details>

    <h2>Définitions</h2>
    <article v-for="d in indicateurs" :key="d.code" class="carte definition">
      <h3 :id="ancreIndicateur(d.code)"><span v-if="ancienneAncre(d.code) !== ancreIndicateur(d.code)" :id="ancienneAncre(d.code)" /><NuxtLink :to="indicateurParAncien(d.code)?.page ?? '/indicateurs/droits-et-libertes#facteurs'">{{ intitule(d) }}<template v-if="codePublic(d)"> ({{ codePublic(d) }})</template></NuxtLink> <span class="source">(version {{ d.version }} du {{ dateFr(d.date) }})</span></h3>
      <p><TexteMethode :texte="d.texte_methode" /></p>
    </article>
  </div>
</template>

<style scoped>
.question { font-size: 1.15rem; max-width: 50rem; border-left: 3px solid var(--accent); padding-left: 1rem; }
.hypotheses { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1rem; margin: 1rem 0; }
.hypotheses h3 { margin-top: 0; }
@media (max-width: 52rem) { .hypotheses { grid-template-columns: minmax(0, 1fr); } }
.indicateurs { max-width: 50rem; }
.indicateurs dt { margin-top: .8rem; }
.indicateurs dd { margin: .2rem 0 0 1.2rem; }
.definition { margin: 1rem 0; }
.correspondance summary { cursor: pointer; color: var(--accent); margin: .5rem 0; }
.definition h3 { margin-top: 0; }
</style>
