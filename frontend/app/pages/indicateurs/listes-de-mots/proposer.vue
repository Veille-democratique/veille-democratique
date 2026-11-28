<script setup lang="ts">
// Formulaire « Proposer un mot » (décision du porteur du 28/11/2026) : une proposition pour la liste d'attente
// (définitions du jalon 3, § 8). Envoyée à POST /api/listes/propositions ; jamais publiée telle quelle, le porteur
// seul inscrit un mot au registre. Aucune donnée personnelle demandée. Le champ « site » est un piège à robots :
// caché aux humains et aux lecteurs d'écran, il fait ignorer l'envoi s'il est rempli.
import { nomGroupeRegistre } from '~/utils/listes'

const { data, error } = await useFetch<{ listes: string[]; ouvert: boolean }>('/api/listes/propositions/listes', { key: 'listes-proposables' })
exigerDonnees(error)
// Listes par fonction d'abord, puis familles, chacune dans l'ordre alphabétique de son nom
const options = computed(() => (data.value?.listes ?? [])
  .map(l => ({ valeur: l, nom: nomGroupeRegistre(l), famille: l.startsWith('famille ') }))
  .sort((a, b) => Number(a.famille) - Number(b.famille) || a.nom.localeCompare(b.nom, 'fr')))

const expression = ref('')
const liste = ref('')
const motif = ref('')
const site = ref('')
const etat = ref<'saisie' | 'envoi' | 'recue' | 'erreur'>('saisie')
const message = ref('')

async function envoyer() {
  etat.value = 'envoi'
  try {
    await $fetch('/api/listes/propositions', {
      method: 'POST',
      body: { expression: expression.value, liste: liste.value, motif: motif.value, site: site.value },
    })
    etat.value = 'recue'
  } catch (e: unknown) {
    const r = (e as { data?: { detail?: unknown }; statusCode?: number })
    message.value = typeof r.data?.detail === 'string'
      ? r.data.detail
      : "L'envoi n'a pas abouti. Vérifiez les champs, puis réessayez."
    etat.value = 'erreur'
  }
}
function autre() {
  expression.value = ''; motif.value = ''; etat.value = 'saisie'
}

useSeoMeta({
  title: 'Proposer un mot',
  description: "Proposer un mot ou une expression pour les listes de mots comptées dans les débats de l'Assemblée nationale et du Sénat : liste d'attente, règle d'entrée et traitement des propositions.",
})
</script>

<template>
  <div>
    <FilAriane>
      <NuxtLink to="/indicateurs/listes-de-mots/registre">Registre</NuxtLink> ›
      <span aria-current="page">Proposer un mot</span>
    </FilAriane>
    <h1>Proposer un mot</h1>
    <p class="chapo">Vous avez entendu ou lu un mot, ou une expression, qui pourrait rejoindre l'une des listes comptées
      dans les débats&nbsp;? Proposez-le ici.</p>

    <h2>Ce que devient une proposition</h2>
    <ul class="etapes">
      <li>Elle n'est <strong>jamais publiée telle quelle</strong>. Elle est lue, puis le mot est inscrit au
        <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink>, ou non. Aucune réponse n'est envoyée,
        puisqu'aucune adresse n'est demandée.</li>
      <li>Un mot <strong>jamais employé</strong> en séance entre dans la <strong>liste d'attente</strong>, avec la liste
        visée. Il passe dans cette liste à son premier emploi, à la date de cette séance&nbsp;: son passé valant
        zéro, il est alors compté comme les autres, depuis 2017.</li>
      <li>Un mot <strong>déjà employé</strong> peut être inscrit directement dans une liste&nbsp;; ses emplois
        passés sont alors donnés comme rétrospective.</li>
    </ul>

    <p v-if="data && !data.ouvert && etat !== 'recue'" class="avertissement" role="note"><strong>Formulaire fermé pour
      l'instant.</strong> Cent propositions attendent d'être lues&nbsp;; il se rouvrira quand elles l'auront été.</p>
    <form v-else-if="etat !== 'recue'" class="carte formulaire" @submit.prevent="envoyer">
      <p>
        <label for="p-expression">Mot ou expression</label>
        <input id="p-expression" v-model="expression" type="text" required minlength="2" maxlength="80"
          autocomplete="off" spellcheck="true">
      </p>
      <p>
        <label for="p-liste">Liste visée</label>
        <select id="p-liste" v-model="liste" required>
          <option value="" disabled>Choisir une liste</option>
          <option v-for="o in options" :key="o.valeur" :value="o.valeur">{{ o.nom }}</option>
        </select>
        <span class="aide">Les listes sont décrites sur la page <NuxtLink to="/debats">Débats</NuxtLink>.</span>
      </p>
      <p>
        <label for="p-motif">Pourquoi ce mot&nbsp;? <span class="aide">(facultatif)</span></label>
        <textarea id="p-motif" v-model="motif" rows="4" maxlength="500" aria-describedby="p-motif-aide" />
        <span id="p-motif-aide" class="aide">500 caractères au plus, sans lien&nbsp;: où vous l'avez rencontré, ce
          qu'il désigne. N'y écrivez aucune donnée personnelle.</span>
      </p>
      <p class="piege" aria-hidden="true">
        <label for="p-site">Ne pas remplir</label>
        <input id="p-site" v-model="site" type="text" tabindex="-1" autocomplete="off">
      </p>
      <p v-if="etat === 'erreur'" class="avertissement" role="alert">{{ message }}</p>
      <p><button type="submit" :disabled="etat === 'envoi'">{{ etat === 'envoi' ? 'Envoi…' : 'Envoyer la proposition' }}</button></p>
      <p class="source">Cinq propositions par jour au plus. Aucune donnée personnelle n'est demandée ni gardée&nbsp;:
        voir <NuxtLink to="/donnees-personnelles#propositions">données personnelles</NuxtLink>.</p>
    </form>
    <div v-else class="carte" role="status">
      <p><strong>Proposition reçue.</strong> Merci. Si le mot est inscrit, il paraîtra dans le
        <NuxtLink to="/indicateurs/listes-de-mots/registre">registre</NuxtLink>, avec sa date d'inscription.</p>
      <p><button type="button" @click="autre">Proposer un autre mot</button></p>
    </div>
  </div>
</template>

<style scoped>
.etapes { max-width: 50rem; }
.etapes li { margin: .4rem 0; }
.formulaire { max-width: 40rem; margin: 1.5rem 0; }
.formulaire label { display: block; font-weight: 600; margin-bottom: .25rem; }
.formulaire input, .formulaire select, .formulaire textarea {
  width: 100%; box-sizing: border-box; font: inherit; color: var(--encre); background: var(--fond);
  border: 1px solid var(--bordure); border-radius: .4rem; padding: .45rem .6rem;
}
.formulaire input:focus-visible, .formulaire select:focus-visible, .formulaire textarea:focus-visible {
  outline: 2px solid var(--accent); outline-offset: 1px;
}
.aide { display: block; color: var(--encre-douce); font-size: .9rem; font-weight: normal; margin-top: .2rem; }
label .aide { display: inline; }
button {
  font: inherit; color: var(--fond); background: var(--accent); border: 1px solid var(--accent);
  border-radius: .4rem; padding: .45rem 1rem; cursor: pointer;
}
button:disabled { opacity: .6; cursor: wait; }
.piege { position: absolute; left: -10000px; width: 1px; height: 1px; overflow: hidden; }
</style>
