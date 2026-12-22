// Image d'aperçu (Open Graph, 1200 × 630) d'une page d'indicateur : le chiffre clé de la page, sa date et la mention
// « non officiel ». SVG dessiné ici, rendu en PNG par resvg (WebAssembly, sans programme natif sur le VPS).
import { Resvg, initWasm } from '@resvg/resvg-wasm'
import type { ChiffreCle } from '#shared/utils/chiffresCles'

const echapper = (t: string) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
/** Coupe aux espaces ordinaires (jamais aux insécables), `max` caractères par ligne. */
export function lignesTexte(texte: string, max: number): string[] {
  const res: string[] = ['']
  for (const mot of texte.split(' ')) {
    const essai = `${res.at(-1)} ${mot}`.trim()
    if (essai.length <= max || !res.at(-1)) res[res.length - 1] = essai
    else res.push(mot)
  }
  return res
}

export function svgApercu(c: ChiffreCle, date: string): string {
  const legende = lignesTexte(guillemets(c.legende), 52)
  const texte = (x: number, y: number, taille: number, couleur: string, t: string, gras = false) =>
    `<text x="${x}" y="${y}" font-size="${taille}" fill="${couleur}"${gras ? ' font-weight="700"' : ''}>${echapper(t)}</text>`
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" font-family="Noto Sans">
<rect width="1200" height="630" fill="#ffffff"/>
<rect width="1200" height="64" fill="#fff4dc"/><rect y="64" width="1200" height="6" fill="#1f3a93"/>
${texte(56, 40, 22, '#8a5a00', "Site citoyen non officiel, sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel")}
${texte(56, 268, 150, '#1f3a93', c.grand, true)}
${legende.map((l, i) => texte(56, 350 + 54 * i, 40, '#1e1e28', l)).join('\n')}
${texte(56, 578, 28, '#1f3a93', 'Veille démocratique', true)}
${texte(360, 578, 24, '#555a66', `veille-democratique.fr · calcul du ${date}`)}
</svg>`
}

let pret: Promise<Uint8Array[]> | null = null
async function charger(): Promise<Uint8Array[]> {
  const octets = async (base: string, nom: string) => {
    const b = await useStorage(`assets:${base}`).getItemRaw(nom)
    if (!b) throw new Error(`fichier absent : ${nom}`)
    return new Uint8Array(b as ArrayBuffer)
  }
  await initWasm(await octets('resvg', 'index_bg.wasm'))
  return Promise.all(['NotoSans-Regular.ttf', 'NotoSans-Bold.ttf'].map(n => octets('server', `polices:${n}`)))
}
export async function pngApercu(svg: string): Promise<Buffer> {
  pret ??= charger()
  const image = new Resvg(svg, { font: { fontBuffers: await pret, defaultFontFamily: 'Noto Sans' } })
  try { const rendu = image.render(); try { return Buffer.from(rendu.asPng()) } finally { rendu.free() } } finally { image.free() }
}
