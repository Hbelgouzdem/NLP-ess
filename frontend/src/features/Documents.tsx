/** Import en lot, liste filtrée et opérations documentaires. */
import { FileText, FolderOpen, Search, Upload, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, download } from '../api/client'
import { Badge, Button, Empty, ErrorBox, Heading, Loading, Modal, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, label, useLocale } from '../lib/locale'
import type { Batch, Doc, User } from '../types/contracts'

export const kinds = ['invoice','receipt','contract','cv','form','administrative','unknown']

/** Dialogue accessible pour l'import de fichiers indépendants. */
export function UploadModal({open, close, done}: {open:boolean;close:()=>void;done:()=>void}) {
  const {t} = useLocale()
  const [files, add] = useState<File[]>([])
  const [mode,setMode] = useState('quick')
  const [collection,setCollection] = useState('')
  const [synthetic,setSynthetic] = useState(false)
  const [drag,setDrag] = useState(false)
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [batch,setBatch] = useState<Batch>()
  function reset() {if(busy)return; add([]);setError('');setBatch(undefined);close()}
  async function send(event:FormEvent) {
    event.preventDefault();setBusy(true);setError('')
    const body = new FormData()
    files.forEach(file => body.append('files',file))
    body.append('mode',mode);body.append('collection',collection);body.append('synthetic',String(synthetic))
    try { const result = await api<Batch>('/batches',{method:'POST',body});setBatch(result);done() }
    catch(reason){setError((reason as Error).message)}
    finally{setBusy(false)}
  }
  return <Modal open={open} close={reset} title={t('Importer des documents','Upload documents')} description={t('Ajoutez un fichier ou composez un lot.','Add one file or create a batch.')}>
    <ErrorBox message={error}/>
    {batch?<><div className="result"><strong>{batch.documents.length} {t('accepté(s)','accepted')} · {batch.errors.length} {t('refusé(s)','rejected')}</strong>
      {Boolean(batch.dispatch_pending)&&<p>{t('Distribution en attente du service de file.','Waiting for the broker to dispatch jobs.')}</p>}
      {batch.errors.map((item,index)=><ErrorBox key={index} message={item.name+' · '+item.error}/>)}</div><Link to="/batches" onClick={reset} className="button button-primary">{t('Suivre mes lots','View batch progress')}</Link></>:
    <form className="stack" onSubmit={send}>
      <label className={'dropzone '+(drag?'drag':'')} onDragOver={event=>{event.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)}
        onDrop={event=>{event.preventDefault();setDrag(false);add([...files,...event.dataTransfer.files].slice(0,50))}}>
        <Upload size={23}/><strong>{t('Déposez vos fichiers ou parcourez','Drop files or browse')}</strong><span>PDF, JPEG, PNG, TIFF</span>
        <input className="visually-hidden" type="file" multiple accept=".pdf,.jpg,.jpeg,.png,.tif,.tiff" onChange={event=>{add([...files,...(event.target.files??[])].slice(0,50));event.target.value=''}}/>
      </label>
      {files.map((file,index)=><div className="line" key={index}><span className="truncate">{file.name}</span><Button aria-label={t('Retirer','Remove')+' '+file.name} variant="ghost" onClick={()=>add(files.filter((_,i)=>i!==index))}><X size={15}/></Button></div>)}
      <label>{t('Mode','Mode')}<select value={mode} onChange={event=>setMode(event.target.value)}><option value="quick">{t('Rapide · règles locales','Quick · local rules')}</option><option value="full">{t('Complet · Ollama et embeddings','Full · Ollama and embeddings')}</option></select></label>
      <label>{t('Collection','Collection')}<input maxLength={100} value={collection} onChange={event=>setCollection(event.target.value)} placeholder={t('Facultative','Optional')}/></label>
      <label className="check"><input type="checkbox" checked={synthetic} onChange={event=>setSynthetic(event.target.checked)}/>{t('Données synthétiques','Synthetic data')}</label>
      <Button variant="primary" type="submit" disabled={!files.length||busy}><Upload size={16}/>{busy?t('Téléversement…','Uploading…'):t('Importer','Upload')}{files.length ? ' ('+files.length+')':''}</Button>
    </form>}
  </Modal>
}

