// Fil Atom : voir shared/utils/fil.ts. API indisponible : 503, jamais un fil vide qui serait gardé en cache.
import { texteFil, type EvenementFil } from '#shared/utils/fil'

export default defineEventHandler(async (event) => {
  const r = await $fetch<{ mise_a_jour: string | null; evenements: EvenementFil[] }>('/api/evenements').catch(() => {
    throw createError({ statusCode: 503, statusMessage: 'Fil momentanement indisponible' })
  })
  setHeader(event, 'Content-Type', 'application/atom+xml; charset=utf-8')
  return texteFil(urlSite(event), r.evenements, r.mise_a_jour)
})
