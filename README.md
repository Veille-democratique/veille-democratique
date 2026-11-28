# Veille démocratique

Code source du site [veille-democratique.fr](https://veille-democratique.fr), site citoyen et non officiel, sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel. Il rend lisibles les décisions du Parlement et du Conseil constitutionnel, ainsi que les débats en séance, par des indicateurs factuels et sourcés.

Ce dépôt est un **miroir** : il est republié à chaque mise en ligne du site, à partir d'un dépôt de travail qui reste privé. L'historique ne contient donc qu'un commit par publication. La date de chaque commit permet de vérifier quand une méthode ou une inscription au registre des listes de mots a été publiée.

## Ce qu'on y trouve

| Dossier | Contenu |
|---|---|
| `backend/` | API et calculs (Django 6.1, Django Ninja, PostgreSQL) : collecte des sources, transformation, indicateurs, listes de mots |
| `frontend/` | site (Nuxt 4, Vue, graphiques Apache ECharts), rendu côté serveur |
| `explorations/` | scripts qui ont servi à inspecter les fichiers réels des sources avant d'écrire le code |
| `verifications/` | comparaison des indicateurs publiés avec des sources externes indépendantes |
| `skill/` | skill pour les agents (Claude Code et autres) : interroger l'API du site et citer ses chiffres correctement |
| `docs/` | définitions des indicateurs, méthode des listes de mots, consignes de classement, registre, fiches des sources, modèle de données |

La méthode de chaque indicateur est aussi publiée sur le site, dans les pages « Méthode ».

## Interroger l'observatoire avec un agent

L'API est publique, en lecture seule et sans clé (`https://veille-democratique.fr/api/docs`) ; `https://veille-democratique.fr/llms.txt` la présente aux modèles de langue. Le dossier `skill/veille-democratique/` contient un skill prêt à l'emploi : pour Claude Code, le copier dans `~/.claude/skills/`. Il explique les adresses utiles et la façon de citer les chiffres sans leur prêter d'interprétation.

## Lancer le site en local

```bash
cp .env.example .env            # puis remplir les valeurs
docker compose up -d            # PostgreSQL

cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -e '.[dev]'
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collecter      # téléchargement des sources (quelques minutes)
.venv/bin/python manage.py transformer
.venv/bin/python manage.py calculer_indicateurs
.venv/bin/python manage.py runserver      # API : http://127.0.0.1:8000/api/docs
.venv/bin/pytest -q

cd ../frontend
npm ci
npm run dev                     # http://localhost:3000
npm test
```

Les données des listes de mots, tirées des comptes rendus des débats, sont préparées hors de ce dépôt puis importées. Les fiches de `docs/sources/` et `docs/jalon3/` décrivent comment elles sont produites.

## Licences

- **Code** : GNU Affero General Public License, version 3 (`LICENSE`). Si vous faites tourner une version modifiée de ce code sur un serveur accessible au public, vous devez en publier le code source.
- **Données et textes** publiés par le site : Licence ouverte 2.0 (Etalab), celle des sources. Les données des sources restent sous la licence de leur producteur.
- Éléments tiers : voir `NOTICE`.

## Signaler une erreur

Par courriel à contact@veille-democratique.fr. Les corrections sont datées et publiées sur la page « Sources et corrections » du site.
