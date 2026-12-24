/** Composants d'interface accessibles et réutilisables. */
import * as Dialog from '@radix-ui/react-dialog'
import { AlertCircle, FileSearch, LoaderCircle, X } from 'lucide-react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { label, useLocale } from '../lib/locale'
import { cn } from '../lib/utils'

/** Bouton suivant les variantes visuelles du système. */
export function Button({className, variant='secondary', ...props}: ButtonHTMLAttributes<HTMLButtonElement> & {variant?: 'primary' | 'secondary' | 'ghost' | 'danger'}) {
  return <button className={cn('button', 'button-' + variant, className)} type="button" {...props}/>
}
/** En-tête du contenu de chaque écran. */
export function Heading({title, description, actions}: {title:string; description?:string; actions?:ReactNode}) {
  return <div className="page-heading"><div><h1>{title}</h1>{description && <p>{description}</p>}</div>{actions && <div className="actions">{actions}</div>}</div>
}
/** Carte, avec titre optionnel. */
export function Panel({title, subtitle, actions, children, className=''}: {title?:string; subtitle?:string; actions?:ReactNode; children:ReactNode;className?:string}) {
  return <section className={'panel ' + className}>{(title || actions) && <header className="panel-heading"><div>{title && <h2>{title}</h2>}{subtitle && <p>{subtitle}</p>}</div>{actions}</header>}{children}</section>
}
/** État vide avec action courte lorsque pertinente. */
export function Empty({title, detail, children}: {title:string; detail?:string; children?:ReactNode}) {
  return <div className="empty"><FileSearch size={24}/><strong>{title}</strong>{detail && <p>{detail}</p>}{children}</div>
}
/** Affiche les erreurs actionnables de l'API. */
export function ErrorBox({message}: {message?:string}) {
  return message ? <div className="error" role="alert"><AlertCircle size={16}/>{message}</div> : null
}
/** Indicateur de chargement annoncé aux lecteurs d'écran. */
export function Loading() {
  const {t} = useLocale()
  return <div className="loading" role="status"><LoaderCircle size={17}/>{t('Chargement…','Loading…')}</div>
}
/** Style et libellé d'un état métier. */
export function Badge({value}: {value:string}) {
  const {t} = useLocale()
  return <span className={'badge badge-' + value}><i/>{label(value,t)}</span>
}
/** Dialogue avec gestion du focus et de la fermeture clavier. */
export function Modal({title, description, open, close, children}: {title:string;description:string;open:boolean;close:()=>void;children:ReactNode}) {
  const {t} = useLocale()
  return <Dialog.Root open={open} onOpenChange={value => {if (!value) close()}}><Dialog.Portal>
    <Dialog.Overlay className="overlay"/><Dialog.Content className="modal">
      <Dialog.Title>{title}</Dialog.Title><Dialog.Description>{description}</Dialog.Description>
      <Dialog.Close asChild><Button variant="ghost" className="modal-close" aria-label={t('Fermer','Close')}><X size={18}/></Button></Dialog.Close>
      {children}
    </Dialog.Content>
  </Dialog.Portal></Dialog.Root>
}
