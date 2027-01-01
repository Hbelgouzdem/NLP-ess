/** Studio de revue avec aperçu authentifié et preuves positionnées. */
import { ArrowLeft, Check, ChevronLeft, ChevronRight, Download, Layers, Minus, Plus, RefreshCw, Save, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { api, blob, download, json } from '../api/client'
import { Badge, Button, Empty, ErrorBox, Heading, Loading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, label, useLocale } from '../lib/locale'
import type { Audit, Box, Doc, Proof, User } from '../types/contracts'
import { kinds } from './Documents'

const multi = new Set(['items','parties','obligations','education','skills','experience','labels'])

/** Convertit la saisie selon le type du champ, avec absence explicite. */
export function parseFields(values:Record<string,string>) {
  return Object.fromEntries(Object.entries(values).map(([key,value])=>[key,!value.trim()?null:
    key==='items'||key==='labels'?JSON.parse(value):multi.has(key)?value.split('\n').map(line=>line.trim()).filter(Boolean):value.trim()]))
}
function editable(doc:Doc) {
  return Object.fromEntries(Object.entries(doc.fields).map(([key,value])=>[key,value===null?'':Array.isArray(value)&&key!=='items'?value.join('\n'):typeof value==='object'?JSON.stringify(value,null,2):String(value)]))
}
function styleBox([left,top,right,bottom]:Box) {
  return {left:left*100+'%',top:top*100+'%',width:(right-left)*100+'%',height:(bottom-top)*100+'%'}
}

/** Ouvre une pièce, ses preuves, ses versions et les actions de revue autorisées. */
export function ReviewStudio({user}:{user:User}) {
  const {id} = useParams()
  const [params] = useSearchParams()
  const {t,lang} = useLocale()
  const info=useQuery<Doc>(id?'/documents/'+id:null,5000)
  const history=useQuery<Audit[]>(id?'/documents/'+id+'/history':null,8000)
  const doc=info.data?.id===id?info.data:undefined
  const [page,setPage]=useState(1)
  const [zoom,setZoom]=useState(1)
  const [show,setShow]=useState(true)
  const [focus,setFocus]=useState<Proof>()
  const [image,setImage]=useState('')
  const [imageError,setImageError]=useState('')
  const [fields,setFields]=useState<Record<string,string>>({})
  const [note,setNote]=useState('')
  const [kind,setKind]=useState('')
  const [initialized,setInitialized]=useState('')
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [tab,setTab]=useState('fields')
  const pageCount=doc?.pages.length??0
  const stage=doc?.status
  useEffect(()=>{
    if(doc&&Object.keys(doc.fields).length&&initialized!==doc.id){setFields(editable(doc));setNote(doc.review_note);setKind(doc.kind);setInitialized(doc.id)}
  },[doc,initialized])
  useEffect(()=>{setPage(Math.max(1,Number(params.get('page'))||1));setFocus(undefined)},[id,params])
  useEffect(()=>{
    if(!id)return
    const controller=new AbortController()
    let url=''
    setImage('');setImageError('')
    blob('/documents/'+id+'/pages/'+page+'/preview',controller.signal).then(data=>{
      if(!controller.signal.aborted){url=URL.createObjectURL(data);setImage(url)}
    }).catch(reason=>{if(!controller.signal.aborted)setImageError((reason as Error).message)})
    return ()=>{controller.abort();if(url)URL.revokeObjectURL(url)}
  },[id,page,stage])
  async function mutate(action:string) {
    if(!doc)return
    setBusy(true);setError('');setNotice('')
    try {
      const updateFields=['save','approve','reject','request_correction'].includes(action)
      const result=await api<Doc>('/documents/'+id+'/review',json({action,kind,attempt:doc.attempt,note,
        ...(updateFields?{fields:parseFields(fields)}:{})}))
      info.setData(result);setFields(editable(result));setKind(result.kind);history.refresh()
      setNotice(t('Mise à jour enregistrée.','Update saved.'))
    }catch(reason){setError((reason as Error).message)}
    finally{setBusy(false)}
  }
  async function file(format:string){
    if(!doc)return
    try {await download('/documents/'+doc.id+(format==='original'?'/original':'/export/'+format),doc.name+(format==='original'?'':'.'+format))}
    catch(reason){setError((reason as Error).message)}
  }
  if(!doc)return <><ErrorBox message={info.error}/>{!info.error&&<Loading/>}</>
  const canEdit=user.role!=='operator'||user.id===doc.owner_id
  const canDecide=user.role!=='operator'
  const processed=['review','correction','approved','rejected'].includes(doc.status)
  const current=doc.pages.find(item=>item.number===page)
  const pageMax=Math.max(pageCount,page,1)
  return <>
    <Link to="/review" className="text-link"><ArrowLeft size={15}/>{t('File de revue','Review queue')}</Link>
    <Heading title={doc.name} description={label(doc.kind,t)+(doc.synthetic?' · '+t('Données synthétiques','Synthetic data'):'')}
      actions={<><Badge value={doc.status}/><Button onClick={()=>void file('original')}><Download size={15}/>{t('Original','Original')}</Button><Button disabled={!processed} onClick={()=>void file('csv')}>CSV</Button><Button disabled={!processed} onClick={()=>void file('json')}>JSON</Button><Button disabled={!processed} onClick={()=>void file('pdf')}>PDF</Button></>}/>
    <ErrorBox message={error||info.error}/>{notice&&<p className="success" role="status">{notice}</p>}
    {doc.errors.map((entry,index)=><ErrorBox key={index} message={entry.message}/>)}
    <div className="review-grid">
      <Panel className="preview-panel" title={t('Document source','Source document')} actions={<Button variant={show?'secondary':'ghost'} aria-pressed={show} aria-label={t('Afficher les zones OCR','Show OCR boxes')} onClick={()=>setShow(!show)}><Layers size={16}/>OCR</Button>}>
        <div className="viewer-tools">
          <Button onClick={()=>setPage(page-1)} disabled={page<=1} aria-label={t('Page précédente','Previous page')}><ChevronLeft size={16}/></Button>
          <span>{page} / {pageMax}</span><Button onClick={()=>setPage(page+1)} disabled={page>=pageMax} aria-label={t('Page suivante','Next page')}><ChevronRight size={16}/></Button>
          <span className="tool-divider"/><Button onClick={()=>setZoom(Math.max(.5,zoom-.25))} disabled={zoom<=.5} aria-label={t('Zoom arrière','Zoom out')}><Minus size={15}/></Button>
          <span>{Math.round(zoom*100)} %</span><Button onClick={()=>setZoom(Math.min(3,zoom+.25))} disabled={zoom>=3} aria-label={t('Zoom avant','Zoom in')}><Plus size={15}/></Button>
        </div>
        <div className="viewer" id="source-preview">
          {image?<div className="page-image" style={{width:(zoom*100)+'%'}}><img src={image} alt={t('Page source ','Source page ')+page}/>
            {show&&current?.blocks.map((box,index)=><span key={index} title={box.text} className="ocr-box" style={styleBox(box.box)}/>)}
            {focus?.page===page&&<span title={focus.excerpt} className="focus-box" style={styleBox(focus.box)}/>}
          </div>:imageError?<ErrorBox message={imageError}/>:<Loading/>}
        </div>
        {focus&&<div className="source-excerpt" dir="auto">{focus.excerpt}</div>}
      </Panel>
      <Panel className="review-fields" title={t('Champs et preuves','Fields and evidence')}>
        <div className="tabs" aria-label={t('Vues de revue','Review views')}>{[['fields',t('Champs','Fields')],['text',t('Texte OCR','OCR text')],['history',t('Historique','History')]].map(([key,value])=><Button key={key} variant={tab===key?'secondary':'ghost'} aria-pressed={tab===key} onClick={()=>setTab(key)}>{value}</Button>)}</div>
        {tab==='text'&&<><pre className="ocr-text" dir="auto">{current?.text||t('Aucun texte pour cette page.','No text on this page.')}</pre>{current&&<pre className="code-pre">{JSON.stringify(current.ocr,null,2)}</pre>}</>}
        {tab==='history'&&<><ErrorBox message={history.error}/>{history.data?.map(row=><details key={row.id}><summary>{row.event} · {dateText(row.created_at,lang)}</summary><pre className="code-pre">{JSON.stringify(row.detail,null,2)}</pre></details>)}<details><summary>{t('Fournisseurs et durées','Providers and timings')}</summary><pre className="code-pre">{JSON.stringify({providers:doc.providers,timings:doc.timings},null,2)}</pre></details></>}
        {tab==='fields'&&(!processed?<Empty title={t('Revue indisponible','Review unavailable')} detail={t('Le document doit avoir terminé son traitement.','Document processing must be complete.')}/>:<>
          {doc.flags.length>0&&<ul className="flags">{doc.flags.map((flag,index)=><li key={index}><strong>{flag.field?label(flag.field,t):flag.code}</strong><span>{flag.detail}</span></li>)}</ul>}
          {canEdit&&<div className="field-actions"><select aria-label={t('Type documentaire','Document type')} value={kind} onChange={event=>setKind(event.target.value)}>{kinds.map(item=><option key={item} value={item}>{label(item,t)}</option>)}</select>
            <Button disabled={busy||!kind||kind===doc.kind} onClick={()=>void mutate('reclassify')}>{t('Reclasser','Reclassify')}</Button>
            <Button disabled={busy} onClick={()=>void mutate('refresh')} aria-label={t('Relancer l’extraction','Refresh extraction')}><RefreshCw size={15}/></Button></div>}
          <div className="field-list">{Object.entries(fields).map(([key,value])=>{
            const evidence=doc.evidence[key]
            const sources=evidence?.references??[]
            return <div className="field" key={key}><div className="field-title"><label htmlFor={'field-'+key}>{label(key,t)}</label>{evidence&&<Badge value={evidence.support}/>}</div>
              {key==='currency'?<select id={'field-'+key} value={value} disabled={!canEdit||busy} onChange={event=>setFields({...fields,[key]:event.target.value})}><option value="">—</option>{['MAD','EUR','USD'].map(item=><option key={item}>{item}</option>)}</select>:
                multi.has(key)?<textarea id={'field-'+key} dir="auto" rows={2} value={value} disabled={!canEdit||busy} onChange={e=>setFields({...fields,[key]:e.target.value})}/>:
                <input id={'field-'+key} dir="auto" type={key==='date'||key.endsWith('_date')?'date':key==='time'?'time':'text'} step={key==='time'?1:undefined} value={value} disabled={!canEdit||busy} onChange={e=>setFields({...fields,[key]:e.target.value})}/>}
              {sources.map((proof,index)=><button className="evidence-link" key={index} onClick={()=>{
                setPage(proof.page);setFocus(proof)
                if(window.matchMedia('(max-width: 900px)').matches)document.getElementById('source-preview')?.scrollIntoView({block:'start'})
              }} title={proof.excerpt}><ScanMark/> {t('Source','Source')} · p. {proof.page}{proof.ocr_confidence!==null?' · OCR '+Math.round(proof.ocr_confidence*100)+' %':''}</button>)}</div>
          })}</div>
          <label>{t('Note de revue','Review note')}<textarea value={note} maxLength={2000} rows={2} disabled={!canEdit||busy} onChange={e=>setNote(e.target.value)}/></label>
          <div className="actions review-actions">
            {canEdit&&<Button disabled={busy} onClick={()=>void mutate('save')}><Save size={15}/>{t('Enregistrer','Save')}</Button>}
            {canDecide&&<><Button disabled={busy} onClick={()=>void mutate('request_correction')}>{t('Demander une correction','Request correction')}</Button><Button disabled={busy} variant="danger" onClick={()=>void mutate('reject')}><X size={15}/>{t('Rejeter','Reject')}</Button><Button disabled={busy} variant="primary" onClick={()=>void mutate('approve')}><Check size={15}/>{t('Approuver','Approve')}</Button></>}
          </div>
        </>)}
      </Panel>
    </div>
  </>
}

function ScanMark(){return <span aria-hidden="true">↗</span>}
