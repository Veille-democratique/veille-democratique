import { describe, expect, it } from 'vitest'
import { INDICATEURS, RUBRIQUES, SLUGS_METHODE, ancienDeSlug, ancienneAncre, ancreIndicateur, cheminMethode, codesPublics, indicateursDeRubrique, indicateurParAncien } from '#shared/utils/indicateurs'
import { aUnFilAriane, ecartsCuisine, ecartsTypo, texteVisible } from '#shared/utils/cuisineInterne'

describe('codes publics des indicateurs (§ 3.4)', () => {
  it('codes et anciens codes uniques', () => {
    const codes = INDICATEURS.map(i => i.code)
    expect(new Set(codes).size).toBe(codes.length)
    const anciens = INDICATEURS.map(i => i.ancien).filter(Boolean)
    expect(new Set(anciens).size).toBe(anciens.length)
  })
  it('majuscule si et seulement si l\'indicateur a sa page', () => {
    for (const i of INDICATEURS) expect(i.code[0] === i.code[0]!.toUpperCase(), i.code).toBe(i.page !== null)
  })
  it('la lettre du code est celle de la rubrique, numéros continus par rubrique', () => {
    for (const r of Object.keys(RUBRIQUES)) {
      for (const casse of [r, r.toLowerCase()]) {
        const nums = INDICATEURS.filter(i => i.code[0] === casse).map(i => Number(i.code.slice(1)))
        expect(nums, casse).toEqual(nums.map((_, k) => k + 1))
      }
    }
    for (const i of INDICATEURS) expect(i.code[0]!.toUpperCase()).toBe(i.rubrique)
  })
  it('correspondance des anciens codes', () => {
    expect(indicateurParAncien('I3')?.code).toBe('C1')
    expect(indicateurParAncien('C1')?.code).toBe('C3')
    expect(indicateurParAncien('L8 a')?.code).toBe('D3')
    expect(indicateurParAncien('L4')?.code).toBe('d3')
  })
})

describe('contrôle « pas de cuisine interne »', () => {
  const regles = (t: string, chemin?: string) => ecartsCuisine(t, chemin).map(e => e.regle)

  it('repère les mots de la fabrication', () => {
    expect(regles('Décision du porteur du 19/11/2026')).toEqual(['mot « porteur »', '« décision du porteur » ou datée'])
    expect(regles('écrit par un agent d\'IA')).toEqual(['mot « agent »'])
    expect(regles('lectures du porteur et de l\'agent')).toEqual(['mot « porteur »', 'mot « agent »'])
    expect(regles('emploi des membres des familles des agents des missions officielles')).toEqual([])
    expect(regles('mise en ligne du jalon 3 ; voir le cadrage')).toEqual(['mot « jalon »', 'mot « cadrage »'])
    expect(regles('décision du 06/11/2026')).toEqual(['« décision du porteur » ou datée'])
  })
  it('laisse passer les décisions du Conseil constitutionnel', () => {
    expect(regles('la décision du Conseil constitutionnel n° 2023-863 DC')).toEqual([])
  })
  it('repère les anciens codes, pas les nouveaux ni les numéros de décision', () => {
    expect(regles('Méthode : I1 version 1')).toEqual(['ancien code'])
    expect(regles('L8 a — hors de la communauté ; L7 ; C3b ; H0 ; (H) ; FC')).toHaveLength(6)
    expect(regles('G1, C2, C4, C6, D1, d2 ; 2023-863 DC ; article L1 du code ; 49.3')).toEqual(['ancien code'])
    expect(regles('G1, C2, C4, C6, D1, d2 ; 2023-863 DC ; 49.3')).toEqual([])
  })
  it('page de l\'historique des méthodes exemptée', () => {
    expect(regles('I1 devient G1 (décision du 22/11/2026)', '/comprendre/historique-des-methodes')).toEqual([])
  })
  it('texte visible : sans scripts ni balises, avec titre et description', () => {
    const html = '<html><head><title>L7 · Site</title><meta name="description" content="porteur"><script>var jalon=1</script></head>'
      + '<body><h1 class="agent">Titre</h1><p>un&nbsp;texte</p><script>window.__NUXT__={cadrage:1}</script></body></html>'
    const t = texteVisible(html)
    expect(t).toBe('L7 · Site porteur Titre un\u00a0texte')
    expect(regles(t)).toEqual(['mot « porteur »', 'ancien code'])
  })
})

describe('entrée du menu active selon l\'adresse', async () => {
  const { entreeDuChemin, MENU } = await import('#shared/utils/indicateurs')
  it('rattache chaque page à sa rubrique', () => {
    expect(entreeDuChemin('/')).toBeNull()
    expect(entreeDuChemin('/indicateurs/49-3/17/2024-2025')).toBe('G')
    expect(entreeDuChemin('/composition')).toBe('G')
    expect(entreeDuChemin('/indicateurs/conseil-constitutionnel/cavaliers/17')).toBe('C')
    expect(entreeDuChemin('/conseil-constitutionnel')).toBe('C')
    expect(entreeDuChemin('/indicateurs/droits-et-libertes/familles')).toBe('C')
    expect(entreeDuChemin('/indicateurs/listes-de-mots/expressions/anti-france')).toBe('D')
    expect(entreeDuChemin('/themes/agriculture-et-peche')).toBe('T')
    expect(entreeDuChemin('/methodologie/listes-de-mots')).toBe('X')
    expect(entreeDuChemin('/glossaire/cavalier-legislatif')).toBe('X')
    expect(entreeDuChemin('/debatsx')).toBeNull()
  })
  it('chaque page d\'indicateur relève de l\'entrée de sa rubrique', () => {
    for (const i of INDICATEURS) if (i.page) expect(entreeDuChemin(i.page), i.code).toBe(i.rubrique)
    expect(MENU).toHaveLength(6)
    expect(MENU[0]!.chemin).toBe('/synthese')
    expect(entreeDuChemin('/synthese')).toBe('S')
  })
})