/** Liste paginée des pièces et actions groupées sur la sélection. */
export function Documents({user,upload,revision=0,reviewOnly=false}: {user:User;upload:()=>void;revision?:number;reviewOnly?:boolean}) {
  const {t,lang} = useLocale()
  const [name,q] = useState('')
  const [kind,setKind] = useState('')
  const [status,setStatus] = useState(reviewOnly?'review':'')
  const [collection,setCollection] = useState('')
  const [offset,setOffset] = useState(0)
  const [selected,select] = useState<string[]>([])
  const [error,setError] = useState('')
  const [busy,setBusy] = useState(false)
  const query = new URLSearchParams({q:name,kind,status,collection,offset:String(offset),limit:'25',revision:String(revision)})
  const list = useQuery<Doc[]>('/documents?'+query,6000)
  const rows = list.data ?? []
  async function bulk(action:string) {
    setBusy(true);setError('')
    const results = await Promise.allSettled(rows.filter(doc=>selected.includes(doc.id)&&
      (action==='csv'||(action==='cancel'?doc.status==='queued':['failed','cancelled'].includes(doc.status)))).map(doc=>action==='csv'
      ? download('/documents/'+doc.id+'/export/csv',doc.name+'.csv')
      : api('/documents/'+doc.id+'/jobs/'+action,{method:'POST'})))
    const problems = results.flatMap(item=>item.status==='rejected'?[String(item.reason)]:[])
    setError(problems.join(' · '));setBusy(false);list.refresh()
  }
  return <>
    <Heading title={reviewOnly?t('File de revue IA','AI review queue'):t('Documents','Documents')} description={reviewOnly?t('Ouvrez une pièce pour vérifier les preuves et les champs extraits.','Open a document to verify evidence and extracted fields.'):t('Filtrez, consultez et exportez vos pièces.','Filter, inspect and export your documents.')}
      actions={user.role!=='reviewer'&&<Button variant="primary" onClick={upload}><Upload size={16}/>{t('Importer','Upload')}</Button>}/>
    <ErrorBox message={error||list.error}/>
    <Panel className="table-panel">
      <div className="filters"><label className="input-icon"><Search size={16}/><input aria-label={t('Nom du document','Document name')} placeholder={t('Rechercher un document…','Find a document…')} value={name} onChange={e=>{q(e.target.value);setOffset(0)}}/></label>
        <select aria-label={t('Type','Type')} value={kind} onChange={e=>{setKind(e.target.value);setOffset(0)}}><option value="">{t('Tous les types','All types')}</option>{kinds.map(item=><option key={item} value={item}>{label(item,t)}</option>)}</select>
        <select aria-label={t('Statut','Status')} value={status} onChange={e=>{setStatus(e.target.value);setOffset(0)}}><option value="">{t('Tous les statuts','All statuses')}</option>{['review','correction','approved','rejected','processing','queued','failed','cancelled'].map(item=><option key={item} value={item}>{label(item,t)}</option>)}</select>
        <label className="input-icon"><FolderOpen size={15}/><input aria-label={t('Collection','Collection')} placeholder={t('Collection','Collection')} value={collection} onChange={e=>{setCollection(e.target.value);setOffset(0)}}/></label></div>
      {selected.length>0&&<div className="filters bulk"><span>{selected.length} {t('sélectionné(s)','selected')}</span><Button disabled={busy} onClick={()=>void bulk('csv')}>CSV</Button>
        {user.role!=='reviewer'&&<><Button disabled={busy||!rows.some(doc=>selected.includes(doc.id)&&doc.status==='queued')} onClick={()=>void bulk('cancel')}>{t('Annuler','Cancel')}</Button><Button disabled={busy||!rows.some(doc=>selected.includes(doc.id)&&['failed','cancelled'].includes(doc.status))} onClick={()=>void bulk('retry')}>{t('Relancer','Retry')}</Button></>}</div>}
      {list.loading&&!list.data?<Loading/>:!rows.length?<Empty title={t('Aucun document correspondant','No matching documents')}/>:<div className="table-wrap"><table><thead><tr><th><input aria-label={t('Sélectionner la page','Select page')} type="checkbox" checked={rows.length>0&&rows.every(row=>selected.includes(row.id))} onChange={e=>select(e.target.checked?rows.map(row=>row.id):[])}/></th><th>{t('Document','Document')}</th><th>{t('Type','Type')}</th><th>{t('Statut','Status')}</th><th>{t('Collection','Collection')}</th><th>{t('Date','Date')}</th></tr></thead><tbody>
        {rows.map(doc=><tr key={doc.id}><td><input type="checkbox" aria-label={doc.name} checked={selected.includes(doc.id)} onChange={e=>select(e.target.checked?[...selected,doc.id]:selected.filter(id=>id!==doc.id))}/></td><td><Link to={'/review/'+doc.id} className="doc-link"><FileText size={18}/><span>{doc.name}{doc.synthetic&&<small>{t('Synthétique','Synthetic')}</small>}{doc.archived&&<small>{t('Archivé','Archived')}</small>}</span></Link></td><td>{label(doc.kind,t)}</td><td><Badge value={doc.status}/></td><td>{doc.collection||'—'}</td><td>{dateText(doc.created_at,lang)}</td></tr>)}
      </tbody></table></div>}
      <div className="pagination"><Button disabled={!offset} onClick={()=>{setOffset(offset-25);select([])}}>{t('Précédent','Previous')}</Button><span>{Math.floor(offset/25)+1}</span><Button disabled={rows.length<25} onClick={()=>{setOffset(offset+25);select([])}}>{t('Suivant','Next')}</Button></div>
    </Panel>
  </>
}

