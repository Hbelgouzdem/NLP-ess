/** Assistant documentaire et recherche de passages citables. */
import { ArrowUpRight, Search, Send, Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, json } from '../api/client'
import { Badge, Button, Empty, ErrorBox, Heading, Loading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { useLocale } from '../lib/locale'
import type { Doc, SearchResult } from '../types/contracts'

/** Recherche les fragments et présente les extraits vérifiés avec leurs liens. */
export function Assistant(){
  const {t}=useLocale()
  const [params]=useSearchParams()
  const docs=useQuery<Doc[]>('/documents?limit=100')
  const [mode,setMode]=useState('ask')
  const [query,setQuery]=useState(params.get('q')??'')
  const [doc,setDoc]=useState('')
  const [collection,setCollection]=useState('')
  const [semantic,setSemantic]=useState(true)
  const [result,setResult]=useState<SearchResult>()
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  async function run(event:FormEvent){
    event.preventDefault();setBusy(true);setError('');setResult(undefined)
    try{setResult(await api<SearchResult>('/'+mode,json({query,document_id:doc||null,collection:collection||null,semantic,limit:8})))}
    catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
  }
  const hits=result?.citations?.length?result.citations:result?.hits??[]
  return <><Heading title={t('Assistant documentaire','Document assistant')} description={t('Interrogez vos pièces avec des citations qui ouvrent la page source.','Query your files with citations that open the source page.')}/>
    <Panel title={t('Recherche dans vos documents','Search your documents')} actions={<Sparkles size={19} className="violet-text"/>}>
      <div className="tabs"><Button variant={mode==='ask'?'secondary':'ghost'} onClick={()=>{setMode('ask');setResult(undefined)}}><Sparkles size={15}/>{t('Question','Ask')}</Button>
        <Button variant={mode==='search'?'secondary':'ghost'} onClick={()=>{setMode('search');setResult(undefined)}}><Search size={15}/>{t('Recherche','Search')}</Button></div>
      <form className="stack" onSubmit={run}>
        <label>{mode==='ask'?t('Votre question','Your question'):t('Termes à rechercher','Search terms')}<textarea dir="auto" rows={3} value={query} maxLength={1000} onChange={e=>setQuery(e.target.value)} placeholder={t('Quel est le montant total de cette facture ?','What is the total amount on this invoice?')}/></label>
        <div className="filters"><select aria-label={t('Périmètre documentaire','Document scope')} value={doc} onChange={e=>setDoc(e.target.value)}><option value="">{t('Tous les documents autorisés','All authorized documents')}</option>{docs.data?.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select>
          <input aria-label={t('Collection','Collection')} placeholder={t('Collection (facultative)','Collection (optional)')} value={collection} onChange={e=>setCollection(e.target.value)}/>
          <label className="check"><input type="checkbox" checked={semantic} onChange={e=>setSemantic(e.target.checked)}/>{t('Recherche sémantique','Semantic search')}</label></div>
        <div><Button variant="primary" type="submit" disabled={busy||query.trim().length<2}><Send size={16}/>{t('Interroger','Submit')}</Button></div>
      </form>
    </Panel>
    <ErrorBox message={error||docs.error}/>{busy&&<Loading/>}
    {result&&<Panel title={result.status==='grounded'?t('Réponse sourcée','Grounded answer'):t('Passages trouvés','Retrieved passages')} actions={<Badge value={result.mode}/>}>
      {result.status==='unsupported'&&<p className="muted">{t('Les passages retrouvés ne suffisent pas pour répondre.','Retrieved passages do not support an answer.')}</p>}
      {result.status==='excerpts'&&<p className="muted">{t('Voici les extraits les plus proches. Aucune réponse sourcée n’a été vérifiée.','These are the closest excerpts. No grounded answer was verified.')}</p>}
      {result.answer&&<p className="grounded" dir="auto">{result.answer}</p>}
      {hits.map((hit,index)=><article className="hit" key={hit.document_id+':'+hit.offset+':'+index}><Link className="text-link" to={'/review/'+hit.document_id+'?page='+hit.page}>{hit.name} · p. {hit.page}<ArrowUpRight size={15}/></Link><p dir="auto">{hit.excerpt}</p></article>)}
      {!hits.length&&<Empty title={t('Aucun passage trouvé','No passages found')}/>}
    </Panel>}
  </>
}