describe('typographie et fil d\'Ariane', () => {
  it('guillemets : espace insécable exigée à l\'intérieur', () => {
    expect(ecartsTypo('«\u00a0cavaliers\u00a0»')).toEqual([])
    expect(ecartsTypo('« cavaliers »')).toHaveLength(2)
    expect(ecartsTypo(texteVisible('<body>«&nbsp;oui&nbsp;» et «non»</body>'))).toHaveLength(2)
  })
  it('fil d\'Ariane avec lien vers l\'accueil', () => {
    expect(aUnFilAriane('<nav class="fil-ariane" aria-label="Fil d&#39;Ariane"><a href="/" class="x">Accueil</a>')).toBe(true)
    expect(aUnFilAriane('<nav class="fil-ariane" aria-label="Fil d\'Ariane">Listes</nav>')).toBe(false)
  })
})

describe('guillemets à l\'affichage', async () => {
  const { guillemets } = await import('#shared/utils/typographie')
  it('espace insécable à l\'intérieur, sans doublon', () => {
    expect(guillemets('« gouvernement des juges »')).toBe('«\u00a0gouvernement des juges\u00a0»')
    expect(guillemets('«eau» et «\u00a0assainissement\u00a0»')).toBe('«\u00a0eau\u00a0» et «\u00a0assainissement\u00a0»')
  })
})

describe('codesPublics', () => {
  it('traduit les codes de travail en un seul passage', () => {
    expect(codesPublics('familles 1, 2, 3 et 5 de C1 ; à côté de H ; C3a, C3b et C5 ; L8 a et L7')).toBe(
      'familles 1, 2, 3 et 5 de C3 ; à côté de C2 ; C4, C5 et C6 ; D3 et D2')
  })
  it('nomme les hypothèses et les facteurs confondants en mots', () => {
    expect(codesPublics("l'hypothèse H et l'hypothèse contraire H0 ; FC")).toBe("l'hypothèse et l'hypothèse contraire ; facteurs confondants")
  })
  it('ne touche pas aux mots ni aux numéros', () => {
    expect(codesPublics('Hémicycle, HLM, article L. 111-1, n° 2023-1234, C10')).toBe('Hémicycle, HLM, article L. 111-1, n° 2023-1234, C10')
  })
})

describe('indicateursDeRubrique', () => {
  it('présente la composition dans Gouvernement et Parlement et dans Conseil constitutionnel', () => {
    expect(indicateursDeRubrique('G').map(i => i.page)).toContain('/composition')
    expect(indicateursDeRubrique('C').at(-1)?.page).toBe('/composition#conseil')
  })
  it('ne présente que les indicateurs qui ont une page', () => {
    expect(indicateursDeRubrique('D').map(i => i.code)).toEqual(['D1', 'D2', 'D3', 'D4', 'D5'])
  })
})

describe('listes en mots', () => {
  it('nomme les listes citées par code dans les justifications et les limites', async () => {
    const { listesEnMots, motifLisible } = await import('../app/utils/listes')
    expect(listesEnMots('ce qui correspond au sens de la liste I7.')).toBe('ce qui correspond au sens de la liste « Disqualifier les arbitres ».')
    expect(listesEnMots('le sens de la liste I9.')).toBe("le sens de la liste « Cadres de la guerre et de l'exception ».")
    expect(listesEnMots('relève de la catégorie I8a hors de la communauté politique')).toBe('relève de la catégorie « Hors de la communauté politique »')
    expect(listesEnMots('Compté à la fois dans I8 a et ailleurs ; parts I6 rarement affichées.')).toBe('Compté à la fois dans « Hors de la communauté politique » et ailleurs ; parts des familles de termes rarement affichées.')
    expect(motifLisible("L8 a, relecture de tous les emplois par l'agent (19/11) : interruption « Bien sûr » : mise à distance."))
      .toBe('interruption « Bien sûr » : mise à distance')
  })
})

describe('texte cité', () => {
  it('ignore les paroles citées et les textes du modèle', () => {
    const html = '<body><blockquote>les premiers jalons</blockquote><p class="source" data-texte-cite="">il conteste ce cadrage</p><p>Le porteur</p></body>'
    expect(ecartsCuisine(texteVisible(html)).map(e => e.regle)).toEqual(['mot « porteur »'])
  })
})

describe('adresses de méthode en mots (phase A, 29/11/2026)', () => {
  it('ne se recouvrent pas entre codes de travail', () => {
    const slugs = Object.values(SLUGS_METHODE)
    expect(new Set(slugs).size).toBe(slugs.length)
    for (const s of slugs) expect(ancienDeSlug(s)).toBeDefined()
  })
  it('traduisent les anciens codes', () => {
    expect(cheminMethode('I1')).toBe('/methode/49-3')
    expect(cheminMethode('C1')).toBe('/methode/familles-de-normes')
    expect(cheminMethode('L7')).toBe('/methode/listes-de-mots')
    expect(ancreIndicateur('L8 a')).toBe('indicateur-hors-de-la-communaute-politique')
    expect(ancienneAncre('L8 a')).toBe('indicateur-L8a')
  })
})
