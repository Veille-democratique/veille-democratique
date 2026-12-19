// Glossaire de l'observatoire (phase E4, liste validée par le porteur le 02/11/2026).
// Textes courts et factuels ; chaque définition renvoie au texte de référence : l'article de la Constitution
// sur le site du Conseil constitutionnel (texte en vigueur, une ancre par article, vérifiées le 02/11/2026),
// et le texte consolidé sur Légifrance (qui bloque les vérifications automatiques de liens).

export interface Reference { libelle: string; url: string }
export interface Terme {
  slug: string
  terme: string
  court: string // une phrase : infobulle et description de la page
  definition: string[] // paragraphes
  observatoire?: string // usage dans l'observatoire (règle de calcul)
  references: Reference[]
  voirAussi: string[]
  // Page de chiffres liée, sous la définition (plan de communication, C1, 19/12/2026) : la question que se pose le
  // lecteur qui cherche la définition, et la page qui y répond
  indicateur?: { chemin: string; question: string }
}

const CONSTITUTION_CC = 'https://www.conseil-constitutionnel.fr/le-bloc-de-constitutionnalite/texte-integral-de-la-constitution-du-4-octobre-1958-en-vigueur'
const CONSTITUTION_LEGIFRANCE = 'https://www.legifrance.gouv.fr/loda/id/LEGITEXT000006071194'
/** Références constitutionnelles : l'article (ancre « article_49 », « article_47_1 »…) et le texte consolidé. */
const constitution = (articles: string, premier: string): Reference[] => [
  { libelle: `Constitution du 4 octobre 1958, ${articles} (texte en vigueur, site du Conseil constitutionnel)`,
    url: `${CONSTITUTION_CC}#article_${premier.replace('-', '_')}` },
  { libelle: 'Constitution du 4 octobre 1958, texte consolidé (Légifrance)', url: CONSTITUTION_LEGIFRANCE },
]

