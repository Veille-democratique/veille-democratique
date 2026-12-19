// Ce que mesure chaque indicateur, ce qu'il ne mesure pas, ce qui peut le faire varier (refonte de la partie
// analyse, docs/synthese/refonte-analyse.md ; décisions du porteur du 04/12/2026). Remplace les prédictions du
// 29/11/2026 (retirées : mention datée dans l'historique des méthodes). Source unique : la vue d'ensemble
// (/synthese) et l'encadré en tête de chaque page d'indicateur.
// Liste de contrôle (rapport de lecture du 04/12, § 4.2 et 4.3) : ni prédiction, ni hypothèse, ni conclusion ;
// aucun adjectif sans repère chiffré ; les trois rubriques au même niveau ; le sens de chaque série écrit ; les
// règles qui changent la lecture données comme des faits, avec leur texte ; aucune référence d'auteur.
// Typographie : espaces insécables déjà dans les textes (contrôlées par tests/mesures.test.ts).

/** Sens de la série : ce qu'elle mesure, sans dire ce qu'il faut en conclure. */
export type Sens = 'usage' | 'contre-pouvoir' | 'ambigu' | 'paroles'

export const LIBELLE_SENS: Readonly<Record<Sens, string>> = {
  'usage': 'Mesure un usage des procédures par le Gouvernement',
  'contre-pouvoir': 'Mesure l’activité d’un contre-pouvoir',
  'ambigu': 'Sens ambigu : une hausse peut s’expliquer de deux façons opposées',
  'paroles': 'Mesure des paroles ; classement en partie automatique, relu par une IA',
}

export interface MesureIndicateur {
  /** Code public de l'indicateur (shared/utils/indicateurs.ts). */
  code: string
  sens: Sens
  /** Ce que la série compte, en une phrase. */
  mesure: string
  /** Ce qu'elle ne mesure pas. */
  neMesurePas: string
  /** Ce qui peut la faire varier, dont les explications autres que le comportement mesuré. */
  variations: readonly string[]
  /** Règle de droit qui change la lecture de la série, avec son texte. */
  regle?: string
  /** Série connue avec retard : à lire comme un bilan, pas comme un signal récent (épreuve du 06/12, recommandation 8). */
  bilan?: string
  /** Fait daté qui aide à lire la série (épreuve du 06/12, recommandation 6 : causes communes). */
  repere?: string
}

