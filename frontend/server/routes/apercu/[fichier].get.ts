// /apercu/<clé>.png : image d'aperçu d'une page d'indicateur, avec son chiffre du jour (app.vue la déclare en og:image).
// Clés fixées d'avance (9 images au plus), gardées une heure en mémoire. En cas d'erreur, l'image commune du site.
import { FABRIQUES, LECTURES, chiffresCles, type IndicateurLu } from '#shared/utils/chiffresCles'

const UNE_HEURE = 3600_000
const images = new Map<string, { png: Buffer; fin: number }>()

export default defineEventHandler(async (event) => {
  const cle = getRouterParam(event, 'fichier')?.match(/^([a-z0-9-]+)\.png$/)?.[1]
  const f = FABRIQUES.find(x => x.apercu && x.cle === cle)
  if (!f) throw createError({ statusCode: 404, statusMessage: 'Not Found' })
  let image = images.get(f.cle)
  if (!image || image.fin < Date.now()) {
    try {
      const r = await $fetch<IndicateurLu>(`/api/indicateurs/${f.code}`, { query: { periode_type: LECTURES[f.code] } })
      const [c] = chiffresCles({ [f.code]: r }, [f.cle])
      if (!c) throw new Error('chiffre clé non calculable')
      const date = new Date(c.date).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Europe/Paris' })
      image = { png: await pngApercu(svgApercu(c, date.replace(/^1 /, '1er '))), fin: Date.now() + UNE_HEURE }
      images.set(f.cle, image)
    } catch (e) {
      console.error(`aperçu ${f.cle} :`, e)
      return sendRedirect(event, '/images/apercu-1200x630.png', 302)
    }
  }
  setHeader(event, 'Content-Type', 'image/png')
  setHeader(event, 'Cache-Control', 'public, max-age=3600')
  return image.png
})
