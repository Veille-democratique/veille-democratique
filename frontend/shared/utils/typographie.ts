// Guillemets français : espace insécable à l'intérieur, à l'affichage (demande du porteur du 22/11/2026).
// Remplace l'espace ordinaire éventuelle ; les textes stockés (sources, extraits cités) ne changent pas.
export const guillemets = (texte: string): string =>
  texte.replace(/«[ \t\n\u00a0]*/g, '«\u00a0').replace(/[ \t\n\u00a0]*»/g, '\u00a0»')
