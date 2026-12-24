/** Éditeur React Flow, validation serveur et suivi d'exécution. */
import { Background, Controls, Handle, Position, ReactFlow, addEdge, applyEdgeChanges, applyNodeChanges, type Connection, type Edge, type Node, type NodeProps } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { GitBranch, Play, Plus, Save, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, download, json } from '../api/client'
import { Badge, Button, Empty, ErrorBox, Heading, Panel } from '../components/ui'
import { useQuery } from '../hooks/useQuery'
import { dateText, label, useLocale } from '../lib/locale'
import type { Doc, Flow, FlowEdge, FlowNode, Run, User } from '../types/contracts'
import { kinds } from './Documents'

const types = ['trigger','classification','condition','review','notification','export','archive','webhook']
const typeNames: Record<string,[string,string]> = {
 trigger:['Déclencheur','Trigger'],classification:['Classification','Classification'],condition:['Condition','Condition'],review:['Revue humaine','Human review'],
 notification:['Notification','Notification'],export:['Export','Export'],archive:['Archivage','Archive'],webhook:['Webhook n8n','n8n webhook'],
}
type CanvasNode = Node<{item:FlowNode; caption:string},'step'>
type CanvasEdge = Edge<{branch:string}>
const makeNode = (id:string,type:string,x:number,y:number):FlowNode=>({id,type,x,y,label:'',kind:type==='condition'?'invoice':null,format:'json',url:null})

/** Construit le graphe initial, sans effets externes. */
export function starter():Flow{
  return {name:'',enabled:false,graph:{nodes:[makeNode('start','trigger',30,80),makeNode('review','review',240,80),makeNode('export','export',450,80)],
    edges:[{source:'start',target:'review',branch:'always'},{source:'review',target:'export',branch:'approved'}]}}
}

function Step({data, selected}:NodeProps<CanvasNode>){
  return <div className={'flow-node '+(selected?'selected':'')}><Handle type="target" position={Position.Left} isConnectable={data.item.type!=='trigger'}/><GitBranch size={17}/><span>{data.item.label||data.caption}</span><Handle type="source" position={Position.Right}/></div>
}
const nodeTypes={step:Step}

