# Jalon 3 : listes de mots, méthode et premier essai

*Note de travail, ouverte le 17/11/2026. Elle rassemble les décisions du porteur du 16/11/2026 et le premier essai sur la 17e législature. Elle sera reprise pour la page de méthode du site.*

## 1. Ce qu'on veut voir

Des mots qui se répandent dans la parole publique officielle peuvent précéder un glissement autoritaire. C'est la thèse commune de C. Viktorovitch (*Logocratie*), d'O. Mannoni (*Coulée brune*) et de V. Klemperer (*LTI*). L'observatoire compte certains mots dans les comptes rendus des débats, pour voir quand ils apparaissent, qui les emploie, et quand ils atteignent le banc du Gouvernement.

## 2. Décisions du porteur (16/11/2026)

1. **Dans l'observatoire, signalé comme moins factuel.** Les listes de mots entrent dans l'observatoire actuel, pas sur un autre site. Cette partie est présentée comme moins factuelle que le reste, car le choix des mots est en partie arbitraire, et sa méthode est publiée en entier.
2. **Sources officielles seulement.** On ne compte que dans des sources primaires publiées en données ouvertes sur des sites officiels : comptes rendus, procès-verbaux, textes de loi. La presse sert d'alerte pour suggérer des mots, jamais de source de comptage.
3. **Origine des mots candidats** :
   - détection automatique des expressions émergentes (L8) ;
   - professions de foi (M5) ;
   - lexiques publiés par des chercheurs ;
   - la presse, comme alerte ;
   - le porteur.
4. **Passé et temps réel.**
   - Les essais sur le passé sont publiés comme des **rétrospectives**, pour montrer que la méthode retrouve des mots dont on sait qu'ils se sont répandus. Ils ne mesurent rien et on n'en tire pas de conclusion.
   - En temps réel, **un mot est désigné, avec sa date, avant d'être compté**. On évite ainsi de choisir les mots après avoir vu les résultats.
5. **La neutralité est dans la méthode, pas dans le résultat.**
   - Les listes sont organisées par **fonction** du mot, pas par camp politique.
   - La priorité va à deux questions : qui l'emploie, et quand il atteint le Gouvernement.
6. **Deux couches, publiées séparément.**
   - **Les faits** : nombre d'occurrences, dates, orateur, groupe à la date de la séance, et tous les extraits, sans prise de position.
   - **Une interprétation automatisée.** Un modèle de langue classe chaque occurrence :
     - premier degré ;
     - dénonciation ou citation ;
     - nom propre ;
     - autre.
   - Cette couche est publiée comme « interprétation automatisée ». Sa fiabilité est mesurée sur un échantillon lu par le porteur, ses consignes sont publiées, et le classement est figé pour chaque version des consignes et du modèle.
7. **Règle des guillemets abandonnée.** Une règle simple marquait une occurrence comme « citée » quand elle était entre guillemets ou suivait une formule comme « prétendu » ou « ce que vous appelez ». Elle a été abandonnée, car elle n'était juste que dans 35 cas sur 51 (§ 4).
8. Jalon conduit par le porteur et l'agent, sans le juriste.

## 3. Données

