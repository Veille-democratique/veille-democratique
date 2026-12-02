// Prédictions écrites avant de lire les données (page de synthèse, docs/synthese/etude.md, § 2 à 4 ; décisions du
// porteur du 29/11/2026). Source unique : la page /synthese et l'en-tête de chaque page d'indicateur les lisent ici.
// Règles : prédictions en sens, jamais en chiffres ; datées et versionnées ; on ne les réécrit pas après avoir vu
// des données nouvelles : une révision ajoute une version, avec sa date et son motif. Aucun verdict, aucun score.
// Typographie : espaces insécables déjà dans les textes (contrôlées par tests/predictions.test.ts).

export type CodeSigne = 'S1' | 'S2' | 'S3' | 'S4' | 'S5'

export interface Signe {
  code: CodeSigne
  titre: string
  /** Question posée au lecteur. */
  question: string
  /** D'où vient le signe (littérature lue). */
  origine: string
  /** Ce qui n'est pas encore mesuré pour ce signe, et l'état de la piste. */
  nonMesure: readonly { texte: string; etat: string }[]
}

export interface Prediction {
  /** Code public de l'indicateur (shared/utils/indicateurs.ts). */
  code: string
  signe: CodeSigne
  /** Ce qu'on devrait observer si le pouvoir glisse vers l'autoritarisme. */
  siGlissement: string
  /** Ce qu'on devrait observer sinon. */
  sinon: string
  /** Facteurs qui peuvent faire varier la série sans glissement ni retour. */
  confondants: readonly string[]
}

export const VERSION_PREDICTIONS = { version: 1, date: '2026-11-29' } as const

export const SIGNES: readonly Signe[] = [
  {
    code: 'S1', titre: 'Les arbitres',
    question: 'Les juges et le Conseil constitutionnel peuvent-ils toujours contrôler, et sont-ils respectés ?',
    origine: "Amnesty International France (signe 7) ; Levitsky et Ziblatt (« capturer les arbitres ») ; Scheppele (légalisme autocratique)",
    nonMesure: [{ texte: 'Dispositions censurées comme cavaliers puis adoptées de nouveau', etat: 'plus tard' }],
  },
  {
    code: 'S2', titre: 'Le Parlement',
    question: 'Le Parlement délibère-t-il et contrôle-t-il encore le Gouvernement ?',
    origine: 'Levitsky et Ziblatt (retenue institutionnelle) ; van Lit et van Ham',
    nonMesure: [],
  },
  {
    code: 'S3', titre: "L'exception",
    question: "L'exception devient-elle la règle ?",
    origine: "Amnesty International France (signe 4) ; Arendt",
    nonMesure: [{ texte: "Mesures des régimes d'exception reprises dans le droit commun", etat: 'plus tard' }],
  },
  {
    code: 'S4', titre: "L'opposition et la société civile",
    question: "Peut-on encore s'opposer, s'associer, manifester ?",
    origine: "Amnesty International France (signe 2) ; Levitsky et Ziblatt (restreindre les libertés de l'opposition)",
    nonMesure: [
      { texte: 'Interdictions de manifester', etat: "à l'étude" },
    ],
  },
  {
    code: 'S5', titre: "L'adversaire désigné en ennemi",
    question: "Le pouvoir et les élus présentent-ils l'adversaire comme un ennemi ?",
    origine: "Amnesty International France (signe 5) ; Levitsky et Ziblatt (nier la légitimité de l'adversaire) ; Klemperer",
    nonMesure: [],
  },
]

/** Hors champ, dit sur la page de synthèse : aucune source primaire ouverte, ou un autre site s'en charge. */
export const HORS_CHAMP: readonly string[] = [
  'la liberté de la presse',
  'les inégalités',
  'la surveillance en pratique',
  'les élections',
]

