// Thème clair / sombre : choix du visiteur (enregistré dans le navigateur) ou réglage du système.
export type Theme = 'clair' | 'sombre'

export function useTheme() {
  // Inconnu côté serveur : le thème réel n'est lu qu'après le montage dans le navigateur.
  const theme = useState<Theme | null>('theme', () => null)

  function lire(): Theme {
    const choisi = document.documentElement.dataset.theme
    if (choisi === 'clair' || choisi === 'sombre') return choisi
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'sombre' : 'clair'
  }

  function basculer() {
    const suivant: Theme = (theme.value ?? lire()) === 'sombre' ? 'clair' : 'sombre'
    document.documentElement.dataset.theme = suivant
    try { localStorage.setItem('theme', suivant) } catch { /* stockage refusé : choix valable pour la page */ }
    theme.value = suivant
  }

  onMounted(() => {
    theme.value = lire()
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const suivreSysteme = () => { theme.value = lire() }
    media.addEventListener('change', suivreSysteme)
    onBeforeUnmount(() => media.removeEventListener('change', suivreSysteme))
  })

  return { theme, basculer }
}

// Styles communs des graphiques ECharts, lus dans les jetons CSS du thème courant (charte § 3 et § 5).
export function useStyleGraphique() {
  const { theme } = useTheme()
  const style = computed(() => {
    void theme.value // recalcul à chaque changement de thème
    const v = (nom: string, defaut: string) =>
      import.meta.client ? getComputedStyle(document.documentElement).getPropertyValue(nom).trim() || defaut : defaut
    const encre = v('--encre', '#1e1e28'), douce = v('--encre-douce', '#555a66')
    const bordure = v('--bordure', '#d8dbe2'), fond = v('--fond', '#ffffff')
    const axe = { axisLabel: { color: douce }, axisLine: { lineStyle: { color: bordure } }, splitLine: { lineStyle: { color: bordure } } }
    return {
      fond,
      base: {
        textStyle: { color: encre, fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif' },
        legend: { top: 0, textStyle: { color: encre } },
        tooltip: { backgroundColor: fond, borderColor: bordure, textStyle: { color: encre } },
      },
      axe,
    }
  })
  return { theme, style }
}
