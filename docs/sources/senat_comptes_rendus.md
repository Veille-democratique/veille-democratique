# Comptes rendus intégraux du Sénat (data.senat.fr)

*Note de l'agent du 22/11/2026 (jalon 5, lot 0). Archive téléchargée une fois sur le poste, avec l'accord du porteur. Constats tirés de la séance du 23/02/2026, dont les balises ont été relevées en entier, des balises d'orateurs des séances du 10/10/2017 et du 19/01/2021, et de la liste des fichiers de l'archive. Le reste n'est pas vérifié.*

## Accès

- `https://data.senat.fr/data/debats/cri.zip`, licence ouverte 2.0.
  - Collecte du 22/11/2026 : 549 863 507 octets compressés, MD5 calculée `e17ab0c8ef7dd3fe8b2599bd47ccbd3a`.
  - Le Sénat ne publie aucune empreinte. Le `Last-Modified` du serveur suit la refonte de l'archive, chaque nuit.
- Base de métadonnées associée : `debats.zip` (PostgreSQL 8.4, 34 Mo), non téléchargée.
- Contenu : 2 863 fichiers, 2,84 Go décompressés, **un fichier par jour de séance** (`cri/dAAAAMMJJ.xml`), de 2003 à aujourd'hui. On compte de 78 à 152 jours par an.
- Depuis le 21/06/2017, début de notre période : **1 068 fichiers, 1,18 Go**.
- Fichiers en ISO-8859-1. Le format est du XHTML enrichi de balises `cri:` (espace `http://senat.fr/schemas/thb/cri`), avec des entités HTML (`&#233;`).

## Structure utile

- `cri:sommaire` (sommaire), puis `cri:corps`.
- **Intervention** : `<cri:intervenant mat="86034E" nom="Gérard LARCHER" civ="M." qua="président de séance" type="1">`, suivie de paragraphes `<p id="par_N">`. La structure est comparable au `paragraphe` de l'Assemblée.
  - `mat` est le matricule du sénateur. Il sert aussi dans l'adresse de sa fiche (`/senateur/larcher_gerard86034e.html`).
  - `type="1"` désigne un sénateur, y compris un sénateur devenu ministre. `type="2"` désigne un autre intervenant, par exemple un ministre non sénateur. **À confirmer sur un échantillon plus large.**
  - `qua` : qualité, parfois vide pour un ministre (Roland Lescure le 23/02/2026 : `qua=""`, `type="2"`). La qualité figure aussi dans le texte (`cri:orateurqualite`). Pour repérer un membre du Gouvernement, il faut lire les deux.
- **Didascalies** : `<cri:infoentreparentheses>`, par exemple « (Applaudissements…) », « (La séance est ouverte à seize heures.) », « (M. le ministre sourit.) ». Elles sont balisées, ce qui est mieux qu'à l'Assemblée, où elles sont en italique dans le texte.
- **Sections** : `cri:titreS1` (attribut `libelle` = intitulé, `type` = nature de la discussion).
- **Groupe politique** : il n'est pas dans le compte rendu. Il est lu par le matricule dans `ODSEN_HISTOGROUPES.csv` (appartenances datées, code du groupe), puis le **libellé à la date** dans la table `libgrppol` de la base des sénateurs (`export_sens.zip`, dump PostgreSQL de 8,6 Mo). Le code ne suit pas les changements de nom (`UMP` = « Les Républicains » depuis le 02/06/2015), et le « nom court » d'ODSEN_HISTOGROUPES est le nom actuel.

## Différences avec l'Assemblée

| | Assemblée | Sénat |
|---|---|---|
| Unité | fichier par séance | fichier par jour (plusieurs séances possibles) |
| Orateur | `orateur/nom`, `qualite`, `id_acteur` | `nom`, `qua`, `mat`, `type` |
| Interruptions | code `INTERRUPTION_…` | à rechercher (pas vu dans l'échantillon) |
| Didascalies | italique dans le texte | balise `cri:infoentreparentheses` |
| Groupe | mandats datés (AMO30) | base des sénateurs, à vérifier |
| Mise à jour | archive par législature | archive entière, refaite chaque nuit |
| Empreinte | MD5 publiée | aucune |

## Conclusion pour le jalon 5

Le format est proche de celui de l'Assemblée. L'extraction des occurrences demande peu de travail : un lecteur par fichier, la qualité lue en deux endroits et le groupe pris dans une autre base. Volume et coût : voir `docs/jalon5/lot0-verifications.md`.
