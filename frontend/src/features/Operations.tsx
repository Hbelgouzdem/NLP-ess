/** Centre IA, journal et paramètres administratifs. */
import { CircleCheck, Download, FlaskConical, Mail, RefreshCw, Save, Shield, UserPlus } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, download, json } from '../api/client'
import { Button, Empty, ErrorBox, Heading, Loading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, useLocale } from '../lib/locale'
import type { Audit, Models, User } from '../types/contracts'

/** Configure les fournisseurs et exécute de vraies sondes locales. */
export function ModelCenter({user}:{user:User}){
  const {t}=useLocale()
  const query=useQuery<Models>('/models')
  const [config,setConfig]=useState<Models['settings']>()
  const [error,setError]=useState('')
  const [probe,setProbe]=useState<Record<string,unknown>>()
  const [busy,setBusy]=useState(false)
  useEffect(()=>{if(query.data)setConfig(query.data.settings)},[query.data])
  async function action(method:string){
    setError('');setBusy(true);setProbe(undefined)
    try{
      if(method==='save'){query.setData(await api<Models>('/models/settings',json(config,'PUT')))}
      else{setProbe(await api('/models/probe/'+method,{method:'POST'}))}
    }catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
  }
  const data=query.data
  return <><Heading title={t('Centre IA','Model center')} description={t('Disponibilité, versions et paramètres des fournisseurs locaux.','Availability, versions and settings for local providers.')} actions={<Button onClick={query.refresh}><RefreshCw size={15}/>{t('Vérifier','Refresh')}</Button>}/>
    <ErrorBox message={error||query.error}/>{query.loading&&!data&&<Loading/>}
    {data&&<><div className="model-grid">{[
      {name:'Tesseract',ready:data.tesseract.ready,detail:[data.tesseract.version,data.tesseract.languages.join(', '),data.tesseract.reason,
        data.tesseract.missing_languages.length?t('Packs manquants ','Missing packs ')+data.tesseract.missing_languages.join(', '):''].filter(Boolean).join(' · ')},
      {name:'PaddleOCR',ready:data.paddle.ready,detail:data.paddle.reason||[data.paddle.version,data.paddle.language].join(' · ')},
      {name:'LayoutLMv3',ready:data.layout.ready,detail:data.layout.reason||[data.layout.model,data.layout.version].join(' · ')},
      {name:'Ollama · LLM',ready:data.llm_ready,detail:data.settings.llm_model,probe:'llm'},
      {name:'Ollama · Embeddings',ready:data.embedding_ready,detail:data.settings.embedding_model,probe:'embedding'},
    ].map(card=><Panel key={card.name} title={card.name} actions={<span className={card.ready?'teal-text':'muted'}>{card.ready?<CircleCheck size={19}/>:t('Indisponible','Unavailable')}</span>}><p className="muted">{card.detail}</p>{card.probe&&user.role==='admin'&&<Button disabled={busy||!card.ready} title={!card.ready?t('Installez le modèle sélectionné','Install the selected model'):undefined} onClick={()=>void action(card.probe!)}><FlaskConical size={15}/>{t('Tester l’inférence','Test inference')}</Button>}</Panel>)}</div>
    <Panel title={t('Catalogue Ollama','Ollama catalogue')}>
      {Object.entries(data.ollama.models).map(([name,digest])=><div className="line" key={name}><b>{name}</b><code title={digest}>{digest.slice(0,12)}</code></div>)}
      {!Object.keys(data.ollama.models).length&&<Empty title={t('Aucun modèle détecté','No models detected')}/>}
    </Panel>
    {probe&&<Panel title={t('Résultat de la sonde','Probe result')}><pre className="code-pre">{JSON.stringify(probe,null,2)}</pre></Panel>}
    {config&&<Panel title={t('Configuration active','Active configuration')} subtitle={t('Les nouveaux traitements utiliseront les valeurs enregistrées.','New jobs use the saved values.')}>
      <form className="stack" onSubmit={event=>{event.preventDefault();void action('save')}}>
        <div className="settings-grid">{Object.entries(config).map(([key,value])=><label key={key}>{key}
          {key==='ocr_provider'||key==='ocr_profile'?<select disabled={user.role!=='admin'} value={value} onChange={e=>setConfig({...config,[key]:e.target.value})}>{(key==='ocr_provider'?['tesseract','paddle']:['speed','quality']).map(item=><option key={item}>{item}</option>)}</select>:
            <input disabled={user.role!=='admin'} value={value} type={typeof value==='number'?'number':'text'} step={key==='similarity_threshold'?.01:undefined} min={typeof value==='number'?0:undefined} max={key==='similarity_threshold'?1:undefined}
              onChange={e=>setConfig({...config,[key]:typeof value==='number'?Number(e.target.value):e.target.value})}/>}</label>)}</div>
        {user.role==='admin'&&<div><Button type="submit" variant="primary" disabled={busy}><Save size={15}/>{t('Enregistrer','Save')}</Button></div>}
      </form>
    </Panel>}</>}
  </>
}