/** Édite, publie et lance les versions d'un DAG documentaire. */
export function Workflows({user}:{user:User}){
  const {t,lang}=useLocale()
  const flows=useQuery<Flow[]>('/workflows')
  const runs=useQuery<Run[]>('/workflows/runs',5000)
  const docs=useQuery<Doc[]>(user.role==='reviewer'?null:'/documents?limit=100')
  const [flow,setFlow]=useState<Flow>(starter)
  const [active,setActive]=useState('')
  const [selectedEdge,setSelectedEdge]=useState('')
  const [nodeType,setNodeType]=useState('condition')
  const [documentId,setDocumentId]=useState('')
  const [error,setError]=useState('')
  const [notice,setNotice]=useState('')
  const [busy,setBusy]=useState(false)
  const canEdit=user.role!=='reviewer'
  const nodes:CanvasNode[]=flow.graph.nodes.map(item=>({id:item.id,type:'step',data:{item,caption:t(...typeNames[item.type])},
    position:{x:item.x,y:item.y},selected:active===item.id}))
  const edges:CanvasEdge[]=flow.graph.edges.map((item,index)=>({id:String(index),source:item.source,target:item.target,
    label:item.branch==='always'?undefined:label(item.branch,t),data:{branch:item.branch},selected:selectedEdge===String(index),animated:false}))
  const node=flow.graph.nodes.find(item=>item.id===active)
  const edge=selectedEdge===''?undefined:flow.graph.edges[Number(selectedEdge)]
  const source=flow.graph.nodes.find(item=>item.id===edge?.source)
  function patchNodes(items:CanvasNode[]){
    const ids=new Set(items.map(item=>item.id))
    setFlow({...flow,graph:{nodes:items.map(item=>({...item.data.item,...item.position})),edges:flow.graph.edges.filter(item=>ids.has(item.source)&&ids.has(item.target))}})
  }
  function patchEdges(items:CanvasEdge[]){
    setFlow({...flow,graph:{...flow.graph,edges:items.map(item=>({source:item.source,target:item.target,branch:item.data?.branch??'always'}))}})
  }
  function updateNode(values:Partial<FlowNode>){setFlow({...flow,graph:{...flow.graph,nodes:flow.graph.nodes.map(item=>item.id===active?{...item,...values}:item)}})}
  function updateEdge(values:Partial<FlowEdge>){setFlow({...flow,graph:{...flow.graph,edges:flow.graph.edges.map((item,index)=>String(index)===selectedEdge?{...item,...values}:item)}})}
  function connect(connection:Connection){patchEdges(addEdge(connection,edges))}
  function load(id:string){setFlow(flows.data?.find(item=>item.id===id)??starter());setActive('');setSelectedEdge('');setNotice('');setError('')}
  async function mutate(task:()=>Promise<void>){
    setBusy(true);setError('');setNotice('')
    try{await task()}catch(reason){setError((reason as Error).message)}finally{setBusy(false)}
  }
  function save(){
    void mutate(async()=>{const body={name:flow.name,enabled:flow.enabled,graph:flow.graph,version:flow.version};setFlow(await api<Flow>(flow.id?'/workflows/'+flow.id:'/workflows',json(body,flow.id?'PUT':'POST')));flows.refresh();setNotice(t('Version enregistrée.','Version saved.'))})
  }
  return <><Heading title={t('Workflows','Workflows')} description={t('Construisez des parcours versionnés, avec validation humaine et branchements.','Build versioned processes with human review and branching.')}
    actions={canEdit&&<><Button onClick={()=>load('')}><Plus size={15}/>{t('Nouveau','New')}</Button><Button variant="primary" disabled={busy||!flow.name.trim()} onClick={save}><Save size={15}/>{t('Enregistrer la version','Save version')}</Button></>}/>
    <ErrorBox message={error||flows.error||runs.error||docs.error}/>{notice&&<p className="success" role="status">{notice}</p>}
    {canEdit&&<Panel className="flow-panel">
      <div className="filters">
        <select aria-label={t('Workflow enregistré','Saved workflow')} value={flow.id??''} onChange={e=>load(e.target.value)}><option value="">{t('Nouveau workflow','New workflow')}</option>{flows.data?.map(item=><option key={item.id} value={item.id}>{item.name} · v{item.version}</option>)}</select>
        <input aria-label={t('Nom du workflow','Workflow name')} placeholder={t('Nom du workflow','Workflow name')} value={flow.name} onChange={e=>setFlow({...flow,name:e.target.value})} maxLength={100}/>
        <label className="check"><input type="checkbox" checked={flow.enabled} onChange={e=>setFlow({...flow,enabled:e.target.checked})}/>{t('Activer sur traitement','Run after processing')}</label>
      </div>
      <div className="workflow-grid"><div className="canvas" aria-label={t('Canevas du workflow','Workflow canvas')}>
        <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={changes=>patchNodes(applyNodeChanges(changes,nodes))}
          onEdgesChange={changes=>patchEdges(applyEdgeChanges(changes,edges))} onConnect={connect}
          onNodeClick={(_,item)=>{setActive(item.id);setSelectedEdge('')}} onEdgeClick={(_,item)=>{setSelectedEdge(item.id);setActive('')}}
          onPaneClick={()=>{setActive('');setSelectedEdge('')}} fitView minZoom={.25} maxZoom={2}>
          <Background gap={18} size={1} color="var(--border-strong)"/><Controls/>
        </ReactFlow>
      </div><div className="flow-inspector">
        <h3>{t('Étapes','Steps')}</h3>
        <select aria-label={t('Type d’étape','Step type')} value={nodeType} onChange={e=>setNodeType(e.target.value)}>{types.filter(item=>item!=='trigger').map(item=><option key={item} value={item}>{t(...typeNames[item])}</option>)}</select>
        <Button disabled={nodes.length>=40} onClick={()=>{const key=crypto.randomUUID();setActive(key);setSelectedEdge('');setFlow({...flow,graph:{...flow.graph,nodes:[...flow.graph.nodes,makeNode(key,nodeType,60+nodes.length*30,170+nodes.length*12)]}})}}><Plus size={15}/>{t('Ajouter une étape','Add step')}</Button>
        {node&&<div className="stack"><strong>{t(...typeNames[node.type])}</strong><label>{t('Libellé','Label')}<input value={node.label} onChange={e=>updateNode({label:e.target.value})}/></label>
          {node.type==='condition'&&<label>{t('Type attendu','Expected type')}<select value={node.kind??'invoice'} onChange={e=>updateNode({kind:e.target.value})}>{kinds.map(item=><option key={item} value={item}>{label(item,t)}</option>)}</select></label>}
          {node.type==='export'&&<label>{t('Format','Format')}<select value={node.format} onChange={e=>updateNode({format:e.target.value})}><option>json</option><option>csv</option></select></label>}
          {node.type==='webhook'&&<label>{t('URL HTTPS autorisée','Allowed HTTPS URL')}<input value={node.url??''} type="url" onChange={e=>updateNode({url:e.target.value})}/></label>}
          {node.type!=='trigger'&&<Button variant="danger" onClick={()=>{patchNodes(nodes.filter(item=>item.id!==node.id));setActive('')}}><Trash2 size={15}/>{t('Retirer l’étape','Remove step')}</Button>}
        </div>}
        {edge&&<div className="stack"><label>{t('Branchement','Branch')}<select value={edge.branch} onChange={e=>updateEdge({branch:e.target.value})}>{['always',...(source?.type==='condition'?['yes','no']:source?.type==='review'?['approved','rejected']:[])].map(item=><option key={item} value={item}>{label(item,t)}</option>)}</select></label><Button variant="danger" onClick={()=>{patchEdges(edges.filter(item=>item.id!==selectedEdge));setSelectedEdge('')}}><Trash2 size={15}/>{t('Retirer le lien','Remove link')}</Button></div>}
      </div></div>
      <div className="filters"><select aria-label={t('Document à traiter','Document to process')} value={documentId} onChange={e=>setDocumentId(e.target.value)}><option value="">{t('Choisir un document traité','Choose a processed document')}</option>{docs.data?.filter(doc=>['review','correction','approved','rejected'].includes(doc.status)&&(user.role==='admin'||doc.owner_id===user.id)).map(doc=><option key={doc.id} value={doc.id}>{doc.name}</option>)}</select>
      <Button disabled={!flow.id||!documentId||busy} onClick={()=>void mutate(async()=>{await api('/workflows/'+flow.id+'/run/'+documentId,{method:'POST'});runs.refresh();setNotice(t('Exécution enregistrée.','Run recorded.'))})}><Play size={15}/>{t('Exécuter la version enregistrée','Run saved version')}</Button></div>
    </Panel>}
    <Panel title={t('Exécutions','Runs')}>{runs.data?.length? runs.data.map(run=><details key={run.id}><summary><span>{run.id.slice(0,8)} · v{run.version} · {dateText(run.created_at,lang)}</span><Badge value={run.status}/></summary>
      <Link className="text-link" to={'/review/'+run.document_id}>{t('Ouvrir la pièce','Open document')}</Link>
      {Object.entries(run.steps).map(([key,item])=><div className="line" key={key}><span>{key} · {item.reason??item.state}</span>{item.artifact&&<Button onClick={()=>void mutate(()=>download('/workflows/runs/'+run.id+'/artifacts/'+item.artifact,item.artifact!))}>{item.artifact}</Button>}</div>)}
      {run.status==='failed'&&canEdit&&<Button disabled={busy} onClick={()=>void mutate(async()=>{await api('/workflows/runs/'+run.id+'/retry',{method:'POST'});runs.refresh()})}>{t('Réessayer','Retry')}</Button>}</details>):<Empty title={t('Aucune exécution enregistrée','No recorded runs')}/>}</Panel>
  </>
}