/** Affiche la progression par fichier et les erreurs d'un lot. */
export function Batches({user,upload,revision}: {user:User;upload:()=>void;revision:number}) {
  const {t,lang} = useLocale()
  const [offset,setOffset]=useState(0)
  const query=useQuery<Batch[]>('/batches?offset='+offset+'&revision='+revision,5000)
  return <><Heading title={t('Lots','Batches')} description={t('Suivez chaque fichier importé et identifiez les refus.','Monitor each uploaded file and see rejections.')} actions={user.role!=='reviewer'&&<Button variant="primary" onClick={upload}><Upload size={16}/>{t('Importer un lot','Upload batch')}</Button>}/>
    <ErrorBox message={query.error}/>{query.loading&&!query.data&&<Loading/>}
    {!query.loading&&!query.data?.length&&<Panel><Empty title={t('Aucun lot','No batches')}/></Panel>}
    <div className="stack">{query.data?.map(batch=>{
      const count=batch.documents.length+batch.errors.length
      const complete=batch.errors.length+batch.documents.filter(doc=>!['queued','processing'].includes(doc.status)).length
      return <Panel key={batch.id} title={t('Lot ','Batch ')+batch.id.slice(0,8)} subtitle={dateText(batch.created_at,lang)} actions={<span className="muted">{complete} / {count}</span>}>
        <progress max={count||1} value={complete} aria-label={t('Progression du lot','Batch progress')}/>
        {batch.documents.map(doc=><Link className="line document-line" key={doc.id} to={'/review/'+doc.id}><span>{doc.name}</span><Badge value={doc.status}/></Link>)}
        {batch.errors.map((item,index)=><ErrorBox key={index} message={item.name+' · '+item.error}/>)}
      </Panel>
    })}</div>
    {(offset>0||(query.data?.length??0)>=50)&&<div className="pagination"><Button disabled={!offset} onClick={()=>setOffset(offset-50)}>{t('Précédent','Previous')}</Button><Button disabled={(query.data?.length??0)<50} onClick={()=>setOffset(offset+50)}>{t('Suivant','Next')}</Button></div>}
  </>
}
