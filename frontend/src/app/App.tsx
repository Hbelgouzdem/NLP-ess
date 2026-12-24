/** Cadre de navigation, authentification et commandes globales. */
import { Activity, Bell, Bot, ChevronRight, Command, FileStack, FlaskConical, GitBranch, History, LayoutDashboard, LogOut, Menu, Moon, ScanLine, Search, Settings2, Sparkles, Sun, Upload, X } from 'lucide-react'
import { lazy, Suspense, useEffect, useState, type FormEvent } from 'react'
import { Navigate, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { api, token } from '../api/client'
import { Button, Empty, ErrorBox, Loading, Modal } from '../components/ui'
import { Assistant } from '../features/Assistant'
import { Batches, Documents, UploadModal } from '../features/Documents'
import { Logs, ModelCenter, Settings } from '../features/Operations'
import { QualityLab } from '../features/QualityLab'
import { ReviewStudio } from '../features/Review'
import { useQuery } from '../hooks/useQuery'
import { useLocale } from '../lib/locale'
import type { Audit, Models, User } from '../types/contracts'

const Overview=lazy(()=>import('../features/Overview').then(module=>({default:module.Overview})))
const Workflows=lazy(()=>import('../features/Workflows').then(module=>({default:module.Workflows})))

const pages=[
  ['/', 'Vue d’ensemble','Overview', LayoutDashboard],
  ['/documents','Documents','Documents',FileStack],
  ['/batches','Lots','Batches',FileStack],
  ['/review','Revue IA','AI review',ScanLine],
  ['/workflows','Workflows','Workflows',GitBranch],
  ['/assistant','Assistant IA','AI assistant',Sparkles],
  ['/models','Centre IA','Model center',Bot],
  ['/analytics','Analytique','Analytics',Activity],
  ['/lab','Évaluation et qualité','Evaluation & quality',FlaskConical],
  ['/logs','Journal','Audit log',History],
  ['/settings','Paramètres','Settings',Settings2],
] as const

/** Marque originale de document plié et repères de numérisation. */
function Brand(){
  return <div className="brand"><span className="brand-mark"><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M7 3.5h7l4 4V20H6V4.5a1 1 0 0 1 1-1Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"/><path d="M14 3.5V8h4M3 12h18M9 16h6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/></svg></span><strong>DocuFlow <em>AI</em></strong></div>
}

/** Connexion au service avec les identifiants locaux. */
function Login({onLogin}:{onLogin:(user:User)=>void}){
  const {t,toggle,lang}=useLocale()
  const [username,setName]=useState('')
  const [password,setPassword]=useState('')
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  async function submit(event:FormEvent){
    event.preventDefault();setBusy(true);setError('')
    try{const body=new URLSearchParams({username,password});const result=await api<{access_token:string}>('/auth/login',{method:'POST',body});token.set(result.access_token);onLogin(await api<User>('/auth/me'))}
    catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
  }
  return <main className="login"><section className="login-brand"><Brand/><div className="login-art" aria-hidden="true"><ScanLine size={140} strokeWidth={.7}/></div><p>{t('Traitement documentaire local','Local document processing')}</p></section>
    <section className="login-body"><Button className="login-language" onClick={toggle}>{lang.toUpperCase()}</Button><form onSubmit={submit} className="login-form stack"><h1>{t('Connexion','Sign in')}</h1><p className="muted">{t('Accédez à votre espace DocuFlow AI.','Access your DocuFlow AI workspace.')}</p>
    <ErrorBox message={error}/><label>{t('Identifiant','Username')}<input autoComplete="username" required value={username} onChange={e=>setName(e.target.value)}/></label><label>{t('Mot de passe','Password')}<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label>
    <Button type="submit" variant="primary" disabled={busy}>{busy?t('Connexion…','Signing in…'):t('Se connecter','Sign in')}<ChevronRight size={16}/></Button></form></section>
  </main>
}

/** Fournit les écrans privés et les commandes de navigation. */
function Workspace({user,logout}:{user:User;logout:()=>void}){
  const {t}=useLocale()
  const location=useLocation(),navigate=useNavigate()
  const [nav,setNav]=useState(false)
  const [upload,setUpload]=useState(false)
  const [revision,revise]=useState(0)
  const [palette,setPalette]=useState(false)
  const [term,setTerm]=useState('')
  const [notifications,setNotifications]=useState(false)
  const [theme,setTheme]=useState(localStorage.getItem('docuflow-theme')==='light'?'light':'dark')
  const readiness=useQuery<Models>('/models',30000)
  const activity=useQuery<Audit[]>(notifications?'/audit':null,7000)
  const current=pages.find(item=>item[0]!=='/'&&location.pathname.startsWith(item[0]))??pages[0]
  const availablePages=pages.filter(item=>item[0]!=='/lab'||user.role==='admin')
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('docuflow-theme',theme)},[theme])
  useEffect(()=>{
    const shortcut=(event:KeyboardEvent)=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();setPalette(value=>!value)}}
    window.addEventListener('keydown',shortcut);return ()=>window.removeEventListener('keydown',shortcut)
  },[])
  const openUpload=()=>setUpload(true)
  const toggleTheme=()=>setTheme(theme==='dark'?'light':'dark')
  return <div className="workspace">
    {nav&&<button className="nav-scrim" aria-label={t('Fermer le menu','Close menu')} onClick={()=>setNav(false)}/>}
    <aside className={'sidebar '+(nav?'sidebar-open':'')}><div className="brand-row"><Brand/><Button className="nav-close" variant="ghost" onClick={()=>setNav(false)} aria-label={t('Fermer le menu','Close menu')}><X size={18}/></Button></div>
      <nav aria-label={t('Navigation principale','Main navigation')}>{availablePages.map(([path,fr,en,Icon])=><NavLink key={path} to={path} end={path==='/'} className={path==='/logs'?'nav-break':''} onClick={()=>setNav(false)}><Icon size={18}/><span>{t(fr,en)}</span></NavLink>)}</nav>
      <div className="sidebar-bottom"><NavLink to="/models" className="local-status"><span className={readiness.data?.llm_ready?'signal':'signal idle'}/><span>{readiness.data?.llm_ready?t('IA locale disponible','Local AI available'):readiness.data?t('IA locale à configurer','Configure local AI'):t('État de l’IA locale','Local AI status')}</span></NavLink>
        <div className="profile"><span className="avatar">{user.username.slice(0,2).toUpperCase()}</span><div><strong>{user.username}</strong><small>{user.role}</small></div><Button title={t('Déconnexion','Sign out')} aria-label={t('Déconnexion','Sign out')} variant="ghost" onClick={logout}><LogOut size={17}/></Button></div></div>
    </aside>
    <div className="work-main">
      <header className="topbar"><div className="breadcrumb"><Button className="nav-toggle" variant="ghost" aria-label={t('Ouvrir le menu','Open menu')} onClick={()=>setNav(true)}><Menu size={20}/></Button><span>{t('Espace de travail','Workspace')}</span><ChevronRight size={13}/><b>{t(current[1],current[2])}</b></div>
        <div className="top-actions"><Button className="global-search" onClick={()=>setPalette(true)} aria-label={t('Recherche globale','Global search')}><Search size={15}/><span>{t('Rechercher…','Search…')}</span><kbd><Command size={11}/> K</kbd></Button>
          <Button variant="ghost" onClick={toggleTheme} aria-label={t('Changer le thème','Change theme')}>{theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</Button>
          <Button variant="ghost" onClick={()=>setNotifications(true)} aria-label={t('Notifications','Notifications')}><Bell size={18}/></Button></div>
      </header>
      <main className="content" id="main-content"><Suspense fallback={<Loading/>}><Routes>
        <Route path="/" element={<Overview upload={user.role!=='reviewer'?openUpload:undefined}/>}/>
        <Route path="/documents" element={<Documents user={user} upload={openUpload} revision={revision}/>}/>
        <Route path="/batches" element={<Batches user={user} upload={openUpload} revision={revision}/>}/>
        <Route path="/review" element={<Documents key="review" user={user} upload={openUpload} reviewOnly/>}/>
        <Route path="/review/:id" element={<ReviewStudio user={user}/>}/>
        <Route path="/workflows" element={<Workflows user={user}/>}/>
        <Route path="/assistant" element={<Assistant/>}/>
        <Route path="/models" element={<ModelCenter user={user}/>}/>
        <Route path="/analytics" element={<Overview analytics/>}/>
        <Route path="/lab" element={user.role==='admin'?<QualityLab/>:<Navigate to="/" replace/>}/>
        <Route path="/logs" element={<Logs/>}/>
        <Route path="/settings" element={<Settings user={user} theme={theme} toggleTheme={toggleTheme}/>}/>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes></Suspense></main>
    </div>
    <UploadModal open={upload} close={()=>setUpload(false)} done={()=>revise(revision+1)}/>
    <Modal open={palette} close={()=>{setPalette(false);setTerm('')}} title={t('Recherche globale','Global search')} description={t('Ouvrez un écran ou lancez une recherche dans vos documents.','Open a screen or search your documents.')}>
      <label className="input-icon"><Search size={16}/><input aria-label={t('Rechercher','Search')} value={term} onChange={e=>setTerm(e.target.value)} placeholder={t('Rechercher un écran…','Search screens…')}/></label>
      <div className="palette-items">{availablePages.filter(([,fr,en])=>t(fr,en).toLocaleLowerCase().includes(term.toLocaleLowerCase())).map(([path,fr,en,Icon])=><Button variant="ghost" key={path} onClick={()=>{navigate(path);setPalette(false);setTerm('')}}><Icon size={16}/>{t(fr,en)}<ChevronRight size={14}/></Button>)}
      {user.role!=='reviewer'&&!term&&<Button variant="ghost" onClick={()=>{setPalette(false);openUpload()}}><Upload size={16}/>{t('Importer des documents','Upload documents')}</Button>}
      {term&&<Button variant="ghost" onClick={()=>{navigate('/assistant?q='+encodeURIComponent(term));setPalette(false);setTerm('')}}><Search size={16}/>{t('Ouvrir la recherche documentaire','Open document search')}</Button>}</div>
    </Modal>
    <Modal open={notifications} close={()=>setNotifications(false)} title={t('Notifications','Notifications')} description={t('Événements récents dans votre périmètre.','Recent events in your scope.')}>
      <ErrorBox message={activity.error}/>{activity.loading&&!activity.data&&<Loading/>}
      {activity.data?.slice(0,10).map(row=><button className="line notification-row" key={row.id} onClick={()=>{navigate(row.document_id?'/review/'+row.document_id:'/logs');setNotifications(false)}}>{row.event}<ChevronRight size={15}/></button>)}
      {activity.data?.length===0&&<Empty title={t('Aucune notification','No notifications')}/>}
    </Modal>
  </div>
}

/** Restaure la session de l'onglet avant de charger les routes privées. */
export function App(){
  const [user,setUser]=useState<User>()
  const [loading,setLoading]=useState(Boolean(token.get()))
  function logout(){token.set('');setUser(undefined);setLoading(false)}
  useEffect(()=>{
    const handler=()=>logout()
    window.addEventListener('docuflow-logout',handler)
    if(token.get())api<User>('/auth/me').then(setUser).catch(logout).finally(()=>setLoading(false))
    return ()=>window.removeEventListener('docuflow-logout',handler)
  },[])
  return loading?<Loading/>:user?<Workspace user={user} logout={logout}/>:<Login onLogin={setUser}/>
}