/** Filtre et exporte le journal autorisé. */
export function Logs(){
  const {lang,t}=useLocale()
  const [filter,setFilter]=useState('')
  const [offset,setOffset]=useState(0)
  const [downloadError,setDownloadError]=useState('')
  const query=useQuery<Audit[]>('/audit?event='+encodeURIComponent(filter)+'&offset='+offset,8000)
  return <><Heading title={t('Journal d’audit','Audit log')} description={t('Événements horodatés des traitements, corrections et workflows.','Timestamped processing, review and workflow events.')}
    actions={<Button onClick={()=>void download('/audit.csv','audit.csv').catch(reason=>setDownloadError(reason.message))}><Download size={15}/>CSV</Button>}/>
    <ErrorBox message={query.error||downloadError}/><Panel><input aria-label={t('Filtrer les événements','Filter events')} placeholder={t('Filtrer un type d’événement…','Filter event type…')} value={filter} onChange={e=>{setFilter(e.target.value);setOffset(0)}}/>
    {query.loading&&!query.data&&<Loading/>}{query.data?.map(row=><details key={row.id}><summary>{row.event} <span className="muted">{dateText(row.created_at,lang)}</span></summary>{row.document_id&&<Link className="text-link" to={'/review/'+row.document_id}>{t('Ouvrir le document','Open document')}</Link>}<pre className="code-pre">{JSON.stringify(row.detail,null,2)}</pre></details>)}
    {query.data?.length===0&&<Empty title={t('Aucun événement','No events')}/>}
    <div className="pagination"><Button disabled={!offset} onClick={()=>setOffset(offset-100)}>{t('Précédent','Previous')}</Button><Button disabled={(query.data?.length??0)<100} onClick={()=>setOffset(offset+100)}>{t('Suivant','Next')}</Button></div></Panel></>
}

/** Administre les comptes et teste le relais configuré. */
export function Settings({user,theme,toggleTheme}:{user:User;theme:string;toggleTheme:()=>void}){
  const {t,lang,toggle}=useLocale()
  const users=useQuery<User[]>(user.role==='admin'?'/auth/users':null)
  const models=useQuery<Models>('/models')
  const [username,setName]=useState('')
  const [password,setPassword]=useState('')
  const [role,setRole]=useState('operator')
  const [documentId,setDocumentId]=useState('')
  const [selected,setSelected]=useState('')
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [busy,setBusy]=useState(false)
  async function change(action:()=>Promise<unknown>, message:string) {
    setBusy(true);setError('');setNotice('')
    try{await action();setNotice(message)}catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
  }
  function create(event:FormEvent){event.preventDefault();void change(async()=>{await api('/auth/users',json({username,password,role}));setName('');setPassword('');users.refresh()},t('Compte créé.','Account created.'))}
  return <><Heading title={t('Paramètres','Settings')} description={t('Préférences, comptes et intégrations.','Preferences, accounts and integrations.')}/>
    <ErrorBox message={error||users.error||models.error}/>{notice&&<p className="success" role="status">{notice}</p>}
    <div className="dashboard-grid"><Panel title={t('Préférences','Preferences')}><div className="line"><span>{t('Langue','Language')}</span><Button onClick={toggle}>{lang.toUpperCase()}</Button></div><div className="line"><span>{t('Thème','Theme')}</span><Button onClick={toggleTheme}>{theme==='dark'?t('Sombre','Dark'):t('Clair','Light')}</Button></div><div className="line"><span>{t('Compte','Account')}</span><b>{user.username} · {user.role}</b></div></Panel>
      <Panel title={t('Confidentialité et SMTP','Privacy and SMTP')}><div className="line"><span className="icon-label"><Shield size={16}/>{t('Mode privé','Private mode')}</span><b>{models.data?(models.data.private_mode?t('Actif','Enabled'):t('Désactivé','Disabled')):'—'}</b></div>
      {user.role==='admin'&&<Button disabled={busy||!models.data||models.data.private_mode||!models.data.smtp_configured} onClick={()=>void change(()=>api('/settings/test-email',{method:'POST'}),t('E-mail envoyé.','Email sent.'))}><Mail size={15}/>{t('Tester le relais','Test relay')}</Button>}
      {models.data&&(models.data.private_mode||!models.data.smtp_configured)&&<p className="muted">{t('Configurez le relais et désactivez le mode privé dans .env pour activer le test.','Configure SMTP and disable private mode in .env to enable the test.')}</p>}</Panel></div>
    {user.role==='admin'&&<div className="dashboard-grid"><Panel title={t('Comptes et rôles','Accounts and roles')}>
      {users.data?.map(account=><div className="line" key={account.id}><span>{account.username}</span><b>{account.role}</b></div>)}
      <form className="stack" onSubmit={create}><label>{t('Identifiant','Username')}<input value={username} onChange={e=>setName(e.target.value)} minLength={2} required/></label><label>{t('Mot de passe','Password')}<input value={password} type="password" autoComplete="new-password" onChange={e=>setPassword(e.target.value)} minLength={12} required/></label>
      <label>{t('Rôle','Role')}<select value={role} onChange={e=>setRole(e.target.value)}>{['operator','reviewer','admin'].map(item=><option key={item}>{item}</option>)}</select></label><Button disabled={busy} type="submit"><UserPlus size={15}/>{t('Créer le compte','Create account')}</Button></form>
    </Panel><Panel title={t('Partage explicite','Explicit sharing')}><div className="stack"><label>{t('Identifiant du document','Document ID')}<input value={documentId} onChange={e=>setDocumentId(e.target.value)}/></label><label>{t('Compte destinataire','Recipient account')}<select value={selected} onChange={e=>setSelected(e.target.value)}><option value="">—</option>{users.data?.map(account=><option key={account.id} value={account.id}>{account.username}</option>)}</select></label>
    <div className="actions">{['PUT','DELETE'].map(method=><Button key={method} disabled={busy||!selected||!/^[a-f0-9]{32}$/.test(documentId)} onClick={()=>void change(()=>api('/documents/'+documentId+'/share/'+selected,{method}),t('Droits mis à jour.','Permissions updated.'))}>{method==='PUT'?t('Partager','Share'):t('Révoquer','Revoke')}</Button>)}</div></div></Panel></div>}
  </>
}
