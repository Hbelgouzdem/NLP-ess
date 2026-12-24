/** Laboratoire des rapports réellement produits par les outils locaux. */
import { CheckCircle2, CircleDashed, Database, FlaskConical, RefreshCw } from 'lucide-react'
import { Button, ErrorBox, Heading, Loading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, useLocale } from '../lib/locale'

type Report = {status:string;at?:string;reason?:string;data?:unknown}
type ObjectValue = Record<string,unknown>

const tools = [
  ['ragas','RAGAS','Évaluation du RAG','RAG evaluation'],
  ['benchmark','Benchmark IA','Corpus de référence','Reference corpus'],
  ['mlflow','MLflow','Expériences et modèles','Experiments and models'],
  ['chroma','LangChain + ChromaDB','Index vectoriel local','Local vector index'],
  ['pytest','pytest','Suite de tests automatisés','Automated test suite'],
  ['coverage','Coverage.py','Couverture des lignes et branches','Line and branch coverage'],
  ['ruff','Ruff','Analyse statique Python','Python static analysis'],
  ['sonar','SonarQube','Qualité et seuils de validation','Quality gate and code measures'],
  ['k6','k6','Latence, débit et erreurs','Latency, throughput and errors'],
  ['ci','GitHub Actions','Vérification et builds Docker','Checks and Docker builds'],
] as const

function object(value:unknown):ObjectValue {
  return value!==null&&typeof value==='object'&&!Array.isArray(value)?value as ObjectValue:{}
}

function metrics(key:string,data:unknown):[string,unknown][] {
  const values=object(data)
  if(key==='ragas')return Object.entries(object(values.metrics)).map(([name,score])=>[name,object(score).mean])
  if(key==='benchmark')return [['samples',values.samples],['accuracy',object(values.classification).accuracy],
    ['macro F1',object(values.classification).macro_f1],['field exact match',object(values.extraction).exact_match]]
  if(key==='k6')return Object.entries(object(values.measurements))
  if(key==='sonar')return [['quality gate',values.quality_gate], ...Object.entries(object(values.measures))]
  if(key==='mlflow'&&Array.isArray(data))return [['runs',data.length],['latest',object(data[0]).name]]
  return Object.entries(values).filter(([,value])=>typeof value==='number'||typeof value==='string'||typeof value==='boolean').slice(0,7)
}

/** Présente l'état, les métriques, la provenance et le rapport brut. */
export function QualityLab(){
  const {t,lang}=useLocale()
  const report=useQuery<Record<string,Report>>('/lab')
  const state=(status:string)=>({available:t('Mesuré','Measured'),passed:t('Exécuté','Completed'),
    partial:t('Partiel','Partial'),failed:t('Échec','Failed'),missing:t('Rapport absent','No report'),
    invalid:t('Rapport illisible','Unreadable report'),unavailable:t('Indisponible','Unavailable')}[status]??status)
  return <><Heading title={t('Évaluation et qualité','Evaluation & Quality Lab')} description={t('Rapports d’exécution, couverture, performance et évaluation du RAG local.','Run reports, coverage, performance and evaluation of local RAG.')}
    actions={<Button onClick={report.refresh}><RefreshCw size={16}/>{t('Actualiser','Refresh')}</Button>}/>
    <ErrorBox message={report.error}/>{report.loading&&!report.data&&<Loading/>}
    <div className="lab-grid">{report.data&&tools.map(([key,name,fr,en])=>{
      const entry=report.data?.[key]
      const status=entry?.status??'missing'
      const good=['available','passed'].includes(status)&&!(key==='chroma'&&object(entry?.data).ready===false)
      const Icon=key==='chroma'?Database:key==='ragas'?FlaskConical:good?CheckCircle2:CircleDashed
      const visibleStatus=key==='chroma'&&object(entry?.data).ready===false?'unavailable':status
      return <Panel title={name} subtitle={t(fr,en)} key={key} actions={<Icon size={19} className={good?'teal-text':'muted'}/>}>
        <div className="line"><span>{state(visibleStatus)}</span>{entry?.at&&<small>{dateText(entry.at,lang)}</small>}</div>
        {entry?.reason&&<p className="muted">{entry.reason}</p>}
        {metrics(key,entry?.data).map(([name,value])=><div className="line" key={name}><span className="metric-label">{name.replaceAll('_',' ')}</span><b>{value==null?'—':typeof value==='number'?new Intl.NumberFormat(lang,{maximumFractionDigits:4}).format(value):String(value)}</b></div>)}
        {entry?.data!=null&&<details><summary>{t('Rapport détaillé','Detailed report')}</summary><pre className="code-pre">{JSON.stringify(entry.data,null,2)}</pre></details>}
      </Panel>
    })}</div>
  </>
}
