// Liens vers d'autres sites : ouverts dans un nouvel onglet (relecture œil neuf du 22/11/2026).
// Un seul écouteur de clic pour tout le site, plutôt qu'un target="_blank" sur chacun des liens : il couvre aussi
// les liens écrits dans les textes et les composants. Ctrl, Maj, Cmd ou le clic du milieu gardent leur effet.
// Le signal « nouvel onglet » est donné par le style (main.css), pour les lecteurs d'écran compris (RGAA 13.2).
export default defineNuxtPlugin(() => {
  document.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
    const a = (e.target as Element | null)?.closest?.('a[href]') as HTMLAnchorElement | null
    if (!a || a.target || a.hasAttribute('download')) return
    const url = new URL(a.href, location.href)
    if (!/^https?:$/.test(url.protocol) || url.origin === location.origin) return
    e.preventDefault()
    window.open(url.href, '_blank', 'noopener')
  })
})