export const PREDICTIONS: readonly Prediction[] = [
  {
    code: 'C1', signe: 'S1',
    siGlissement: 'la part des lois soumises au Conseil constitutionnel baisse, ou les règles de saisine changent ; des dispositions censurées sont adoptées de nouveau',
    sinon: 'la part des lois soumises au Conseil reste stable, et ses censures sont suivies',
    confondants: ['majorité absolue ou relative', 'nombre de lois adoptées'],
  },
  {
    code: 'C2', signe: 'S1',
    siGlissement: "la part des lois censurées pour atteinte aux droits et libertés augmente d'une législature à l'autre",
    sinon: "la part reste stable, ou les marges d'incertitude des législatures se recouvrent",
    confondants: ['part des lois soumises au Conseil', 'questions prioritaires de constitutionnalité encore incomplètes pour les lois récentes'],
  },
  {
    code: 'C3', signe: 'S1',
    siGlissement: 'les censures augmentent dans les familles « libertés personnelles et publiques » et « organisation des pouvoirs »',
    sinon: 'la répartition entre familles reste stable',
    confondants: ['part des lois soumises au Conseil', 'questions prioritaires de constitutionnalité encore incomplètes pour les lois récentes'],
  },
  {
    code: 'C4', signe: 'S1',
    siGlissement: "la part des lois qui échappent à tout contrôle du Conseil constitutionnel augmente",
    sinon: 'la part reste stable',
    confondants: ['il faut 5 ans de recul pour qu’une loi récente ait pu être contestée'],
  },
  {
    code: 'D2', signe: 'S1',
    siGlissement: 'les emplois augmentent, et viennent du banc du Gouvernement ou de la majorité',
    sinon: "les emplois restent rares, surtout dans l'opposition, et souvent cités à distance",
    confondants: ['classement des passages par un modèle d’IA, relu', 'expressions ajoutées après coup (séries rétrospectives)'],
  },
  {
    code: 'G1', signe: 'S2',
    siGlissement: 'les 49.3 augmentent hors des textes budgétaires, ou sont employés alors que le Gouvernement a une majorité absolue',
    sinon: "les 49.3 restent limités aux budgets, et liés à l'absence de majorité",
    confondants: ["majorité absolue ou relative (composition de l'Assemblée)", 'révision constitutionnelle de 2008, qui limite le 49.3 hors budget'],
  },
  {
    code: 'G2', signe: 'S2',
    siGlissement: 'des règles nouvelles restreignent la censure, ou des motions sont empêchées',
    sinon: 'les motions sont déposées, votées, et parfois adoptées',
    confondants: ['majorité absolue ou relative'],
  },
  {
    code: 'C6', signe: 'S2',
    siGlissement: 'les articles censurés parce qu’ils n’avaient pas leur place dans la loi augmentent',
    sinon: 'leur nombre reste stable',
    confondants: ['taille des textes'],
  },
  {
    code: 'G5', signe: 'S2',
    siGlissement: "le nombre d'ordonnances augmente et leur ratification par le Parlement devient rare",
    sinon: "le nombre d'ordonnances et la part ratifiée restent stables",
    confondants: ['crises (122 ordonnances en 2020, crise sanitaire)', 'grandes recodifications', "fin de législature (moins de temps pour ratifier)", "délai de ratification encore ouvert pour les ordonnances récentes"],
  },
  {
    code: 'D5', signe: 'S3',
    siGlissement: 'les cadres de la guerre et de l’exception appliqués à la vie civile augmentent au banc du Gouvernement',
    sinon: 'ils varient sans tendance',
    confondants: ['événements (attentats, crise sanitaire, Jeux olympiques)', 'liste récente'],
  },
  {
    code: 'G6', signe: 'S3',
    siGlissement: "les régimes d'exception durent plus longtemps, sont prorogés à répétition et leurs mesures passent dans le droit commun",
    sinon: "ils restent rares, brefs et sont levés",
    confondants: ['événements (attentats de 2015, épidémie de 2020 à 2022, troubles outre-mer)', "création de l'état d'urgence sanitaire en 2020, sans antécédent", 'territoire très variable (tout le pays ou une collectivité)'],
  },
  {
    code: 'G4', signe: 'S4',
    siGlissement: "le nombre de groupements dissous augmente, les motifs invoqués s'élargissent, des groupements sans violence sont visés, et le Conseil d'État suspend ou annule une part croissante des décrets",
    sinon: 'les dissolutions restent rares, leurs motifs constants, et presque toutes sont confirmées par le juge',
    confondants: ["loi du 24 août 2021, qui a ajouté des motifs de dissolution", 'attentats et violences qui précèdent certaines dissolutions', 'décrets qui dissolvent plusieurs groupements à la fois'],
  },
  {
    code: 'D3', signe: 'S5',
    siGlissement: 'les expressions qui placent un adversaire hors de la communauté politique augmentent, surtout au banc du Gouvernement et de la majorité',
    sinon: 'elles restent stables, ou sont portées par les groupes des extrémités',
    confondants: ['classement des passages par un modèle d’IA, relu', 'expressions ajoutées après coup (séries rétrospectives)'],
  },
  {
    code: 'D1', signe: 'S5',
    siGlissement: 'les termes stigmatisants gagnent sur les termes neutres qui nomment le même sujet',
    sinon: 'les parts de chaque terme restent stables',
    confondants: ["sujets à l'ordre du jour"],
  },
]

export const predictionDe = (code: string) => PREDICTIONS.find(p => p.code === code)
export const predictionsDuSigne = (s: CodeSigne) => PREDICTIONS.filter(p => p.signe === s)
export const signeDe = (s: CodeSigne) => SIGNES.find(x => x.code === s)!