export const MESURES: readonly MesureIndicateur[] = [
  {
    code: 'G1', sens: 'usage',
    mesure: 'le nombre de fois où le Gouvernement engage sa responsabilité sur un texte (article 49, alinéa 3, de la Constitution) : le texte est adopté sans vote, sauf si une motion de censure est adoptée',
    neMesurePas: 'l’importance du texte : un budget annuel et une réforme comptent chacun pour un engagement (le titre de chaque texte est dans la liste) ; ni les autres procédures qui abrègent le débat, comme le vote bloqué ou la procédure accélérée',
    variations: [
      'la composition de l’Assemblée nationale (majorité absolue ou non)',
      'le calendrier budgétaire : un texte budgétaire peut donner lieu à un engagement à chaque lecture',
      'la révision constitutionnelle du 23 juillet 2008',
    ],
    regle: 'depuis la révision du 23 juillet 2008, le Gouvernement peut engager sa responsabilité sur les projets de loi de finances et de financement de la sécurité sociale sans limite, et sur un seul autre texte par session',
    repere: 'depuis 2017, un groupe n’a eu seul la majorité absolue de l’Assemblée nationale (289 sièges sur 577) que du 27 juin 2017 au 19 mai 2020 (La République en marche, 313 membres et apparentés au départ, 288 le 20 mai 2020) ; aucun groupe ne l’a eue depuis, ni en 16e ni en 17e législature',
  },
  {
    code: 'G2', sens: 'contre-pouvoir',
    mesure: 'les motions de censure déposées par les députés, leur vote et leur résultat (article 49, alinéas 2 et 3, de la Constitution)',
    neMesurePas: 'les autres moyens de contrôle du Gouvernement (questions, commissions d’enquête) ; ni les raisons du dépôt',
    variations: [
      'le nombre d’engagements de responsabilité (49.3) : chacun permet le dépôt d’une motion',
      'la composition de l’Assemblée nationale et le nombre de groupes d’opposition',
    ],
    regle: 'une motion déposée sans 49.3 doit être signée par un dixième des députés, et chaque député en signe trois au plus par session ordinaire ; une motion est adoptée à la majorité des membres de l’Assemblée, et le Gouvernement doit alors démissionner (articles 49 et 50 de la Constitution)',
    repere: 'depuis 2017, un groupe n’a eu seul la majorité absolue de l’Assemblée nationale (289 sièges sur 577) que du 27 juin 2017 au 19 mai 2020 (La République en marche, 313 membres et apparentés au départ, 288 le 20 mai 2020) ; aucun groupe ne l’a eue depuis, ni en 16e ni en 17e législature',
  },
  {
    code: 'C1', sens: 'contre-pouvoir',
    mesure: 'la part des lois soumises au Conseil constitutionnel avant leur promulgation, et la part de celles qu’il a censurées au moins en partie',
    neMesurePas: 'la portée des censures (un mot ou la loi entière) ; ni le contrôle après promulgation, par question prioritaire de constitutionnalité, compté à part',
    variations: [
      'le nombre de députés et de sénateurs d’opposition, qui saisissent le Conseil',
      'le nombre et la nature des lois adoptées',
      'la jurisprudence du Conseil constitutionnel',
    ],
    regle: 'une loi ordinaire n’est examinée avant promulgation que si 60 députés, 60 sénateurs ou une autorité de l’État saisissent le Conseil (article 61 de la Constitution)\u00a0; les lois organiques le sont toujours',
  },
  {
    code: 'C2', sens: 'ambigu',
    mesure: 'la part des lois promulguées dont au moins une disposition a été censurée pour atteinte aux droits et libertés, avant promulgation ou par question prioritaire de constitutionnalité dans les 5 ans',
    neMesurePas: 'la cause d’une variation : plus de censures peut venir de lois plus contestables ou d’un contrôle plus strict ; ni la gravité de chaque atteinte',
    variations: [
      'la part des lois soumises au Conseil constitutionnel',
      'le délai : une loi récente a eu moins de temps pour être contestée',
      'la jurisprudence du Conseil constitutionnel',
    ],
    bilan: 'série de bilan : elle compte les questions prioritaires de constitutionnalité jugées dans les 5 ans qui suivent la promulgation, les chiffres d’une année ne sont donc complets que 5 ans plus tard ; ils ne renseignent pas sur les lois des derniers mois',
  },
  {
    code: 'C3', sens: 'ambigu',
    mesure: 'les lois censurées sur le fond, classées selon ce que protège la règle méconnue (libertés, égalité, garanties pénales…)',
    neMesurePas: 'la cause d’une variation : plus de censures peut venir de lois plus contestables ou d’un contrôle plus strict ; le classement suit une table de correspondance qui n’a pas encore été relue ligne à ligne',
    variations: [
      'la part des lois soumises au Conseil constitutionnel',
      'le délai : une loi récente a eu moins de temps pour être contestée',
      'la jurisprudence du Conseil constitutionnel',
    ],
    bilan: 'série de bilan : elle compte les questions prioritaires de constitutionnalité jugées dans les 5 ans qui suivent la promulgation, les chiffres d’une année ne sont donc complets que 5 ans plus tard ; ils ne renseignent pas sur les lois des derniers mois',
  },
  {
    code: 'C4', sens: 'contre-pouvoir',
    mesure: 'la part des lois promulguées qui n’ont été examinées par le Conseil constitutionnel ni avant leur promulgation, ni par question prioritaire de constitutionnalité dans les 5 ans',
    neMesurePas: 'si ces lois posaient un problème : une loi qui n’a pas été examinée n’est pas une loi contraire à la Constitution',
    variations: [
      'le délai : il faut 5 ans de recul, les années récentes sont incomplètes',
      'la nature des lois adoptées chaque année',
      'le nombre de députés et de sénateurs d’opposition, qui saisissent le Conseil',
    ],
    bilan: 'série de bilan : elle compte les questions prioritaires de constitutionnalité jugées dans les 5 ans qui suivent la promulgation, la part d’une année n’est donc connue que 5 ans plus tard ; elle ne renseigne pas sur les lois des derniers mois',
  },
  {
    code: 'C6', sens: 'ambigu',
    mesure: 'la part des lois soumises au Conseil constitutionnel dont au moins un article a été censuré parce qu’il n’avait pas de lien avec le texte (cavalier législatif)',
    neMesurePas: 'la cause d’une variation : plus de cavaliers censurés peut venir de textes plus chargés d’amendements ou d’un contrôle plus strict',
    variations: [
      'la taille des textes et le nombre d’amendements',
      'la jurisprudence du Conseil constitutionnel sur les cavaliers',
    ],
    regle: 'depuis la révision du 23 juillet 2008, un amendement est recevable en première lecture s’il présente un lien, même indirect, avec le texte (article 45 de la Constitution)',
  },
  {
    code: 'G5', sens: 'usage',
    mesure: 'le nombre d’ordonnances prises par le Gouvernement à la place de la loi, sur habilitation du Parlement, et la part ratifiée par une loi dans les 3 ans (article 38 de la Constitution)',
    neMesurePas: 'le contenu ni la portée de chaque ordonnance ; ni le débat sur la loi qui habilite le Gouvernement',
    variations: [
      'les crises : 122 ordonnances en 2020, pendant l’épidémie',
      'les recodifications, qui passent souvent par ordonnance',
      'le délai : les ordonnances récentes peuvent encore être ratifiées',
    ],
    regle: 'une ordonnance devient caduque si le projet de loi de ratification n’est pas déposé dans le délai fixé ; depuis 2008, la ratification doit être expresse (article 38 de la Constitution)',
    bilan: 'le nombre d’ordonnances est connu dès leur publication au Journal officiel ; la part ratifiée est un bilan, complet seulement 3 ans après',
  },
  {
    code: 'G7', sens: 'usage',
    mesure: 'la part des lois promulguées dont le Gouvernement a engagé la procédure accélérée (article 45, alinéa 2, de la Constitution) : une seule lecture par assemblée avant la commission mixte paritaire',
    neMesurePas: 'la durée réelle des débats, ni l’importance des textes ; les lois de finances et les traités ne sont pas comptés',
    variations: [
      'la part des propositions de loi, que le Gouvernement peut aussi accélérer',
      'les crises, qui appellent des textes rapides',
      'le calendrier : fin de session, fin de législature',
    ],
    regle: 'depuis la révision du 23 juillet 2008, les Conférences des présidents des deux assemblées peuvent s’y opposer conjointement (article 45, alinéa 2, de la Constitution)',
    repere: 'depuis 2017, un groupe n’a eu seul la majorité absolue de l’Assemblée nationale (289 sièges sur 577) que du 27 juin 2017 au 19 mai 2020 (La République en marche, 313 membres et apparentés au départ, 288 le 20 mai 2020) ; aucun groupe ne l’a eue depuis, ni en 16e ni en 17e législature',
  },
  {
    code: 'G8', sens: 'usage',
    mesure: 'les recours du Gouvernement à l’article 44 de la Constitution à l’Assemblée nationale : refus d’examiner les amendements qui n’ont pas été soumis à la commission (alinéa 2) et vote unique sur tout ou partie d’un texte (alinéa 3, « vote bloqué »), lus dans chaque compte rendu de séance',
    neMesurePas: 'le nombre d’amendements écartés, ni les recours au Sénat ; une demande faite par des députés et refusée par le Gouvernement n’est pas un recours',
    variations: [
      'l’obstruction, par le dépôt de très nombreux amendements ou sous-amendements',
      'la pratique du Gouvernement, qui dit ne recourir à l’alinéa 2 qu’avec l’accord d’une majorité des groupes',
      'la composition de l’Assemblée nationale',
    ],
    regle: 'l’alinéa 2 joue après l’ouverture du débat en séance ; l’alinéa 3 ne retient que les amendements proposés ou acceptés par le Gouvernement (article 44 de la Constitution)',
    repere: 'depuis 2017, un groupe n’a eu seul la majorité absolue de l’Assemblée nationale (289 sièges sur 577) que du 27 juin 2017 au 19 mai 2020 (La République en marche, 313 membres et apparentés au départ, 288 le 20 mai 2020) ; aucun groupe ne l’a eue depuis, ni en 16e ni en 17e législature',
  },
  {
    code: 'G6', sens: 'usage',
    mesure: 'le nombre de jours passés sous l’état d’urgence et sous l’état d’urgence sanitaire, avec chaque épisode, son territoire et ses textes',
    neMesurePas: 'les mesures d’exception reprises dans le droit commun après la fin d’un régime ; ni l’étendue des pouvoirs employés pendant un épisode',
    variations: [
      'les événements : attentats de 2015, épidémie de 2020 à 2022, troubles en outre-mer',
      'la création de l’état d’urgence sanitaire en 2020',
      'le territoire concerné, d’une collectivité au pays entier',
    ],
    regle: 'au-delà de 12 jours, l’état d’urgence ne peut être prorogé que par une loi (loi du 3 avril 1955)',
  },
  {
    code: 'G4', sens: 'usage',
    mesure: 'les associations et groupements de fait dissous par décret depuis 2000, les motifs invoqués et l’issue des recours devant le Conseil d’État',
    neMesurePas: 'l’activité réelle des groupements dissous ; ni les autres restrictions de la liberté d’association',
    variations: [
      'la loi du 24 août 2021, qui a ajouté des motifs de dissolution',
      'les violences ou attentats qui précèdent certaines dissolutions',
      'les décrets qui dissolvent plusieurs groupements à la fois',
    ],
    regle: 'les motifs de dissolution sont fixés par l’article L. 212-1 du code de la sécurité intérieure ; le décret peut être contesté devant le Conseil d’État',
  },
  {
    code: 'C7', sens: 'contre-pouvoir',
    mesure: 'les membres nommés au Conseil constitutionnel depuis 1959, l’autorité qui les a nommés et la personne qui l’exerçait, leur parcours tel que le Conseil le publie, et depuis 2010 le vote des commissions des lois sur chaque nomination',
    neMesurePas: 'l’indépendance d’un membre une fois nommé (ses votes au Conseil ne sont pas publics et les délibérations restent secrètes pendant 25 ans) ; ni ses opinions, ni ses liens personnels avec l’autorité qui le nomme',
    variations: [
      'le vivier dans lequel les autorités choisissent (anciens parlementaires, hauts fonctionnaires, magistrats, universitaires), qui a changé selon les époques',
      'la majorité au Parlement, qui pèse sur le vote des commissions',
      'le nombre de nominations à une date : trois en temps normal, davantage après un décès ou une démission',
    ],
    regle: 'article 56 de la Constitution (neuf membres nommés pour neuf ans) et article 13, dernier alinéa : depuis la loi organique du 23 juillet 2010, une nomination ne peut avoir lieu si les votes contre atteignent les trois cinquièmes des suffrages exprimés dans les commissions des lois',
  },
  {
    code: 'R1', sens: 'contre-pouvoir',
    mesure: 'les arrêts de la Cour européenne des droits de l’homme contre la France, par année de l’arrêt, et parmi eux ceux qui constatent au moins une violation de la Convention, article par article ; pour chaque arrêt, l’état de son exécution tel que le Conseil de l’Europe le publie',
    neMesurePas: 'le nombre de violations ni de personnes concernées ; ni les requêtes déclarées irrecevables, ni les atteintes qui n’ont pas été portées devant la Cour',
    variations: [
      'le nombre de requêtes déposées et le filtre de recevabilité de la Cour',
      'le délai de jugement : un arrêt juge souvent des faits survenus cinq à dix ans plus tôt',
      'les affaires répétitives, jugées en série quand un même problème touche de nombreux requérants',
    ],
    regle: 'la requête n’est recevable qu’après épuisement des voies de recours internes (article 35 de la Convention) ; l’État doit exécuter l’arrêt, sous la surveillance du Comité des Ministres du Conseil de l’Europe (article 46)',
  },
  {
    code: 'D2', sens: 'paroles',
    mesure: 'les emplois, dans les débats, d’expressions qui mettent en cause la légitimité des juges et des autres arbitres de la vie publique, par orateur et par groupe politique (à l’Assemblée, taux pour 100 sièges)',
    neMesurePas: 'le poids de chaque emploi ; ni l’intention de l’orateur au-delà du classement du passage',
    variations: [
      'le classement des passages par un modèle d’IA, relu par une autre IA',
      'les expressions inscrites à la liste après coup (comptes rétrospectifs avant le 21 novembre 2026)',
      'le nombre de séances de chaque période',
      'la taille des groupes : le tableau par groupe rapporte les emplois aux sièges',
    ],
  },
  {
    code: 'D3', sens: 'paroles',
    mesure: 'les emplois, dans les débats, d’expressions qui placent un adversaire hors de la communauté politique, par orateur et par groupe politique (à l’Assemblée, taux pour 100 sièges)',
    neMesurePas: 'le poids de chaque emploi ; ni l’intention de l’orateur au-delà du classement du passage',
    variations: [
      'le classement des passages par un modèle d’IA, relu par une autre IA',
      'les expressions inscrites à la liste après coup (comptes rétrospectifs avant le 21 novembre 2026)',
      'le nombre de séances de chaque période',
      'la taille des groupes : le tableau par groupe rapporte les emplois aux sièges',
    ],
  },
  {
    code: 'D5', sens: 'paroles',
    mesure: 'les emplois, dans les débats, de cadres de la guerre et de l’exception appliqués à la vie civile, pour 1 million de mots prononcés',
    neMesurePas: 'le poids de chaque emploi ; ni les décisions prises sous ces mots',
    variations: [
      'les événements (attentats, épidémie, Jeux olympiques)',
      'les expressions inscrites à la liste après coup (comptes rétrospectifs avant le 21 novembre 2026)',
      'la taille des groupes : le tableau par groupe rapporte les emplois aux sièges',
    ],
  },
  {
    code: 'D1', sens: 'paroles',
    mesure: 'pour un même sujet, la part de chaque terme employé dans les débats (par exemple « clandestins » ou « étrangers sans titre de séjour »)',
    neMesurePas: 'l’intention de l’orateur : un terme peut être cité pour être critiqué ; ni le sens d’une hausse, qui dépend de la famille (dans la famille « surveillance de l’espace public », les termes les plus marqués sont surtout ceux des critiques de la surveillance)',
    variations: [
      'les sujets à l’ordre du jour',
      'la composition de l’Assemblée : un groupe qui gagne des sièges apporte son vocabulaire',
      'les termes inscrits à la liste après coup (comptes rétrospectifs avant le 21 novembre 2026)',
    ],
  },
]

