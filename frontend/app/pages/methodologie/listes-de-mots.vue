<script setup lang="ts">
// Jalon 3 : méthode des listes de mots (docs/jalon3/jalon3-definitions.md ; décisions du porteur du 16 au 19/11/2026).
// Partie signalée « moins factuelle » (décision du 16/11) ; classement = interprétation automatisée, consignes
// publiées en entier (lues dans l'API), mesures de fiabilité de la v7 (utils/listes.ts).
import { CLASSES, MESURE_V7, MESURE_V9, MESURE_V10, NOMS_CLASSES, etatRelecture, pourcentage, type Relecture } from '~/utils/listes'

interface Consignes { consignes: string; import: string; modele: string; texte: string; relecture?: Record<string, Relecture> }
interface Temoin { annee: number; legislature: number | null; mots: number; amendement: number | null; commission: number | null; article: number | null }
const { data: consignes, error: e1 } = await useFetch<Consignes>('/api/listes/consignes', { key: 'listes-consignes' })
const { data: temoins, error: e2 } = await useFetch<{ temoins: Temoin[] }>('/api/listes/temoins', { key: 'listes-temoins' })
// Jalon 5 : mots témoins du Sénat, publiés à part (taux propres à chaque chambre)
const { data: temoinsSenat, error: e3 } = await useFetch<{ temoins: Temoin[] }>('/api/listes/temoins', {
  key: 'listes-temoins-senat', query: { chambre: 'senat' },
})
exigerDonnees(e1, e2, e3)
const millions = (n: number) => (n / 1e6).toLocaleString('fr-FR', { maximumFractionDigits: 1 })
const taux = (x: number | null) => x === null ? '—' : Math.round(x).toLocaleString('fr-FR')
// Exemple de lecture du tableau des mots témoins (une année pleine, une seule législature).
const exemple = computed(() => temoins.value?.temoins.find(t => t.annee === 2018))

