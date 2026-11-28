// Contrôle « pas de cuisine interne » (jalon 4, lot 1 ; docs/jalon4/etude-et-plan.md, § 2 et § 3.4) : le site ne parle
// pas de sa fabrication et n'affiche pas les codes de travail. Appliqué au HTML rendu par le serveur de chaque page
// publique (e2e/cuisine-interne.spec.ts) ; les règles sont testées dans tests/cuisineInterne.test.ts.

export interface Ecart { regle: string; extrait: string }

/** Pages où l'historique et les anciens codes ont leur place (table de correspondance, changements datés). */
export const PAGES_EXEMPTEES: readonly string[] = ['/comprendre/historique-des-methodes']

// Anciens codes de travail. C1, C3 et C5 sont exclus : ce sont aussi des codes publics (§ 3.4) ; ils disparaissent
// avec le lexique. « H » seul est trop ambigu : seulement « (H) ».
const ANCIENS_CODES = /(?<![\p{L}\d/-])(?:I[1-8](?: ?[ab])?|C3[ab]|L[1-8](?: ?[ab])?|H0|FC)(?![\p{L}\d])|\(H\)/gu

const REGLES: readonly { regle: string; motif: RegExp }[] = [
  { regle: 'mot « porteur »', motif: /\bporteur\b/giu },
  // « l'agent », « un agent d'IA » ; pas les agents publics des titres de lois (« agents des missions officielles »)
  { regle: 'mot « agent »', motif: /(?:\b(?:l['’]|un |d['’]un |cet |notre |par l['’])agent\b|\bagents? d['’](?:IA|intelligence))/giu },
  { regle: 'mot « jalon »', motif: /\bjalons?\b/giu },
  { regle: 'mot « cadrage »', motif: /\bcadrage\b/giu },
  { regle: '« décision du porteur » ou datée', motif: /\bdécision du (?:porteur|\d{1,2}[/ ])/giu },
  { regle: 'ancien code', motif: ANCIENS_CODES },
]

const ENTITES: Record<string, string> = { '&nbsp;': '\u00a0', '&#160;': '\u00a0', '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&#x27;': "'" }

/** Texte lisible d'une page : titre, description, corps sans scripts ni styles ; espaces normalisés. */
export function texteVisible(html: string): string {
  const titre = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(html)?.[1] ?? ''
  const description = /<meta name="description" content="([^"]*)"/i.exec(html)?.[1] ?? ''
  const corps = (/<body[^>]*>([\s\S]*)<\/body>/i.exec(html)?.[1] ?? html)
    .replace(/<(script|style|noscript|template|pre|code)\b[^>]*>[\s\S]*?<\/\1>/gi, ' ') // <pre>, <code> : code, adresses, motifs, cités tels quels
    // Paroles citées (extraits des débats) et textes du modèle ou de la relecture (data-texte-cite) : leurs mots
    // (« premiers jalons », « porteur de », « ce cadrage ») ne parlent pas de la fabrication du site
    .replace(/<blockquote\b[^>]*>[\s\S]*?<\/blockquote>/gi, ' ')
    .replace(/<p\b[^>]*\bdata-texte-cite\b[^>]*>[\s\S]*?<\/p>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
  return [titre, description, corps].join(' ')
    .replace(/&(?:nbsp|#160|amp|lt|gt|quot|#39|#x27);/g, e => ENTITES[e] ?? e)
    .replace(/[ \t\r\n]+/g, ' ') // espaces insécables gardés (contrôle typographique)
    .trim()
}

/** Écarts trouvés dans le texte d'une page, avec 40 caractères de contexte. */
export function ecartsCuisine(texte: string, chemin = ''): Ecart[] {
  if (PAGES_EXEMPTEES.includes(chemin)) return []
  const ecarts: Ecart[] = []
  for (const { regle, motif } of REGLES) {
    for (const m of texte.matchAll(motif)) {
      const i = m.index ?? 0
      ecarts.push({ regle, extrait: texte.slice(Math.max(0, i - 40), i + m[0].length + 40) })
    }
  }
  return ecarts
}

/** Typographie (demande du porteur du 22/11/2026) : guillemets français sans espace insécable à l'intérieur. */
export function ecartsTypo(texte: string): Ecart[] {
  const ecarts: Ecart[] = []
  for (const m of texte.matchAll(/«(?!\u00a0)|(?<!\u00a0)»/g)) {
    const i = m.index ?? 0
    ecarts.push({ regle: 'guillemet sans espace insécable', extrait: texte.slice(Math.max(0, i - 30), i + 30).replace(/\u00a0/g, '⍽') })
  }
  return ecarts
}

/** Fil d'Ariane présent (toute page sauf l'accueil), avec un lien vers l'accueil. */
export const aUnFilAriane = (html: string) =>
  /<nav class="fil-ariane" aria-label="Fil d(?:'|&#39;|&#x27;)Ariane"[^>]*><a [^>]*href="\/"/.test(html)