export type CodeEtage = 'regles' | 'usage' | 'contre-pouvoirs' | 'paroles'

export interface Etage {
  code: CodeEtage
  titre: string
  texte: string
  /** Indicateurs de l'étage, dans l'ordre d'affichage ; vide pour les règles (registre des actes). */
  codes: readonly string[]
  /** Page liée sous le texte de l'étage (registre des actes, 05/12/2026). */
  lien?: { chemin: string; libelle: string }
}

/** Vue d'ensemble en trois étages (rapport de lecture du 04/12, § 5.2), plus les paroles des débats. */
export const ETAGES: readonly Etage[] = [
  {
    code: 'regles', titre: 'Les règles', codes: [],
    texte: 'Les actes qui changent les règles (révision de la Constitution, saisine ou nomination d’un contre-pouvoir, pouvoirs de police administrative, droit électoral, libertés publiques) ne forment pas une série : un seul texte suffit. Ils sont relevés dans un registre, avec la phrase qui modifie chaque texte.',
    lien: { chemin: '/registre-des-actes', libelle: 'Registre des actes qui changent les règles' },
  },
  {
    code: 'usage', titre: 'L’usage des procédures', codes: ['G1', 'G7', 'G8', 'G5', 'G6', 'G4'],
    texte: 'Ce que le Gouvernement fait des procédures que lui donnent la Constitution et la loi.',
  },
  {
    code: 'contre-pouvoirs', titre: 'Les contre-pouvoirs', codes: ['G2', 'C1', 'C4', 'C2', 'C3', 'C6', 'C7', 'R1'],
    texte: 'Ce que font l’Assemblée nationale et le Conseil constitutionnel pour contrôler le Gouvernement et la loi, et ce que juge la Cour européenne des droits de l’homme.',
  },
  {
    code: 'paroles', titre: 'Les paroles des débats', codes: ['D2', 'D3', 'D5', 'D1'],
    texte: 'Expressions employées dans les débats de l’Assemblée nationale et du Sénat. Cette partie est moins factuelle que les autres : chaque passage est classé en partie par un modèle d’IA, puis relu une seconde fois par une IA.',
  },
]

export const mesureDe = (code: string) => MESURES.find(m => m.code === code)
export const etageDe = (code: string) => ETAGES.find(e => e.codes.includes(code))
