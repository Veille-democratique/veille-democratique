// Licence des contenus et des données de l'observatoire (décision du porteur du 22/11/2026, cadrage § 9) :
// Licence ouverte 2.0, celle des sources (AN, DILA, Sénat) ; elle se déclare compatible avec CC BY (texte de la
// licence, « Compatibilité »), d'où la mention pour les réutilisateurs habitués aux Creative Commons.
export const LICENCE = {
  nom: 'Licence ouverte 2.0',
  url: 'https://www.etalab.gouv.fr/licence-ouverte-open-licence/',
  compatible: 'CC BY 4.0',
  urlCompatible: 'https://creativecommons.org/licenses/by/4.0/deed.fr',
}

// Code source du site (dépôt public, miroir republié à chaque mise en ligne ; décisions du porteur des 23 et 28/11/2026)
export const CODE_SOURCE = {
  url: 'https://github.com/Veille-democratique/veille-democratique',
  licence: 'GNU AGPL v3',
  urlLicence: 'https://www.gnu.org/licenses/agpl-3.0.fr.html',
}

// Jeux de données republiés sur data.gouv.fr (décision du porteur du 08/12/2026, jeux publiés le 10/12/2026) :
// liens distants vers les exports du site, relus par data.gouv.fr, sans copie à tenir à jour.
export const DATA_GOUV = {
  url: 'https://www.data.gouv.fr/organizations/veille-democratique',
}

// Copie datée d'une partie des données, déposée sur Zenodo par le porteur le 23/12/2026 pour être citable. `doi`
// désigne toutes les versions (mène à la plus récente), `doiVersion` la version décrite ici : les mettre à jour,
// avec `version` et `date`, à chaque nouveau dépôt. `codes` : indicateurs (codes de travail) dont le détail y figure.
export const ZENODO = {
  titre: 'Ordonnances et contrôle de constitutionnalité des lois en France : données de Veille démocratique',
  doi: '10.5281/zenodo.25573755',
  doiVersion: '10.5281/zenodo.25573756',
  version: '1.0',
  date: '2026-12-23',
  codes: ['OR', 'I3', 'C3a', 'C3b', 'C5'],
}
export const urlDoi = (doi: string) => `https://doi.org/${doi}`
