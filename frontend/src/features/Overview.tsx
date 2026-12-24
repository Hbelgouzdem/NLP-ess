/** Vue de pilotage et graphiques alimentés par les données métier. */
import { Activity, ArrowUpRight, Bot, CheckCheck, Clock3, FileStack, Inbox, ScanLine, Timer, Upload } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Badge, Button, Empty, ErrorBox, Heading, Loading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, label, useLocale } from '../lib/locale'
import type { Audit, Doc, Models, Stats } from '../types/contracts'

/** Présente les indicateurs, l'activité et l'état des moteurs. */
export function Overview({upload, analytics=false}: {upload?:()=>void;analytics?:boolean}) {
  const {t,lang} = useLocale()
  const stats = useQuery<Stats>('/analytics', 8000)
  const docs = useQuery<Doc[]>(analytics ? null : '/documents?limit=6', 8000)
  const logs = useQuery<Audit[]>(analytics ? null : '/audit', 8000)
  const models = useQuery<Models>(analytics ? null : '/models', 30000)
  const data = stats.data
  const metrics = data ? [
    {name:t('Documents','Documents'), value:data.documents, note:t('Pièces dans votre périmètre','Documents in your scope'), icon:FileStack, color:'teal'},
    {name:t('À réviser','In review'), value:data.pending_review, note:t('Décisions en attente','Awaiting decisions'), icon:Inbox, color:'amber'},
    {name:t('Durée moyenne','Average duration'), value:data.average_ms == null ? '—' : (data.average_ms / 1000).toLocaleString(lang,{maximumFractionDigits:2})+' s',
     note:t('Temps de traitement mesuré','Measured processing time'), icon:Timer, color:'violet'},
    {name:t('Preuves vérifiées','Verified evidence'), value:data.coverage == null ? '—' : Math.round(data.coverage*100)+' %',
     note:t('Valeurs avec source suffisante','Values with adequate evidence'), icon:ScanLine, color:'blue'},
  ] : []
  return <>
    <Heading title={analytics?t('Analytique','Analytics'):t('Vue d’ensemble','Overview')}
      description={analytics?t('Mesures de traitement, données métier et décisions de revue.','Processing metrics, business data and review decisions.'):t('Suivez vos documents, les décisions de revue et la santé des outils IA.','Track documents, review decisions and AI tool health.')}
      actions={upload && <Button variant="primary" onClick={upload}><Upload size={17}/>{t('Importer des documents','Upload documents')}</Button>}/>
    <ErrorBox message={stats.error || docs.error || logs.error}/>
    {!data && stats.loading && <Loading/>}
    {data && <>
      {!analytics && <section className="operations-band"><div className="ops-status"><span className="signal"/><div><strong>{t('Chaîne de traitement','Processing pipeline')}</strong><span>{t('Importation · Lecture · Vérification','Upload · Read · Verify')}</span></div></div><div className="ops-queue"><span><b>{data.status.queued ?? 0}</b> {t('en attente','queued')}</span><span><b>{data.status.processing ?? 0}</b> {t('en cours','processing')}</span><span><b>{data.completed}</b> {t('traités','processed')}</span></div><ScanLine className="operations-mark" size={82}/></section>}
      <div className="metrics">{metrics.map(({name,value,note,icon:Icon,color})=><Panel key={name} className="metric"><div className="metric-top"><span className={'metric-icon '+color}><Icon size={18}/></span><span>{name}</span></div><strong>{value}</strong><small>{note}</small></Panel>)}</div>
      <div className="dashboard-grid">
        <Panel title={t('Activité de traitement','Processing activity')} subtitle={t('Documents traités · 7 derniers jours','Processed documents · last 7 days')} className="chart-panel">
          <ResponsiveContainer width="100%" height={205}><AreaChart data={data.throughput} margin={{left:-20,right:12,top:12,bottom:0}}>
            <defs><linearGradient id="areaFill" x1="0" x2="0" y1="0" y2="1"><stop offset="5%" stopColor="#2dd4bf" stopOpacity={.3}/><stop offset="100%" stopColor="#2dd4bf" stopOpacity={0}/></linearGradient></defs>
            <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="4 5"/>
            <XAxis dataKey="day" tickFormatter={day=>new Intl.DateTimeFormat(lang,{weekday:'short'}).format(new Date(day+'T12:00:00'))} stroke="var(--muted)" axisLine={false} tickLine={false} fontSize={12}/>
            <YAxis allowDecimals={false} stroke="var(--muted)" axisLine={false} tickLine={false} fontSize={12}/>
            <Tooltip contentStyle={{background:'var(--panel)',border:'1px solid var(--border)',borderRadius:10}}/>
            <Area type="monotone" dataKey="count" name={t('Documents','Documents')} stroke="#2dd4bf" strokeWidth={2} fill="url(#areaFill)"/>
          </AreaChart></ResponsiveContainer>
        </Panel>
        <Panel title={t('Types de documents','Document types')} subtitle={t('Répartition sur les pièces traitées','Processed document distribution')}>
          {Object.keys(data.kinds).length ? <ResponsiveContainer width="100%" height={205}><BarChart layout="vertical" data={Object.entries(data.kinds).map(([kind,count])=>({kind:label(kind,t),count}))} margin={{left:12,right:18}}>
            <CartesianGrid horizontal={false} stroke="var(--border)" strokeDasharray="4 5"/><YAxis dataKey="kind" type="category" width={86} fontSize={11} stroke="var(--muted)" axisLine={false} tickLine={false}/><XAxis type="number" allowDecimals={false} stroke="var(--muted)" axisLine={false} tickLine={false} fontSize={11}/><Tooltip contentStyle={{background:'var(--panel)',borderColor:'var(--border)'}}/><Bar dataKey="count" name={t('Documents','Documents')} fill="#8b5cf6" radius={[0,5,5,0]}/>
          </BarChart></ResponsiveContainer> : <Empty title={t('Aucune classification disponible','No classifications yet')} detail={t('Les types apparaîtront après le premier traitement.','Types appear after the first processing job.')}/>}
        </Panel>
      </div>
      {analytics ? <div className="dashboard-grid">
        <Panel title={t('Latence par étape','Latency by stage')}>{Object.entries(data.latencies_ms).map(([key,value])=><div className="line" key={key}><span>{key}</span><b>{value} ms</b></div>)}{!Object.keys(data.latencies_ms).length&&<Empty title={t('Aucune mesure','No measurements')}/>}</Panel>
        <Panel title={t('Revue et données métier','Review and business data')}><div className="line"><span>{t('Corrections','Corrections')}</span><b>{data.corrections}</b></div><div className="line"><span>{t('Exemples synthétiques','Synthetic examples')}</span><b>{data.synthetic}</b></div><div className="line"><span>{t('Temps gagné estimé','Estimated time saved')}</span><b>{Math.round(data.estimated_saved_seconds/60)} min</b></div><p className="muted">{t('Référence manuelle','Manual baseline')} {data.baseline_seconds} s</p>{Object.entries(data.approved_totals).map(([key,value])=><div className="line" key={key}><span>{t('Total approuvé','Approved total')}</span><b>{value} {key}</b></div>)}</Panel>
        <Panel title={t('Résultats des modèles','Model outcomes')}>{data.providers.map(row=><div className="line" key={row.name+row.status}><span>{row.name} · {row.status}</span><b>{row.count} / {row.total}</b></div>)}{!data.providers.length&&<Empty title={t('Aucune mesure','No measurements')}/>}</Panel>
        <Panel title={t('Exécutions des workflows','Workflow runs')}>{Object.entries(data.workflows).map(([key,value])=><div className="line" key={key}><Badge value={key}/><b>{value}</b></div>)}{!Object.keys(data.workflows).length&&<Empty title={t('Aucune exécution','No runs')}/>}</Panel>
      </div> : <div className="dashboard-grid">
        <Panel title={t('Documents récents','Recent documents')} actions={<Link className="text-link" to="/documents">{t('Tout afficher','View all')} <ArrowUpRight size={15}/></Link>}>
          {docs.data?.length ? docs.data.map(doc=><Link to={'/review/'+doc.id} className="line document-line" key={doc.id}><span><FileStack size={17}/><span className="truncate">{doc.name}</span></span><Badge value={doc.status}/></Link>) : <Empty title={t('Aucun document importé','No documents uploaded')} detail={t('Importez un PDF ou une image pour commencer.','Upload a PDF or image to get started.')}>{upload&&<Button onClick={upload}><Upload size={15}/>{t('Importer','Upload')}</Button>}</Empty>}
        </Panel>
        <Panel title={t('Modèles locaux','Local models')} actions={<Link className="text-link" to="/models"><ArrowUpRight size={17}/><span className="sr-only">{t('Centre IA','Model center')}</span></Link>}>
          {models.data ? [[ScanLine,'Tesseract',models.data.tesseract.ready],[Bot,'Ollama',models.data.llm_ready],[Activity,t('Embeddings','Embeddings'),models.data.embedding_ready]].map(([Icon,name,ready])=>{
            const RowIcon = Icon as typeof CheckCheck
            return <div className="line" key={String(name)}><span className="icon-label"><RowIcon size={16}/>{String(name)}</span><span className={ready?'teal-text':'muted'}>{ready?t('Disponible','Available'):t('À configurer','Configure')}</span></div>
          }):<p className="muted">{models.error||t('Sonde en cours…','Checking…')}</p>}
          <div className="activity-preview"><Clock3 size={15}/>{logs.data?.length ? <span>{logs.data[0].event} · {dateText(logs.data[0].created_at,lang)}</span>:t('Aucun événement récent','No recent event')}</div>
        </Panel>
      </div>}
    </>}
  </>
}