useSeoMeta({
  title: 'Listes de mots : méthode',
  description: "Question étudiée, listes et familles d'expressions, classement automatisé des occurrences, fiabilité mesurée, épreuve de robustesse et limites des indicateurs de listes de mots dans les débats de l'Assemblée nationale et du Sénat.",
})
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink to="/methodologie">Méthodologie</NuxtLink> › Listes de mots
    </FilAriane>
    <h1>Listes de mots&nbsp;: méthode</h1>
    <p class="chapo">Le site compte certaines expressions dans les comptes rendus des débats de l'Assemblée
      nationale et du Sénat, pour voir quand elles apparaissent, qui les emploie et quand elles atteignent le banc du
      Gouvernement. Cette page décrit toute la méthode, avec ses limites.</p>

    <p class="avertissement" role="note"><strong>Partie moins factuelle que le reste du site.</strong> Le choix des
      expressions est en partie arbitraire, et chaque occurrence est classée par un modèle de langue&nbsp;: ce
      classement est une <strong>interprétation automatisée, à vérifier</strong>, qui ne constitue ni un jugement sur
      les orateurs ni une décision juridique. Tous les extraits restent consultables avec leur classement et sa
      justification.</p>

    <h2 id="question">Question étudiée</h2>
    <p class="question">Dans les débats en séance publique, certaines expressions servent à <strong>disqualifier les
      arbitres</strong> (juges, Conseil constitutionnel, élections) ou à <strong>placer un adversaire hors de la
      communauté politique</strong>. Ces expressions se répandent-elles&nbsp;? Atteignent-elles le banc du
      Gouvernement&nbsp;? Et, dans les familles de termes qui désignent un même objet, les termes les plus marqués
      gagnent-ils sur les termes neutres&nbsp;?</p>
    <p>Le site publie la question, les définitions, les listes, les comptes et les extraits. Il ne tranche pas
      et ne fixe aucun critère de verdict&nbsp;: c'est au lecteur d'en tirer ses conclusions. Les listes sont organisées par
      <strong>fonction</strong> des mots, pas par camp politique.</p>
    <p>Sur les 13e à 17e législatures, les comptes sont des <strong>rétrospectives</strong>&nbsp;: ils montrent que la
      méthode retrouve des mots dont la diffusion est connue, ils ne mesurent rien et l'on n'en tire pas de
      conclusion. À partir de l'ouverture du <NuxtLink to="/indicateurs/listes-de-mots/registre">registre public</NuxtLink>
      des expressions,
      toute nouvelle expression est inscrite, avec sa date, <strong>avant</strong> d'être comptée.</p>

    <h2 id="corpus">Ce qui est compté</h2>
    <ul>
      <li><strong>Corpus</strong>&nbsp;: comptes rendus intégraux de la séance publique de l'Assemblée nationale
        depuis le 1er janvier 2010&nbsp;: en données ouvertes (format «&nbsp;syceron&nbsp;», data.assemblee-nationale.fr)
        pour les 15e, 16e et 17e législatures, depuis juin 2017&nbsp;; avant, pour la fin de la 13e et toute la 14e
        législature, les pages des comptes rendus publiées sur assemblee-nationale.fr, téléchargées une fois et lues
        avec les mêmes règles (<a href="#comparabilite">ce qui change entre les deux formats</a>). Seules des
        sources officielles servent au comptage&nbsp;; la presse n'est jamais une source de comptage.</li>
      <li><strong>Sénat</strong>&nbsp;: comptes rendus intégraux de la séance publique du Sénat (data.senat.fr), depuis
        le 1er janvier 2010, comptés avec les mêmes listes, les mêmes consignes et le même modèle. <a href="#chambres">Les
        chiffres des deux chambres sont séparés</a>.</li>
      <li><strong>Occurrence</strong>&nbsp;: une correspondance d'une expression, ou de l'une de ses variantes, dans un
        paragraphe du compte rendu. Deux emplois dans le même paragraphe font deux occurrences. Les interruptions sont
        comptées avec le reste et signalées.</li>
      <li><strong>Orateurs</strong>, lus dans le compte rendu et le référentiel des députés, jamais déduits du
        texte&nbsp;: <em>membre du Gouvernement</em> (qualité qui contient «&nbsp;ministre&nbsp;» ou «&nbsp;secrétaire
        d'État&nbsp;»), <em>député</em> (avec son groupe à la date de la séance&nbsp;; les non-inscrits ne forment pas
        un groupe), <em>sénateur</em> (avec son groupe à la date de la séance, lu dans la base des sénateurs),
        <em>autre orateur</em> (personne auditionnée, invitée&nbsp;: désignée par sa seule qualité, jamais comptée
        avec les parlementaires).</li>
    </ul>

    <h3 id="chambres">Assemblée nationale et Sénat</h3>
    <ul>
      <li>Les chiffres de chaque chambre sont donnés <strong>à part</strong>, au choix du lecteur, et ne sont jamais
        additionnés&nbsp;: les deux chambres n'ont ni le même nombre de membres, ni le même volume de parole, ni le
        même calendrier. Chaque taux est rapporté aux mots prononcés dans sa chambre.</li>
      <li>Le Sénat se lit <strong>par année</strong>&nbsp;: il est renouvelé par moitié tous les trois ans, sans
        législature comparable à celles de l'Assemblée.</li>
      <li>Le Sénat ne marque pas les <strong>interruptions</strong> dans ses comptes rendus&nbsp;: une interjection
        depuis les bancs y est comptée avec les sénateurs. Il en va de même à l'Assemblée avant juin 2017 (pages des
        13e et 14e législatures)&nbsp;: une interjection y est comptée avec les députés.</li>
      <li>Le compte rendu du Sénat ne donne pas le groupe de l'orateur&nbsp;: il est lu par son identifiant dans la
        base des sénateurs, avec le nom du groupe à la date de la séance.</li>
      <li>La fiabilité du classement a été mesurée sur des extraits de l'Assemblée. Au Sénat comme à l'Assemblée,
        toutes les occurrences de «&nbsp;Disqualifier les arbitres&nbsp;» et tous les emplois de «&nbsp;Hors de la
        communauté politique&nbsp;» sont relus une seconde fois.</li>
    </ul>

    <h3 id="comparabilite">De 2010 à juin 2017&nbsp;: les pages de l'Assemblée</h3>
    <p>L'Assemblée ne publie ses comptes rendus en données ouvertes que depuis juin 2017. Pour la fin de la 13e
      législature et la 14e, le site lit les pages publiées sur assemblee-nationale.fr (1&nbsp;942 séances,
      téléchargées une fois). L'orateur y est lu de la même façon&nbsp;: le nom en gras porte le lien vers la fiche du
      député, dont le numéro est celui des données de l'Assemblée, et son groupe est lu à la date de la séance dans
      le même référentiel. La qualité (ministre, rapporteur…) suit le nom.</p>
    <ul>
      <li><strong>Contrôles</strong>&nbsp;: de part et d'autre de juin 2017, le volume de parole par séance (de 30&nbsp;000
        à 34&nbsp;000 mots) et la fréquence des réactions de la salle (de 10 à 19 pour 10&nbsp;000 mots) restent du même
        ordre&nbsp;; le changement de format ne crée pas de rupture visible dans les dénominateurs des taux.</li>
      <li><strong>Fiabilité du classement</strong> sur la langue de ces années&nbsp;: 100 passages de 2010 à juin 2017 (50
        de l'Assemblée, 50 du Sénat), tirés au sort (graine 20261206) et classés à la main avant le modèle&nbsp;: 94
        accords sur 100, au-dessus du seuil de 90&nbsp;%.</li>
      <li><strong>Limites</strong>&nbsp;: ces pages ne marquent pas les interruptions (comptées avec les députés)&nbsp;;
        dans les mises en page de 2010 à 2013, «&nbsp;M. le président&nbsp;» n'a pas de lien vers sa fiche et il est
        rattaché au député nommé en tête de la présidence de séance (huit pages n'en donnent pas&nbsp;: environ 1&nbsp;000
        paragraphes de présidence y restent sans député rattaché).</li>
    </ul>

    <h3 id="plancher">Un plancher, pas un reflet du débat public</h3>
    <p>L'hémicycle est un lieu de parole encadré&nbsp;: registre soutenu, règlement, président de séance, compte rendu
      relu avant publication. Les expressions les plus marquées y passent moins qu'ailleurs. Les comptes du
      site mesurent ce qui est dit en séance&nbsp;; ils sont un <strong>plancher</strong> et sous-estiment
      probablement la diffusion de ces expressions dans le débat public. Un signal faible en séance peut donc
      compter.</p>

    <h2 id="listes">Listes et familles</h2>
    <p>Les expressions ont été choisies d'après des travaux publiés (C. Viktorovitch, O. Mannoni, S. Levitsky et
      D. Ziblatt, K. L. Scheppele, la revue <em>Le Grand Continent</em>), <strong>sans les chercher d'abord dans les
      comptes rendus</strong>. Chaque expression a une fiche au <NuxtLink to="/indicateurs/listes-de-mots/registre">registre
      public</NuxtLink>&nbsp;: variantes, voie d'entrée, date d'inscription, statut et limites connues. Aucune fiche
      n'est effacée.</p>
    <ul>
      <li><strong>Une liste</strong> réunit des expressions qui ont la même <em>fonction</em>&nbsp;: disqualifier les
        arbitres (D2)&nbsp;; placer un adversaire hors de la communauté politique (D3, l'ennemi intérieur)&nbsp;; et
        depuis le 26 novembre 2026, appliquer à la vie civile un cadre de la guerre ou de l'exception (D5&nbsp;;
        <a href="#v10">mesure</a>).</li>
      <li><strong>Une famille</strong> réunit des termes qui désignent le même <em>objet</em>, du plus neutre au plus
        marqué (D1)&nbsp;: migrations, mondialisation, étrangers sans titre de séjour, renvoi des étrangers,
        insécurité, militants écologistes, et depuis le 26 novembre 2026 surveillance de l'espace public (du terme
        fixé par la loi, «&nbsp;vidéoprotection&nbsp;», aux termes les plus marqués&nbsp;; <a href="#v9">mesure</a>).</li>
    </ul>
    <h3 id="i8b">Une sous-liste écartée&nbsp;: les régimes autoritaires</h3>
    <p>La liste «&nbsp;hors de la communauté politique&nbsp;» comptait une seconde sous-liste, les comparaisons avec un régime autoritaire (dictature, coup d'État,
      totalitaire, fasciste, nazi, Vichy, stalinien). Elle est <strong>écartée</strong> depuis le 19 novembre 2026&nbsp;:
      le sens propre y domine (60&nbsp;% des 2&nbsp;241 occurrences relèvent de l'histoire, de pays étrangers ou de la
      ville de Vichy), et la frontière entre un emploi et un sens propre ne s'est pas stabilisée d'une version des
      consignes à l'autre. L'incertitude qui en résulte, de l'ordre de 20 à 30&nbsp;% sur les comptes, dépasse les
      écarts à montrer. Un indicateur contestable est écarté plutôt que publié avec une réserve. Ses expressions
      restent au registre, avec la raison du retrait&nbsp;; la sous-liste pourra revenir avec une autre méthode.</p>

    <h2 id="indicateurs">Les indicateurs</h2>
    <p>Règle commune&nbsp;: seuls les <strong>emplois</strong> sont comptés. Les mises à distance sont données à côté,
      jamais additionnées aux emplois&nbsp;: les deux usages s'opposent. Le hors sujet est écarté, et le nombre
      d'indécis est publié. Les codes commencent par D (débats)&nbsp;: en majuscule
      quand l'indicateur a sa page, en minuscule quand il sert dans les autres pages.</p>
    <DefinitionsListes forme="liste" />
    <p class="source">Ces règles de présentation (dates données à partir de 2011, et de 2018 avant l'ajout des années 2010 à 2017, comptes par législature pour D2, années pour D1 et
      D3) ont été fixées après avoir vu les effectifs, et non les tendances&nbsp;; c'est écrit dans les
      définitions publiées, avec leur date.</p>

    <h3 id="reception">Réception en séance (D4)</h3>
    <p>Le compte rendu de l'Assemblée nationale décrit entre parenthèses la réaction de la salle&nbsp;: «&nbsp;Applaudissements
      sur les bancs du groupe…&nbsp;», «&nbsp;Protestations&nbsp;», «&nbsp;Exclamations&nbsp;», «&nbsp;Huées&nbsp;»… Ces notes sont
      écrites par les services de l'Assemblée&nbsp;: ce n'est pas un classement du site. Après chaque emploi, on lit la
      première note de réaction dans la suite de la phrase et la phrase suivante (300 caractères au plus, dans le même
      paragraphe)&nbsp;; une parenthèse qui n'est pas une réaction (un sigle, une précision) est sautée. Classes&nbsp;:
      applaudissements&nbsp;; protestations ou exclamations (avec huées, murmures, mouvements)&nbsp;; rires et sourires ne
      sont pas comptés.</p>
    <p>Avant toute publication, la règle a été éprouvée sur 100 emplois suivis d'une note, tirés au sort&nbsp;: la réaction
      répondait bien au passage de l'expression dans les 100 cas (97 en lecture stricte&nbsp;: trois réactions visaient
      plutôt une pique de la phrase suivante). Le critère, fixé à l'avance, était de 90.</p>
    <p>La salle réagit presque deux fois plus souvent depuis 2022 qu'avant, quels que soient les mots&nbsp;: une part brute
      mesurerait surtout ce changement. La part de chaque liste est donc divisée par celle de passages ordinaires de la
      même législature (20 000 mots tirés au sort, même règle)&nbsp;: c'est l'indice. Il n'est donné qu'à partir de 50
      emplois dans la législature, toujours avec le nombre de cas, et le graphique le prolonge de sa <Terme slug="marge-d-incertitude">marge à 95&nbsp;%</Terme>
      (méthode de Wilson appliquée à la part, puis divisée par le taux de
      base). Chaque nombre mène aux extraits qu'il compte, avec la note de réaction lue. Une exclamation peut approuver&nbsp;: l'indice mesure
      l'agitation de la salle, pas le désaccord. Assemblée seulement&nbsp;: les notes du Sénat restent à examiner.
      <NuxtLink to="/indicateurs/listes-de-mots/reception">Voir les chiffres</NuxtLink>.</p>

    <h2 id="classement">Le classement automatisé des occurrences</h2>
    <p>Une expression peut être employée, citée pour être rejetée, ou prise dans un autre sens. Chaque occurrence est
      donc classée par un modèle de langue, selon deux questions, dans cet ordre&nbsp;: le mot a-t-il le sens de sa
      liste&nbsp;? Si oui, l'orateur le tient-il pour un mot juste&nbsp;?</p>
    <TableauDefilant libelle="Classes du classement">
      <caption>Les quatre classes</caption>
      <thead><tr><th>Classe</th><th>Définition</th><th>Comptée</th></tr></thead>
      <tbody>
        <tr><td>emploi</td><td>L'orateur reprend le mot comme un mot juste pour parler de la réalité, qu'il l'approuve,
          la critique, la combatte, la regrette ou la craigne.</td><td>oui</td></tr>
        <tr><td>mise à distance</td><td>L'orateur rejette le mot lui-même&nbsp;: il le dément, l'attribue à un autre sans
          le faire sien, le juge faux ou s'en moque.</td><td>à part</td></tr>
        <tr><td>hors sujet</td><td>Le mot n'a pas le sens de sa liste, ou fait partie d'un nom propre (titre d'une loi,
          d'un livre, intitulé d'un plan, nom d'une organisation).</td><td>non</td></tr>
        <tr><td>indécis</td><td>L'extrait est coupé avant que l'on sache comment l'orateur prend le mot, ou il est
          incompréhensible.</td><td>non&nbsp;; nombre publié</td></tr>
      </tbody>
    </TableauDefilant>
    <h3 id="regles">Cinq règles de tri</h3>
    <ol>
      <li><strong>Le sens d'abord</strong>&nbsp;: hors du sens de la liste, c'est «&nbsp;hors sujet&nbsp;», quelle que
        soit la position de l'orateur.</li>
      <li><strong>Une seule question</strong>&nbsp;: l'orateur tient-il le mot pour juste&nbsp;? Si oui, c'est un
        emploi, même s'il critique, combat ou craint la réalité, ou n'en évoque que le risque («&nbsp;ensuite, ce
        sera le gouvernement des juges&nbsp;»).</li>
      <li><strong>La mise à distance vise le mot, pas la réalité</strong>&nbsp;: démenti («&nbsp;il n'existe pas
        d'ennemi de l'intérieur&nbsp;»), mot attribué à un autre sans être fait sien («&nbsp;vous nous traitez
        d'ennemis de la République&nbsp;»), mot jugé faux, reprise ironique.</li>
      <li><strong>Les paroles des autres</strong>&nbsp;: citer un auteur pour appuyer son propos, ou lancer le mot à un
        adversaire (interruptions comprises), est un emploi&nbsp;; rapporter le mot d'un autre pour le contester est
        une mise à distance.</li>
      <li><strong>Le doute</strong>&nbsp;: seule l'occurrence repérée est classée&nbsp;; si l'extrait ne permet pas de
        trancher, «&nbsp;indécis&nbsp;».</li>
    </ol>
    <h3 id="modele">Mise en œuvre</h3>
    <ul>
      <li><strong>Modèle</strong>&nbsp;: {{ consignes?.modele }} (Anthropic), appelé par l'API avec un réglage d'effort
        «&nbsp;medium&nbsp;», consignes <strong>{{ consignes?.consignes }}</strong>, publiées en entier ci-dessous.</li>
      <li><strong>Entrée</strong>&nbsp;: l'extrait (400 caractères de part et d'autre de l'expression), la liste, la
        qualité de l'orateur et le fait que ce soit une interruption. Le nom et le groupe de l'orateur ne sont
        <strong>pas</strong> donnés au modèle, pour qu'ils n'orientent pas le classement.</li>
      <li><strong>Sortie</strong>&nbsp;: la classe et une justification d'une phrase, publiée avec chaque extrait.</li>
      <li><strong>Version figée</strong>&nbsp;: le classement est figé pour une version des consignes et du modèle&nbsp;;
        une nouvelle version se mesure sur un nouvel échantillon et, si elle change la lecture des listes déjà
        classées, reclasse tout le corpus. La version v9, en vigueur depuis le 26 novembre 2026, ajoute aux
        consignes v7 une seule ligne&nbsp;: le sens de la famille «&nbsp;surveillance de l'espace public&nbsp;».
        La version v10, en vigueur depuis le même jour, ajoute une seconde ligne&nbsp;: le sens de la liste
        «&nbsp;cadres de la guerre et de l'exception&nbsp;». Les occurrences déjà classées ne sont donc pas
        reclassées&nbsp;; les nouvelles le sont dans la version en vigueur. Seule
        la version en vigueur est publiée ci-dessous&nbsp;; les précédentes sont documentées dans les
        définitions.</li>
      <li><strong>Relecture</strong>&nbsp;: les dates de premier emploi (d1), les occurrences de D2 et les emplois de
        D3 sont relus une seconde fois par une IA, et non par une personne&nbsp;: par Claude, l'assistant d'IA qui
        aide à construire le site, un modèle plus puissant que celui du classement&nbsp;; les désaccords avec le
        modèle sont corrigés, et chaque extrait corrigé le signale avec le motif. Quelques corrections ponctuelles
        viennent d'une relecture humaine&nbsp;; elles sont signalées de la même façon. La relecture se poursuit chaque
        nuit pour les occurrences nouvelles&nbsp;: D2, {{ etatRelecture(consignes?.relecture?.['L7']) }}&nbsp;;
        D3, {{ etatRelecture(consignes?.relecture?.['L8 a'], 'emploi') }}.</li>
      <li id="reclassement"><strong>Proposer un reclassement</strong>&nbsp;: un lecteur qui juge un extrait mal classé peut l'écrire à
        <a :href="`mailto:${CONTACT}`">{{ CONTACT }}</a>, avec le lien de l'extrait. Si la
        proposition est retenue, l'extrait porte la mention «&nbsp;corrigé à la relecture&nbsp;» et le motif.</li>
    </ul>
    <details class="consignes">
      <summary>Texte intégral des consignes {{ consignes?.consignes }}</summary>
      <pre>{{ consignes?.texte }}</pre>
    </details>

    <h2 id="fiabilite">Fiabilité mesurée</h2>
    <p>Avant d'être publiée, chaque version des consignes est mesurée sur un <strong>échantillon de référence
      neuf</strong>, tiré au sort (graine publiée) et classé à la main avant tout passage du modèle. Le modèle le
      classe deux fois, pour mesurer aussi sa stabilité. Seuil de publication&nbsp;: au moins 90&nbsp;% des emplois et
      mises à distance de la référence bien classés, et au moins 90&nbsp;% d'accord sur la décision «&nbsp;compté ou
      non&nbsp;», sur toute la référence et sur la sous-liste la plus difficile.</p>
    <TableauDefilant libelle="Fiabilité des consignes v7">
      <caption>Consignes v7&nbsp;: accord du modèle avec la référence ({{ MESURE_V7.reference }} occurrences, dont
        {{ MESURE_V7.dontI8b }} de la sous-liste écartée)</caption>
      <thead><tr><th>Mesure</th><th v-for="p in MESURE_V7.passages" :key="p.nom" class="nombre">{{ p.nom }}</th></tr></thead>
      <tbody>
        <tr><td>Emplois et mises à distance bien classés ({{ MESURE_V7.emploisEtMises }})</td>
          <td v-for="p in MESURE_V7.passages" :key="p.nom" class="nombre">{{ pourcentage(p.c1, MESURE_V7.emploisEtMises) }}</td></tr>
        <tr><td>Décision «&nbsp;compté ou non&nbsp;», toute la référence</td>
          <td v-for="p in MESURE_V7.passages" :key="p.nom" class="nombre">{{ pourcentage(p.compte, MESURE_V7.reference) }}</td></tr>
        <tr><td>Décision «&nbsp;compté ou non&nbsp;», sous-liste des régimes autoritaires ({{ MESURE_V7.dontI8b }})</td>
          <td v-for="p in MESURE_V7.passages" :key="p.nom" class="nombre">{{ pourcentage(p.i8b, MESURE_V7.dontI8b) }}</td></tr>
        <tr><td>D3, mesurée à part sur une référence neuve&nbsp;: décision «&nbsp;compté ou non&nbsp;» ({{ MESURE_V7.l8a.total }})</td>
          <td colspan="2" class="nombre">{{ pourcentage(MESURE_V7.l8a.compte, MESURE_V7.l8a.total) }}</td></tr>
        <tr><td>D2, mesurée à part&nbsp;: classe juste ({{ MESURE_V7.l7.total }})</td>
          <td v-for="n in MESURE_V7.l7.accords" :key="n" class="nombre">{{ pourcentage(n, MESURE_V7.l7.total) }}</td></tr>
      </tbody>
    </TableauDefilant>
    <TableauDefilant libelle="Confusions du premier passage">
      <caption>Confusions du premier passage&nbsp;: classe de la référence (lignes) et classe du modèle (colonnes)</caption>
      <thead><tr><th>Référence</th><th v-for="c in CLASSES" :key="c" class="nombre">{{ NOMS_CLASSES[c] }}</th></tr></thead>
      <tbody>
        <tr v-for="(ligne, i) in MESURE_V7.confusions" :key="i">
          <th scope="row">{{ NOMS_CLASSES[CLASSES[i]!] }}</th>
          <td v-for="(n, j) in ligne" :key="j" class="nombre">{{ n }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p>Au premier passage, les erreurs sont surtout des emplois classés hors sujet (6), qui font baisser les
      comptes&nbsp;; aucune occurrence hors sujet n'a été classée comme emploi.</p>
    <h3 id="v9">Surveillance de l'espace public&nbsp;: mesure des consignes v9</h3>
    <p>La famille ajoutée le 26 novembre 2026 a sa propre référence&nbsp;: {{ MESURE_V9.reference }} occurrences des
      deux chambres, six par terme, tirées au sort (graine 2026112603) et classées à la main avant tout passage du
      modèle, avec les mêmes seuils. Le modèle a ensuite classé ses {{ MESURE_V9.corpus.toLocaleString('fr-FR') }} occurrences.</p>
    <TableauDefilant libelle="Fiabilité des consignes v9">
      <caption>Consignes v9, famille «&nbsp;surveillance de l'espace public&nbsp;»&nbsp;: accord du modèle avec la
        référence ({{ MESURE_V9.reference }} occurrences)</caption>
      <thead><tr><th>Mesure</th><th v-for="p in MESURE_V9.passages" :key="p.nom" class="nombre">{{ p.nom }}</th></tr></thead>
      <tbody>
        <tr><td>Emplois et mises à distance bien classés ({{ MESURE_V9.emploisEtMises }})</td>
          <td v-for="p in MESURE_V9.passages" :key="p.nom" class="nombre">{{ pourcentage(p.c1, MESURE_V9.emploisEtMises) }}</td></tr>
        <tr><td>Décision «&nbsp;compté ou non&nbsp;»</td>
          <td v-for="p in MESURE_V9.passages" :key="p.nom" class="nombre">{{ pourcentage(p.compte, MESURE_V9.reference) }}</td></tr>
      </tbody>
    </TableauDefilant>
    <p>Les désaccords portent sur des cas limites&nbsp;: «&nbsp;Big Brother&nbsp;» employé au sens figuré, une
      «&nbsp;société de surveillance&nbsp;» liée au passe sanitaire, que le modèle range avec la surveillance sanitaire,
      ou le titre d'une proposition de loi.</p>
    <h3 id="v10">Cadres de la guerre et de l'exception (D5)&nbsp;: mesure des consignes v10</h3>
    <p>La liste ajoutée le 26 novembre 2026 compte des cadres de la guerre ou de l'exception appliqués à un domaine
      civil&nbsp;: «&nbsp;état d'urgence&nbsp;» et «&nbsp;réarmement&nbsp;» suivis d'un domaine, «&nbsp;nous sommes en
      guerre&nbsp;», «&nbsp;union sacrée&nbsp;». Le domaine est le dernier mot de l'expression, lu par une règle fixe.
      Sa référence&nbsp;: {{ MESURE_V10.reference }} occurrences des deux chambres, dix par cadre, tirées au sort
      (graine 2026112604) et classées à la main avant tout passage du modèle. Les critères étaient fixés avant la
      mesure&nbsp;: les deux seuils habituels, une règle du domaine juste dans au moins 95&nbsp;% des cas, et le
      retrait de tout cadre dont plus de la moitié des occurrences sont hors sujet.</p>
    <TableauDefilant libelle="Hors sujet par cadre, liste des cadres de la guerre et de l'exception">
      <caption>Occurrences hors sujet sur dix, par cadre, dans la référence classée à la main</caption>
      <thead><tr><th>Cadre</th><th class="nombre">Hors sujet</th><th>Suite</th></tr></thead>
      <tbody>
        <tr v-for="h in MESURE_V10.horsSujet" :key="h.cadre"><td>{{ h.cadre }}</td><td class="nombre">{{ h.n }} sur 10</td>
          <td>{{ h.retire ? 'retiré' : 'retenu' }}</td></tr>
      </tbody>
    </TableauDefilant>
    <p><strong>Deux cadres prévus sont retirés</strong>, parce que leur sens propre domine&nbsp;: «&nbsp;économie de
      guerre&nbsp;», presque toujours dite de l'industrie d'armement, et «&nbsp;guerre contre&nbsp;», presque toujours
      dite d'une guerre armée (Russie, Ukraine, Yémen). Leurs fiches restent au registre, avec la raison. Les seuils sont
      jugés sur les quatre cadres restants&nbsp;: un cadre retiré ne fait plus partie de la liste.</p>
    <TableauDefilant libelle="Fiabilité des consignes v10">
      <caption>Consignes v10, liste «&nbsp;cadres de la guerre et de l'exception&nbsp;»&nbsp;: accord du modèle avec la
        référence</caption>
      <thead><tr><th>Mesure</th><th v-for="p in MESURE_V10.passages" :key="p.nom" class="nombre">{{ p.nom }}</th></tr></thead>
      <tbody>
        <tr><td>Quatre cadres retenus&nbsp;: emplois et mises à distance bien classés ({{ MESURE_V10.retenus.emploisEtMises }})</td>
          <td v-for="p in MESURE_V10.passages" :key="p.nom" class="nombre">{{ pourcentage(p.c1Retenus, MESURE_V10.retenus.emploisEtMises) }}</td></tr>
        <tr><td>Quatre cadres retenus&nbsp;: décision «&nbsp;compté ou non&nbsp;» ({{ MESURE_V10.retenus.reference }})</td>
          <td v-for="p in MESURE_V10.passages" :key="p.nom" class="nombre">{{ pourcentage(p.compteRetenus, MESURE_V10.retenus.reference) }}</td></tr>
        <tr><td>Six cadres&nbsp;: emplois et mises à distance bien classés ({{ MESURE_V10.emploisEtMises }})</td>
          <td v-for="p in MESURE_V10.passages" :key="p.nom" class="nombre">{{ pourcentage(p.c1, MESURE_V10.emploisEtMises) }}</td></tr>
        <tr><td>Six cadres&nbsp;: décision «&nbsp;compté ou non&nbsp;» ({{ MESURE_V10.reference }})</td>
          <td v-for="p in MESURE_V10.passages" :key="p.nom" class="nombre">{{ pourcentage(p.compte, MESURE_V10.reference) }}</td></tr>
      </tbody>
    </TableauDefilant>
    <p>Sur les quatre cadres retenus, les deux seuils sont atteints aux deux passages, la décision «&nbsp;compté ou
      non&nbsp;» juste au seuil (90,0&nbsp;%) au premier. La règle du domaine donne le bon domaine dans
      {{ MESURE_V10.retenus.domainesJustes }} cas sur {{ MESURE_V10.retenus.domaines }}&nbsp;; ses trois erreurs, toutes
      dans un cadre retiré, donnaient un lieu ou un verbe («&nbsp;guerre au Kosovo&nbsp;», «&nbsp;guerre à
      mener&nbsp;»). Les désaccords restants portent sur l'état d'urgence de 2015, dit «&nbsp;sécuritaire&nbsp;», que le
      modèle compte alors qu'il s'agit d'un régime légal, et sur des formules attribuées à un adversaire pour les lui
      reprocher («&nbsp;réarmement démographique&nbsp;»). Le modèle a ensuite classé les occurrences des quatre
      cadres.</p>
    <p>La lecture des domaines du corpus, après la mesure, a montré deux erreurs de la règle, corrigées le 27 novembre
      2026&nbsp;: «&nbsp;bien&nbsp;» était pris pour un adjectif («&nbsp;état d'urgence bien singulier&nbsp;», qui n'est
      plus compté), et un adjectif placé avant le nom était pris pour le domaine («&nbsp;réarmement des principaux
      dispositifs&nbsp;» a désormais pour domaine «&nbsp;dispositifs&nbsp;»). Aucune autre occurrence ne change&nbsp;; le
      corpus compte {{ MESURE_V10.corpus.toLocaleString('fr-FR') }} occurrences.</p>
    <h3 id="l8a">Hors de la communauté politique (D3)&nbsp;: une erreur qui gonfle les comptes, corrigée par une relecture</h3>
    <p>Sur la référence neuve de D3, les {{ MESURE_V7.l8a.emploisReference }} emplois sont tous retrouvés, mais
      {{ MESURE_V7.l8a.aTort }} des {{ MESURE_V7.l8a.emploisModele }} emplois du modèle sont des mises à distance, toutes
      du même type&nbsp;: l'orateur dénonce une désignation faite par d'autres («&nbsp;on est quasiment traité de
      traître à la nation&nbsp;»). Cette erreur gonfle les comptes, surtout chez ceux qui dénoncent ces désignations.
      Les {{ MESURE_V7.l8a.relus }} emplois de D3 classés jusqu'au 19 novembre 2026 ont donc tous été relus une seconde fois par une IA&nbsp;:
      {{ MESURE_V7.l8a.corriges }} sont corrigés ({{ pourcentage(MESURE_V7.l8a.corriges, MESURE_V7.l8a.relus) }}), presque
      tous en mises à distance. Les emplois classés ensuite sont relus chaque nuit, de la même façon.</p>

    <h3 id="etalon">Limite de l'étalon</h3>
    <p>La référence est classée par Claude, l'assistant d'IA qui aide à construire le site, un modèle de la même
      famille que le modèle de classement. Les deux peuvent partager les mêmes angles morts, et l'accord mesuré peut en partie refléter
      cette ressemblance. Seuls trois lecteurs humains non spécialistes ont lu un échantillon de 20 passages, avec une
      version antérieure des consignes&nbsp;; deux d'entre eux ne s'accordaient que sur 15 passages sur 20. Une part
      d'interprétation est donc inévitable dans cette matière. La réponse complète serait une lecture humaine plus
      large, à l'aveugle, qui comparerait l'accord du modèle avec les humains à l'accord des humains entre eux&nbsp;;
      elle est reportée, faute de lecteurs disponibles pour l'instant.</p>

    <h2 id="robustesse">Épreuve de robustesse</h2>
    <p>Avant publication, chaque indicateur passe cinq questions. Une réponse défavorable conduit à le corriger ou à
      l'écarter.</p>
    <ol>
      <li>La fiabilité est-elle mesurée sur la frontière qui fait le chiffre, et pas seulement en moyenne&nbsp;?</li>
      <li>Une seule erreur change-t-elle ce qui est publié (premières occurrences, petits effectifs)&nbsp;?</li>
      <li>La définition a-t-elle été fixée avant de voir les résultats&nbsp;?</li>
      <li>Un lecteur peut-il refaire le calcul (sources, consignes, extraits classés)&nbsp;?</li>
      <li>Que dirait le critique le plus hostile, et le site y répond-il&nbsp;?</li>
    </ol>

    <h2 id="volume">Volume de parole et mots témoins</h2>
    <p>Le volume de parole varie beaucoup d'une année à l'autre (sessions extraordinaires, élections, dissolution).
      Les comptes sont donc aussi donnés pour un million de mots prononcés en séance (tous orateurs, interruptions
      comprises). Trois <strong>mots témoins</strong>, sans charge politique, sont publiés de la même façon pour
      montrer la stabilité de la mesure.</p>
    <p>Ces trois mots, «&nbsp;amendement&nbsp;», «&nbsp;commission&nbsp;» et «&nbsp;article&nbsp;» (singulier et pluriel), sont
      choisis parce qu'ils appartiennent au vocabulaire ordinaire de la procédure&nbsp;: leur fréquence ne dépend pas
      de l'actualité politique. Si elle reste du même ordre d'une année à l'autre, la mesure pour un million de mots
      est stable, et une variation d'un mot des listes ne s'explique pas par un simple changement du volume de
      parole. Quand le volume est faible, comme à la fin de la 15e législature en 2022 (2 millions de mots), la
      fréquence s'écarte davantage&nbsp;: les taux de ces périodes sont à lire avec prudence. Pour D3, le taux des
      années de changement de législature (2022, 2024) est donc calculé sur les mots de toute l'année, puis réparti
      entre les deux législatures&nbsp;: les deux parts s'additionnent au taux de l'année.</p>
    <p><strong>Lecture du tableau.</strong> En 2018, {{ exemple ? millions(exemple.mots) : '…' }} millions de mots ont été
      prononcés en séance&nbsp;; le mot «&nbsp;amendement&nbsp;» y revient
      {{ exemple ? taux(exemple.amendement) : '…' }} fois par million de mots. Les trois dernières colonnes ne comptent
      ni des amendements, ni des commissions, ni des articles&nbsp;: elles comptent combien de fois chaque mot est
      prononcé.</p>
    <TableauDefilant libelle="Volume de parole et mots témoins">
      <caption>Volume de parole en séance et fréquence des trois mots témoins, par année</caption>
      <thead>
        <tr><th rowspan="2">Année</th><th rowspan="2">Législature</th>
          <th rowspan="2" class="nombre">Mots prononcés en séance (millions)</th>
          <th colspan="3" scope="colgroup" class="groupe">Fréquence pour un million de mots prononcés</th></tr>
        <tr><th class="nombre">«&nbsp;amendement&nbsp;»</th><th class="nombre">«&nbsp;commission&nbsp;»</th>
          <th class="nombre">«&nbsp;article&nbsp;»</th></tr>
      </thead>
      <tbody>
        <tr v-for="t in temoins?.temoins ?? []" :key="`${t.annee}-${t.legislature}`">
          <td>{{ t.annee }}</td><td>{{ t.legislature }}e</td><td class="nombre">{{ millions(t.mots) }}</td>
          <td class="nombre">{{ taux(t.amendement) }}</td><td class="nombre">{{ taux(t.commission) }}</td>
          <td class="nombre">{{ taux(t.article) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p class="source">L'année en cours est incomplète&nbsp;: le taux reste comparable, le compte non.</p>
    <TableauDefilant v-if="temoinsSenat?.temoins.length" libelle="Volume de parole et mots témoins, Sénat">
      <caption>Sénat&nbsp;: volume de parole en séance et fréquence des trois mots témoins, par année</caption>
      <thead>
        <tr><th rowspan="2">Année</th>
          <th rowspan="2" class="nombre">Mots prononcés en séance (millions)</th>
          <th colspan="3" scope="colgroup" class="groupe">Fréquence pour un million de mots prononcés</th></tr>
        <tr><th class="nombre">«&nbsp;amendement&nbsp;»</th><th class="nombre">«&nbsp;commission&nbsp;»</th>
          <th class="nombre">«&nbsp;article&nbsp;»</th></tr>
      </thead>
      <tbody>
        <tr v-for="t in temoinsSenat.temoins" :key="t.annee">
          <td>{{ t.annee }}</td><td class="nombre">{{ millions(t.mots) }}</td>
          <td class="nombre">{{ taux(t.amendement) }}</td><td class="nombre">{{ taux(t.commission) }}</td>
          <td class="nombre">{{ taux(t.article) }}</td>
        </tr>
      </tbody>
    </TableauDefilant>
    <p v-if="temoinsSenat?.temoins.length" class="source">Sénat&nbsp;: mots prononcés dans les comptes rendus du Sénat,
      depuis le 1er janvier 2010&nbsp;; taux à comparer d'une année à l'autre dans la même chambre, pas avec l'Assemblée.</p>

    <h2 id="production">Comment ces chiffres sont produits</h2>
    <ol>
      <li>Chaque semaine, les comptes rendus de la législature en cours sont téléchargés depuis
        data.assemblee-nationale.fr, s'ils ont changé, avec le référentiel des députés&nbsp;; de même pour l'archive
        des comptes rendus du Sénat (data.senat.fr), avec la base des sénateurs.</li>
      <li>Les occurrences sont relevées dans chaque paragraphe à partir des motifs du registre, seule source des
        listes&nbsp;; relever deux fois les mêmes fichiers donne exactement les mêmes occurrences.</li>
      <li>Seules les occurrences nouvelles sont classées par le modèle, sur l'ordinateur du bénévole qui tient le site, où
        reste la clé d'accès&nbsp;; au plus 500 par semaine, au-delà une personne décide.</li>
      <li>Les fichiers sont envoyés au serveur du site, qui les importe en une fois&nbsp;: en cas d'erreur, rien n'est
        remplacé. Dernier import&nbsp;: <template v-if="consignes">{{ dateFr(consignes.import) }}</template>.</li>
    </ol>
    <p>L'Assemblée révise parfois les comptes rendus récents&nbsp;: les occurrences concernées sont alors relevées et
      classées de nouveau. Les extraits renvoient tous au compte rendu de la séance sur le site de l'Assemblée ou du
      Sénat.</p>
    <p>Pour refaire les comptes&nbsp;: <a href="/api/listes/export/occurrences.csv" download>toutes les occurrences
      classées</a> (CSV, une ligne par occurrence et par expression, avec la classe, la justification et la
      correction éventuelle) et le <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink>
      téléchargeable.</p>
    <p>Volumes à chaque étape, archives sources avec leur empreinte et fichiers importés&nbsp;: page
      <NuxtLink to="/methode/listes-de-mots">comment ces chiffres sont produits</NuxtLink>.</p>

    <h2 id="sources">Sources</h2>
    <ul>
      <li>Assemblée nationale — comptes rendus intégraux de la séance publique et référentiel des acteurs, mandats et
        organes (data.assemblee-nationale.fr), Licence ouverte&nbsp;; de 2010 à juin 2017, pages des comptes rendus
        publiées sur assemblee-nationale.fr.</li>
      <li>Sénat — comptes rendus intégraux de la séance publique, appartenances des sénateurs aux groupes et base des
        sénateurs (data.senat.fr), Licence ouverte.</li>
      <li>Classement&nbsp;: {{ consignes?.modele }}, modèle de langue d'Anthropic, consignes publiées ci-dessus.</li>
    </ul>
  </div>
</template>

<style scoped>
.question { font-size: 1.05rem; max-width: 50rem; }
.consignes { margin: 1rem 0; }
.consignes pre { white-space: pre-wrap; font-size: .85rem; max-width: 50rem; border-left: 3px solid var(--bordure); padding-left: .8rem; }
</style>