- **Comptes rendus intégraux de l'Assemblée nationale** : format « syceron », un fichier par législature sur `data.assemblee-nationale.fr`. 149 Mo pour la 15e, 58 Mo pour la 16e, 62 Mo pour la 17e (archives zip).
  - Chaque paragraphe donne l'identifiant de l'orateur, son nom, sa qualité (« ministre de l'intérieur »…) et le type d'intervention (`code_grammaire` : parole, interruption, rappel au règlement…).
  - **Anomalie de la source** (constatée le 18/11/2026, revue de nuit n° 16) : l'archive de la 16e législature contient `CRSANR5L16S2021O1N144`, copie de la séance du 1er février 2021 (15e législature, `CRSANR5L15S2021O1N144`) marquée « législature 16 ». Les scripts écartent toute séance datée hors des dates de sa législature (15e : 21/06/2017 – 21/06/2022 ; 16e : 22/06/2022 – 09/06/2024 ; 17e : depuis le 18/07/2024) et l'affichent ; ce cas est le seul.
- **Groupe de l'orateur à la date de la séance** : mandats de groupe du référentiel AMO30, déjà collecté pour le jalon 1.
- **Stockage** : rien n'est encore collecté sur le VPS. Une règle de conservation sera proposée avec ses chiffres avant de coder la collecte : dernière version, plus une par mois, soit environ 0,8 Go par an. Pas de texte intégral en base.

## 4. Premier essai : 17e législature (16/11/2026)

**Script** : `explorations/cr_mots.py`.
- 11 expressions du jeu d'essai, avec leurs variantes fixées avant de lire les résultats.
- 304 occurrences, trouvées en 41 secondes sur toute la législature, sur le poste.

| Expression | Occurrences | dont interruptions | Première | Première au banc du Gouvernement |
|---|---:|---:|---|---|
| submersion migratoire | 112 | 4 | 31/10/2024 | 19/02/2025 (Premier ministre) |
| ensauvagement | 44 | 0 | 28/10/2024 | 30/06/2026 (ministre de l'intérieur) |
| grand remplacement | 42 | 6 | 31/10/2024 | — |
| wokisme, woke | 38 | 8 | 28/10/2024 | 27/03/2025 (ministre délégué) |
| islamo-gauchisme | 22 | 1 | 22/10/2024 | — |
| écoterrorisme | 19 | 6 | 06/11/2024 | — |
| décivilisation | 10 | 0 | 23/01/2025 | — |
| gouvernement des juges | 7 | 0 | 31/03/2025 | — |
| théorie du genre | 4 | 0 | 03/12/2024 | 03/12/2024 (ministre) |
| remigration | 3 | 0 | 06/02/2025 | 03/11/2026 (ministre) |
| anti-France | 3 | 0 | 29/04/2025 | — |

*Ces chiffres sont bruts. Ils ne disent pas si le mot est employé ou cité pour être dénoncé. Une « première au banc du Gouvernement » peut être une citation ou un démenti. Ils ne sont pas publiables en l'état.*

**Classement d'un échantillon** :
- 58 occurrences, 6 au plus par expression, tirées au sort (graine 20261116) ;
- classées à la main par l'agent, pour juger si la seconde couche est faisable.

| Classe | Occurrences |
|---|---:|
| premier degré | 25 |
| dénonciation ou citation | 26 |
| autre ou ambigu | 6 |
| nom propre | 1 |

- **Règle des guillemets** : juste dans 35 cas sur 51 (premier degré ou dénonciation). Elle classe comme employés 13 passages qui dénoncent le mot. C'est la raison de son abandon.
- **Faisabilité** : environ 9 cas sur 10 sont clairs à la lecture. Les cas difficiles sont de quatre sortes :
  - un autre sens du mot (« décivilisation » au sens de N. Elias) ;
  - des orateurs qui ne sont pas députés (personnes auditionnées) ;
  - des démentis ministériels ;
  - des noms propres.
- **Contraste dans l'échantillon** :
  - « submersion migratoire » : 6 occurrences sur 6 au premier degré ;
  - « grand remplacement » : 1 sur 6, et au sens figuré.

  Sur 6 occurrences, ce n'est qu'une indication. L'hémicycle filtre sans doute les mots les plus stigmatisés. La part de chaque mot dans une famille de termes concurrents (idée G1) permettrait de le mesurer.

## 5. Ce que nous mesurons, et ce que nous ne mesurons pas

- **Mesuré** : la langue des institutions, c'est-à-dire ce qui est dit en séance et publié au compte rendu officiel.
- **Non mesuré** :
  - les plateaux de télévision et de radio, les réseaux sociaux et les meetings : leurs transcriptions ne sont pas publiées en données ouvertes par une source officielle ;
  - le changement de **valeur** d'un mot (Klemperer : « fanatique » devenu un éloge), qui ne se voit pas dans une fréquence.
- **Lecture du signal** : qu'un mot franchisse le filtre de l'hémicycle, puis atteigne le banc du Gouvernement, est un signal d'autant plus net que ce filtre existe.

## 6. État de l'art (revue de nuit n° 15)

- **Usage ou mention.** Les modèles de langue confondent l'emploi d'un mot et sa citation, et des consignes qui expliquent la distinction réduisent ces erreurs : K. Gligorić et al., NAACL 2024, [résumé](https://arxiv.org/abs/2404.01651). Aucune étude trouvée sur les débats parlementaires.
- **ParlaMint.** Corpus européens de débats parlementaires, sous licence CC BY 4.0, avec un corpus français qui couvrirait environ 2017-2022. Il pourrait servir de contrôle externe de nos comptes de la 15e législature. Sa source exacte reste à vérifier.

## 7. Suites

1. **Échantillon de référence** : environ 150 occurrences sur les 15e, 16e et 17e législatures. Le porteur en vérifie une vingtaine.
2. **Premières consignes de classement**, mesurées sur cet échantillon, avec l'erreur par classe.
   - Décidé le 17/11 : clé de l'API Claude sur le poste du porteur, hors dépôt, modèle Claude Haiku 5.5 ([jalon3-definitions.md](jalon3-definitions.md), § 7).
3. **Orateurs qui ne sont pas députés** : les repérer à part (pas de mandat de groupe à la date, qualité lue dans le compte rendu).
4. **Familles de termes concurrents** (G1) : une liste par fonction, fixée avant le comptage.
5. **Règle de stockage** des comptes rendus sur le VPS, chiffrée, à valider par le porteur avant de coder la collecte.
