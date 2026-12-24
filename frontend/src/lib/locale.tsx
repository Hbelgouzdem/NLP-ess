/** Traductions des actions et du vocabulaire métier. */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
type Translate = (french: string, english: string) => string
const Locale = createContext({t: ((fr) => fr) as Translate, lang: 'fr', toggle: () => {}})

/** Fournit la langue française par défaut et mémorise le choix. */
export function LocaleProvider({children}: {children: ReactNode}) {
  const [lang, change] = useState(localStorage.getItem('docuflow-lang') === 'en' ? 'en' : 'fr')
  useEffect(() => { document.documentElement.lang = lang; localStorage.setItem('docuflow-lang', lang) }, [lang])
  return <Locale.Provider value={{lang, t: (fr, en) => lang === 'fr' ? fr : en, toggle: () => change(lang === 'fr' ? 'en' : 'fr')}}>{children}</Locale.Provider>
}

/** Accède à la traduction active. */
export const useLocale = () => useContext(Locale)

const labels: Record<string, [string, string]> = {
  invoice: ['Facture','Invoice'], receipt: ['Ticket','Receipt'], contract: ['Contrat','Contract'], cv: ['CV','Résumé'],
  form: ['Formulaire','Form'], administrative: ['Administratif','Administrative'], unknown: ['Non classé','Unclassified'],
  queued: ['En attente','Queued'], processing: ['En traitement','Processing'], review: ['À réviser','In review'],
  correction: ['Correction demandée','Correction requested'], approved: ['Approuvé','Approved'], rejected: ['Rejeté','Rejected'],
  failed: ['Échec','Failed'], cancelled: ['Annulé','Cancelled'], completed: ['Terminé','Completed'], running: ['En cours','Running'],
  waiting: ['En attente','Waiting'], supported: ['Vérifié','Supported'], weak: ['Preuve faible','Weak evidence'],
  partial: ['Partiel','Partial'], unsupported: ['Sans preuve','Unsupported'], lexical: ['Lexical','Lexical'], semantic: ['Sémantique','Semantic'],
  hybrid: ['Hybride','Hybrid'], invoice_number: ['N° de facture','Invoice number'], supplier: ['Fournisseur','Supplier'],
  customer: ['Client','Customer'], date: ['Date','Date'], due_date: ['Échéance','Due date'], subtotal: ['Sous-total','Subtotal'],
  tax: ['Taxe','Tax'], total: ['Total','Total'], currency: ['Devise','Currency'], items: ['Articles','Items'], merchant: ['Commerçant','Merchant'],
  time: ['Heure','Time'], payment_method: ['Paiement','Payment method'], parties: ['Parties','Parties'], start_date: ['Date de début','Start date'],
  end_date: ['Date de fin','End date'], renewal: ['Renouvellement','Renewal'], obligations: ['Obligations','Obligations'], name: ['Nom','Name'],
  email: ['E-mail','Email'], phone: ['Téléphone','Phone'], education: ['Formation','Education'], skills: ['Compétences','Skills'],
  experience: ['Expérience','Experience'], requester: ['Demandeur','Requester'], reference: ['Référence','Reference'], service: ['Service','Service'],
  labels: ['Champs libres','Free fields'],
}

/** Formate un identifiant métier pour l'interface. */
export function label(key: string, t: Translate) {
  return labels[key] ? t(...labels[key]) : key.replaceAll('_', ' ')
}

/** Affiche une date avec la langue active. */
export function dateText(value: string, lang: string) {
  const date = new Date(value)
  return new Intl.DateTimeFormat(lang, {dateStyle:'medium', timeStyle:'short'}).format(date)
}