export const GLOSSAIRE: Terme[] = [
  {
    slug: 'article-49-alinea-3', terme: 'Article 49, alinéa 3 (« 49.3 »)',
    court: "Procédure par laquelle le Gouvernement engage sa responsabilité sur un texte, adopté sans vote sauf si une motion de censure est votée.",
    definition: [
      "Le Premier ministre peut, après délibération du Conseil des ministres, engager la responsabilité du Gouvernement devant l'Assemblée nationale sur le vote d'un projet de loi de finances ou de financement de la sécurité sociale. Le texte est alors considéré comme adopté, sauf si une motion de censure, déposée dans les vingt-quatre heures qui suivent, est votée.",
      "Depuis la révision constitutionnelle du 23 juillet 2008, le Premier ministre ne peut recourir à cette procédure, en dehors des textes financiers, que pour un seul autre projet ou proposition de loi par session.",
    ],
    observatoire: "L'unité de compte est l'engagement : un même texte peut faire l'objet de plusieurs engagements (une lecture, une partie du texte…). Le nombre de textes distincts est donné en complément.",
    references: [...constitution('article 49, alinéa 3', '49')],
    voirAussi: ['motion-de-censure', 'loi-de-finances', 'loi-de-financement-de-la-securite-sociale', 'lecture'],
    indicateur: { chemin: '/indicateurs/49-3', question: 'Combien de fois le 49.3 a-t-il été utilisé\u00a0?' },
  },
  {
    slug: 'motion-de-censure', terme: 'Motion de censure',
    court: "Vote par lequel l'Assemblée nationale peut renverser le Gouvernement ; elle n'est adoptée qu'à la majorité absolue des députés.",
    definition: [
      "L'Assemblée nationale met en cause la responsabilité du Gouvernement par le vote d'une motion de censure. Une motion « spontanée » (article 49, alinéa 2) doit être signée par au moins un dixième des députés ; le vote a lieu quarante-huit heures après son dépôt. Seuls les votes favorables sont recensés, et la motion n'est adoptée qu'à la majorité des membres composant l'Assemblée.",
      "Une motion peut aussi être « provoquée » par un engagement de responsabilité (article 49, alinéa 3) : elle doit alors être déposée dans les vingt-quatre heures. Si elle est adoptée, le texte est rejeté.",
      "L'adoption d'une motion de censure oblige le Premier ministre à remettre au Président de la République la démission du Gouvernement (article 50).",
    ],
    observatoire: "Le seuil d'adoption n'est jamais codé en dur : il est lu dans chaque scrutin (nombre de voix requis publié par l'Assemblée), car il dépend du nombre de sièges pourvus.",
    references: [...constitution('articles 49 et 50', '49')],
    voirAussi: ['article-49-alinea-3', 'legislature'],
    indicateur: { chemin: '/indicateurs/motions-de-censure', question: 'Combien de motions de censure ont été déposées et adoptées\u00a0?' },
  },
  {
    slug: 'legislature', terme: 'Législature',
    court: "Période pendant laquelle siège une Assemblée nationale élue : cinq ans au plus, moins en cas de dissolution.",
    definition: [
      "Une législature commence avec l'élection d'une nouvelle Assemblée nationale et dure en principe cinq ans, durée du mandat des députés. Elle prend fin plus tôt si le Président de la République prononce la dissolution de l'Assemblée (article 12).",
      "Les législatures sont numérotées depuis 1958 : la 15e (2017-2022), la 16e (2022-2024, interrompue par la dissolution du 9 juin 2024) et la 17e (depuis 2024).",
    ],
    observatoire: "Les dates de début et de fin sont celles publiées par l'Assemblée nationale. Un engagement ou une motion est rattaché à la législature en cours à sa date.",
    references: [...constitution('article 12', '12')],
    voirAussi: ['session', 'annee-parlementaire'],
  },
  {
    slug: 'session', terme: 'Session ordinaire et session extraordinaire',
    court: "Période de réunion du Parlement : la session ordinaire va d'octobre à juin ; en dehors, le Parlement siège en session extraordinaire.",
    definition: [
      "Le Parlement se réunit de plein droit en une session ordinaire qui commence le premier jour ouvrable d'octobre et prend fin le dernier jour ouvrable de juin (article 28).",
      "En dehors de cette période, il peut être réuni en session extraordinaire, à la demande du Premier ministre ou de la majorité des députés, sur un ordre du jour déterminé ; la session est ouverte et close par décret du Président de la République (articles 29 et 30).",
    ],
    observatoire: "La session est déterminée par la date, selon l'article 28 : du premier jour ouvrable d'octobre au dernier jour ouvrable de juin, session ordinaire ; sinon, session extraordinaire.",
    references: [...constitution('articles 28 à 30', '28')],
    voirAussi: ['annee-parlementaire', 'legislature'],
  },
  {
    slug: 'annee-parlementaire', terme: 'Année parlementaire',
    court: "Période d'octobre à septembre, qui regroupe une session ordinaire et les sessions extraordinaires qui la suivent.",
    definition: [
      "L'année parlementaire n'est pas définie par la Constitution : c'est un découpage d'usage qui suit le rythme des sessions. Elle commence en octobre, avec la session ordinaire, et s'achève en septembre, après les éventuelles sessions extraordinaires de l'été.",
    ],
    observatoire: "Une année parlementaire va du 1er octobre au 30 septembre suivant (par exemple « 2024-2025 »). Elle sert de niveau intermédiaire entre la législature et la session.",
    references: [...constitution('article 28', '28')],
    voirAussi: ['session', 'legislature'],
  },
  {
    slug: 'conseil-constitutionnel', terme: 'Conseil constitutionnel',
    court: "Juridiction qui vérifie notamment que les lois respectent la Constitution.",
    definition: [
      "Le Conseil constitutionnel comprend neuf membres nommés pour neuf ans et renouvelés par tiers tous les trois ans : trois sont nommés par le Président de la République, trois par le président de l'Assemblée nationale et trois par le président du Sénat. Les anciens présidents de la République en font partie de droit (article 56).",
      "Il contrôle la conformité des lois à la Constitution avant leur promulgation (article 61) et, depuis 2010, après leur entrée en vigueur par la question prioritaire de constitutionnalité (article 61-1). Il veille aussi à la régularité des élections nationales et des référendums.",
    ],
    references: [...constitution('titre VII, articles 56 à 63', '56'), { libelle: 'Site du Conseil constitutionnel', url: 'https://www.conseil-constitutionnel.fr' }],
    voirAussi: ['decision-dc', 'saisine', 'conformite'],
    indicateur: { chemin: '/composition#conseil', question: 'Qui siège aujourd\'hui au Conseil constitutionnel\u00a0?' },
  },
  {
    slug: 'decision-dc', terme: 'Décision DC',
    court: "Décision du Conseil constitutionnel sur une loi avant sa promulgation (contrôle « a priori »).",
    definition: [
      "Les décisions rendues par le Conseil constitutionnel dans le cadre du contrôle de constitutionnalité prévu à l'article 61, avant la promulgation d'une loi, portent la mention « DC » après leur numéro (par exemple « 2023-849 DC »).",
      "Elles se distinguent notamment des décisions « QPC », rendues sur des lois déjà en vigueur (article 61-1).",
    ],
    observatoire: "Le site retient les décisions DC sur les lois ordinaires et organiques ; les décisions sur les traités (article 54) sont présentées à part, et les décisions annexes sont exclues. L'issue est lue dans les métadonnées publiées (fonds CONSTIT de la DILA).",
    references: [...constitution('articles 54 et 61', '54')],
    voirAussi: ['saisine', 'conformite', 'non-conformite', 'reserve-d-interpretation'],
    indicateur: { chemin: '/indicateurs/conseil-constitutionnel', question: 'Combien de lois le Conseil constitutionnel a-t-il censurées\u00a0?' },
  },
  {
    slug: 'qpc', terme: 'Question prioritaire de constitutionnalité (QPC)',
    court: "Contrôle d'une loi déjà en vigueur par le Conseil constitutionnel, à la demande d'une partie à un procès.",
    definition: [
      "Depuis le 1er mars 2010, toute partie à un procès peut soutenir qu'une disposition législative porte atteinte aux droits et libertés que la Constitution garantit (article 61-1). Le Conseil d'État ou la Cour de cassation décide de transmettre ou non la question au Conseil constitutionnel, qui statue dans un délai de trois mois.",
      "Une disposition déclarée inconstitutionnelle est abrogée à compter de la publication de la décision ou d'une date ultérieure fixée par celle-ci (article 62). Les décisions portent la mention « QPC » après leur numéro (par exemple « 2010-1 QPC »).",
    ],
    observatoire: "Les censures en QPC sont rattachées à la loi qui a écrit la disposition censurée\u00a0; pour comparer les législatures, seules comptent celles intervenues dans les 5 ans suivant la promulgation.",
    references: [...constitution('articles 61-1 et 62', '61-1')],
    voirAussi: ['decision-dc', 'non-conformite', 'conseil-constitutionnel'],
    indicateur: { chemin: '/indicateurs/droits-et-libertes', question: 'Combien de lois ont été censurées pour atteinte aux droits et libertés\u00a0?' },
  },
  {
    slug: 'marge-d-incertitude', terme: "Marge d'incertitude (méthode de Wilson)",
    court: "Fourchette autour d'une part calculée sur peu de cas, qui indique jusqu'où le hasard seul peut la faire varier.",
    definition: [
      "Quand une part est calculée sur un petit nombre de cas, quelques cas de plus ou de moins la font varier de plusieurs points. La marge à 95\u00a0% donne la fourchette des valeurs compatibles avec les effectifs observés\u00a0: par exemple, 12 lois sur 150 donnent une part de 8\u00a0%, avec une marge allant d'environ 4,6\u00a0% à 13,5\u00a0%.",
      "La méthode de Wilson, publiée par le statisticien Edwin B. Wilson en 1927, calcule cette fourchette de façon fiable même pour de petits effectifs ou des parts proches de 0\u00a0%, là où la formule la plus courante peut donner des bornes fausses, voire négatives. La fourchette n'est pas symétrique autour de la part observée.",
    ],
    observatoire: "Chaque part des indicateurs sur les droits et libertés est publiée avec ses effectifs et sa marge de Wilson, tracée sur les graphiques. Quand les marges de deux périodes se recouvrent largement, l'écart entre elles peut venir du seul hasard. La marge ne dit rien de la justesse des règles de lecture, dont la précision est publiée à part.",
    references: [
      { libelle: 'Edwin B. Wilson, « Probable Inference, the Law of Succession, and Statistical Inference », Journal of the American Statistical Association, 1927 (en anglais)', url: 'https://doi.org/10.1080/01621459.1927.10502953' },
      { libelle: 'Intervalle de score de Wilson, dans « Binomial proportion confidence interval » (Wikipédia, en anglais)', url: 'https://en.wikipedia.org/wiki/Binomial_proportion_confidence_interval#Wilson_score_interval' },
      { libelle: 'Intervalle de confiance (Wikipédia)', url: 'https://fr.wikipedia.org/wiki/Intervalle_de_confiance' },
    ],
    voirAussi: ['qpc'],
  },
  {
    slug: 'saisine', terme: 'Saisine',
    court: "Acte par lequel une loi est déférée au Conseil constitutionnel avant sa promulgation.",
    definition: [
      "Les lois ordinaires peuvent être déférées au Conseil constitutionnel, avant leur promulgation, par le Président de la République, le Premier ministre, le président de l'Assemblée nationale, le président du Sénat, ou soixante députés ou soixante sénateurs (article 61, alinéa 2).",
      "Les lois organiques et les règlements des assemblées lui sont obligatoirement soumis (article 61, alinéa 1). Le Conseil statue dans le délai d'un mois, ramené à huit jours en cas d'urgence à la demande du Gouvernement ; la saisine suspend le délai de promulgation.",
    ],
    references: [...constitution('article 61', '61')],
    voirAussi: ['decision-dc', 'loi-organique', 'promulgation'],
  },
  {
    slug: 'conformite', terme: 'Conformité',
    court: "Issue d'une décision : la loi examinée est jugée conforme à la Constitution et peut être promulguée.",
    definition: [
      "Le Conseil constitutionnel déclare la loi, ou les dispositions examinées, conformes à la Constitution. La déclaration de conformité peut être assortie de réserves d'interprétation.",
    ],
    observatoire: "L'issue principale est lue dans le champ « solution » des décisions publiées ; les réserves sont comptées à part.",
    references: [...constitution('articles 61 et 62', '61')],
    voirAussi: ['non-conformite', 'reserve-d-interpretation', 'decision-dc'],
  },
  {
    slug: 'non-conformite', terme: 'Non-conformité partielle et totale',
    court: "Issue d'une décision : tout ou partie de la loi est jugée contraire à la Constitution (censure).",
    definition: [
      "En cas de non-conformité partielle, certaines dispositions sont déclarées contraires à la Constitution : elles ne peuvent être ni promulguées ni mises en application, et le reste de la loi peut être promulgué (article 62).",
      "En cas de non-conformité totale, la loi entière est déclarée contraire à la Constitution et ne peut pas être promulguée.",
    ],
    observatoire: "Une « censure » désigne une non-conformité partielle ou totale. La part des censures est publiée sur deux bases : les lois déférées au Conseil et les lois promulguées.",
    references: [...constitution('article 62', '62')],
    voirAussi: ['conformite', 'reserve-d-interpretation', 'promulgation'],
  },
  {
    slug: 'reserve-d-interpretation', terme: "Réserve d'interprétation",
    court: "Condition posée par le Conseil constitutionnel : une disposition est conforme seulement si elle est interprétée ou appliquée d'une certaine manière.",
    definition: [
      "Le Conseil constitutionnel peut déclarer une disposition conforme à la Constitution « sous réserve » d'une interprétation qu'il précise. Comme ses décisions, ces réserves s'imposent aux pouvoirs publics et à toutes les autorités administratives et juridictionnelles (article 62).",
    ],
    observatoire: "Les réserves sont comptées comme un attribut indépendant de l'issue : une décision de conformité ou de non-conformité partielle peut en comporter.",
    references: [...constitution('article 62', '62')],
    voirAussi: ['conformite', 'non-conformite'],
  },
  {
    slug: 'loi-organique', terme: 'Loi organique',
    court: "Loi qui précise l'organisation ou le fonctionnement des pouvoirs publics dans les cas prévus par la Constitution ; elle est toujours contrôlée par le Conseil constitutionnel.",
    definition: [
      "La Constitution renvoie à des lois organiques le soin de préciser certaines de ses dispositions (fonctionnement du Conseil constitutionnel, lois de finances, statut des magistrats…). Elles sont adoptées selon une procédure particulière (article 46) et ne peuvent être promulguées qu'après une décision du Conseil constitutionnel les déclarant conformes à la Constitution.",
    ],
    references: [...constitution('articles 46 et 61', '46')],
    voirAussi: ['saisine', 'decision-dc'],
  },
  {
    slug: 'loi-de-finances', terme: 'Loi de finances',
    court: "Loi qui détermine les ressources et les charges de l'État pour une année.",
    definition: [
      "Les lois de finances déterminent les ressources et les charges de l'État dans les conditions prévues par une loi organique (article 34) ; le Parlement dispose de soixante-dix jours pour se prononcer (article 47). On distingue la loi de finances de l'année, les lois de finances rectificatives, qui la modifient en cours d'année, et la loi relative aux résultats de la gestion, qui arrête les comptes de l'année écoulée.",
    ],
    observatoire: "Les engagements de responsabilité (49.3) sur ces textes sont classés « budgétaires », comme ceux sur les lois de financement de la sécurité sociale.",
    references: [...constitution('articles 34 et 47', '34')],
    voirAussi: ['loi-de-financement-de-la-securite-sociale', 'article-49-alinea-3'],
  },
  {
    slug: 'loi-de-financement-de-la-securite-sociale', terme: 'Loi de financement de la sécurité sociale',
    court: "Loi qui détermine les conditions de l'équilibre financier de la sécurité sociale et fixe ses objectifs de dépenses.",
    definition: [
      "Créées par la révision constitutionnelle de 1996, les lois de financement de la sécurité sociale déterminent les conditions générales de son équilibre financier et, compte tenu des prévisions de recettes, fixent ses objectifs de dépenses (article 34). Le Parlement dispose de cinquante jours pour se prononcer (article 47-1). Elles peuvent être rectificatives.",
    ],
    observatoire: "Les engagements de responsabilité (49.3) sur ces textes sont classés « budgétaires ».",
    references: [...constitution('articles 34 et 47-1', '34')],
    voirAussi: ['loi-de-finances', 'article-49-alinea-3'],
  },
  {
    slug: 'lecture', terme: 'Lecture',
    court: "Examen d'un texte par l'une des deux assemblées ; un texte fait la « navette » d'une lecture à l'autre jusqu'à son adoption.",
    definition: [
      "Un projet ou une proposition de loi est examiné successivement par l'Assemblée nationale et le Sénat en vue de l'adoption d'un texte identique (article 45) : chaque examen est une lecture. En cas de désaccord persistant, une commission mixte paritaire peut être réunie ; si elle échoue, le texte revient en nouvelle lecture, puis le Gouvernement peut demander à l'Assemblée nationale de statuer définitivement (lecture définitive).",
    ],
    observatoire: "La lecture indiquée dans la liste des engagements reprend le code publié par l'Assemblée : première lecture (AN1), texte de la commission mixte paritaire (CMP), nouvelle lecture (ANNLEC), lecture définitive (ANLDEF).",
    references: [...constitution('article 45', '45')],
    voirAussi: ['commission-mixte-paritaire', 'promulgation'],
  },
  {
    slug: 'cavalier-legislatif', terme: 'Cavalier législatif',
    court: "Disposition ajoutée à un texte de loi sans lien avec lui, censurée par le Conseil constitutionnel pour ce seul motif de procédure.",
    definition: [
      "En première lecture, un amendement est recevable s'il présente un lien, même indirect, avec le texte déposé ou transmis (article 45, premier alinéa). Une disposition qui n'a pas ce lien est un cavalier législatif\u00a0: le Conseil constitutionnel la déclare adoptée selon une procédure contraire à la Constitution, sans juger son contenu, qui peut être adopté à nouveau dans un autre texte.",
      "Les lois de finances et les lois de financement de la sécurité sociale ont un contenu fixé par des lois organiques. Une disposition étrangère à ce domaine est un « cavalier financier » ou un « cavalier social », censuré de la même façon.",
    ],
    observatoire: "L'indicateur C5 compte les articles censurés comme cavaliers législatifs, comme cavaliers financiers ou sociaux, ou pour la règle de l'entonnoir, dans les décisions DC depuis 2010.",
    references: [...constitution('article 45', '45')],
    voirAussi: ['regle-de-l-entonnoir', 'lecture', 'decision-dc'],
    indicateur: { chemin: '/indicateurs/conseil-constitutionnel/cavaliers', question: 'Combien de cavaliers législatifs le Conseil constitutionnel a-t-il censurés\u00a0?' },
  },
  {
    slug: 'regle-de-l-entonnoir', terme: "Règle de l'entonnoir",
    court: "Après la première lecture, un amendement doit porter sur une disposition qui reste en discussion.",
    definition: [
      "Selon la jurisprudence du Conseil constitutionnel, les adjonctions ou modifications apportées après la première lecture doivent être en relation directe avec une disposition restant en discussion. Seules y échappent celles qui assurent le respect de la Constitution, opèrent une coordination avec des textes en cours d'examen ou corrigent une erreur matérielle.",
      "Une disposition introduite en méconnaissance de cette règle est déclarée adoptée selon une procédure contraire à la Constitution, comme un cavalier législatif.",
    ],
    observatoire: "Les articles censurés pour ce motif sont comptés par l'indicateur C5, dans une catégorie distincte des cavaliers.",
    references: [...constitution('article 45', '45')],
    voirAussi: ['cavalier-legislatif', 'lecture', 'commission-mixte-paritaire'],
  },
  {
    slug: 'commission-mixte-paritaire', terme: 'Commission mixte paritaire (CMP)',
    court: "Commission de sept députés et sept sénateurs chargée de proposer un texte commun quand les deux assemblées sont en désaccord.",
    definition: [
      "Lorsqu'un texte n'a pu être adopté dans les mêmes termes après deux lectures par chaque assemblée, ou une seule si la procédure accélérée est engagée, le Premier ministre (ou, pour une proposition de loi, les présidents des deux assemblées agissant conjointement) peut provoquer la réunion d'une commission mixte paritaire chargée de proposer un texte sur les dispositions restant en discussion (article 45). Elle compte sept députés et sept sénateurs.",
    ],
    references: [...constitution('article 45', '45')],
    voirAussi: ['lecture'],
  },
  {
    slug: 'promulgation', terme: 'Promulgation',
    court: "Acte par lequel le Président de la République constate l'adoption d'une loi et la rend applicable, après sa publication au Journal officiel.",
    definition: [
      "Le Président de la République promulgue les lois dans les quinze jours qui suivent la transmission au Gouvernement de la loi définitivement adoptée ; il peut, avant l'expiration de ce délai, demander au Parlement une nouvelle délibération (article 10). La saisine du Conseil constitutionnel suspend ce délai.",
    ],
    observatoire: "Les lois promulguées sont lues dans les dossiers législatifs de l'Assemblée nationale et contrôlées avec le fonds DOLE de la DILA ; elles servent de base à la part des censures « rapportée aux lois promulguées ».",
    references: [...constitution('articles 10 et 61', '10')],
    voirAussi: ['saisine', 'non-conformite'],
  },
]

export const termeParSlug = (slug: string) => GLOSSAIRE.find(t => t.slug === slug)
