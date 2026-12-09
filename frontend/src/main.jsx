import React,{useEffect,useState,useMemo} from 'react'
import {createRoot} from 'react-dom/client'
import {ReactFlow,Background,Controls,MiniMap,MarkerType,Handle,Position} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import './style.css'

const labels={SUCCESS:'완료',FAILED:'실패',BLOCKED:'차단',PENDING:'대기',RUNNING:'진행'}
const colors={SUCCESS:'#15916b',FAILED:'#d44f57',BLOCKED:'#bd851d',PENDING:'#74849b',RUNNING:'#3676cf'}
async function api(url,options) {
  const res=await fetch(url,options)
  if(!res.ok) throw new Error('API 요청 실패: '+res.status)
  return res.json()
}
function StageNode({data,selected}){
  return <div className={'stage '+(selected?'selected':'')} style={{'--status':colors[data.status]}}>
    <Handle type="target" position={Position.Left}/>
    <div className="stage-state"><span className="dot"/>{labels[data.status]}{data.derived?' · 추론':''}</div>
    <strong>{data.label}</strong><small>{data.id.toUpperCase()}</small>
    <Handle type="source" position={Position.Right}/>
  </div>
}
const nodeTypes={stage:StageNode}
function App(){
  const [scenarios,setScenarios]=useState([]),[scenario,setScenario]=useState('cascade')
  const [run,setRun]=useState(null),[selected,setSelected]=useState(null),[history,setHistory]=useState([])
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const result=run?.result
  const node=result?.nodes.find(n=>n.id===selected)
  const failure=result?.failures.find(f=>f.stage===selected)
  async function refresh(){setHistory(await api('/api/runs'))}
  async function execute(id){
    setBusy(true);setError('')
    try{
      const value=await api('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:id})})
      setRun(value);setSelected(value.result.first_failure||'request');await refresh()
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  async function openRun(id){
    setBusy(true);setError('')
    try{const value=await api('/api/runs/'+id);setRun(value);setScenario(value.scenario);setSelected(value.result.first_failure||'request')}
    catch(e){setError(e.message)}finally{setBusy(false)}
  }
  useEffect(()=>{api('/api/scenarios').then(setScenarios).catch(e=>setError(e.message));execute('cascade')},[])
  const nodes=useMemo(()=>{
    const stages=(result?.nodes||[]).map(n=>({id:n.id,type:'stage',position:{x:n.x,y:n.y},data:n,selected:n.id===selected,draggable:false}))
    const causes=(result?.failures||[]).map(f=>{
      const stage=result.nodes.find(n=>n.id===f.stage)
      return {id:'cause-'+f.stage,position:{x:stage.x,y:stage.y+(stage.id==='recipe'?125:-125)},data:{stage:f.stage,label:'원인 후보 · '+f.candidate.cause,status:f.candidate.known?'RUNNING':'PENDING'},sourcePosition:stage.id==='recipe'?Position.Top:Position.Bottom,draggable:false,style:{width:155,fontSize:11,background:'#f4efff',border:'1px dashed #8266c5',color:'#563d8d',borderRadius:8,padding:10}}
    })
    return [...stages,...causes]
  },[result,selected])
  const edges=useMemo(()=>{const flow=(result?.edges||[]).map(e=>{
    const target=result.nodes.find(n=>n.id===e.target)
    const blocked=target.status==='BLOCKED'
    const color=blocked?'#bd851d':'#8c9db2'
    return {...e,id:e.source+'-'+e.target,type:'smoothstep',animated:false,style:{stroke:color,strokeWidth:2,strokeDasharray:blocked?'6 5':undefined},markerEnd:{type:MarkerType.ArrowClosed,color}}
  })
    const causes=(result?.failures||[]).map(f=>({id:'cause-edge-'+f.stage,source:'cause-'+f.stage,target:f.stage,type:'smoothstep',label:'후보',style:{stroke:'#8266c5',strokeDasharray:'4 4',strokeWidth:1.5},markerEnd:{type:MarkerType.ArrowClosed,color:'#8266c5'}}))
    return [...flow,...causes]
  },[result])
  const stageName=id=>result?.nodes.find(n=>n.id===id)?.label||id
  return <div className="shell">
    <aside><div className="brand"><span>◈</span> OPC FLOW<small>INTELLIGENCE / PoC</small></div><p className="nav active">▦ 공정 분석</p><p className="muted sidebar-label">최근 분석 이력</p>
      <div className="history">{history.map(h=><button disabled={busy} className={run?.id===h.id?'current':''} key={h.id} onClick={()=>openRun(h.id)}>{scenarios.find(s=>s.id===h.scenario)?.label||h.scenario}<small>{new Date(h.created).toLocaleString('ko-KR')}</small></button>)}</div>
      <footer>MOCK 환경 · 실제 공정 미연동</footer>
    </aside>
    <main><header><div><div className="eyebrow">OPERATIONS / DIAGNOSTICS</div><h1>OPC 공정 오류 분석</h1><p>최초 실패부터 영향 범위, 대응 순서까지 한 화면에서 확인합니다.</p></div><div className="synthetic">● 합성 데이터 전용</div></header>
      <section className="toolbar"><label>시연 시나리오 <select value={scenario} onChange={e=>setScenario(e.target.value)} disabled={busy}>{scenarios.map(s=><option key={s.id} value={s.id}>{s.label}</option>)}</select></label><button className="primary" disabled={busy} onClick={()=>execute(scenario)}>{busy?'분석 중…':'▶ 분석 실행'}</button><span className="muted">{result?.job_id}</span></section>
      {error&&<div role="alert" className="error">{error} · FastAPI 서버 실행 상태를 확인하세요.</div>}
      {result&&<><section className="metrics">
        <div><small>최초 관측 실패</small><strong>{result.first_failure?stageName(result.first_failure):'없음'}</strong></div>
        <div><small>관측 실패 단계</small><strong className="red">{result.failures.length}<span>건</span></strong></div>
        <div><small>차단된 후속 단계</small><strong className="amber">{result.blocked.length}<span>건</span></strong></div>
        <div><small>재개 판단</small><strong>{result.decision==='REVIEW'?'검토 필요':result.decision==='CANDIDATE'?'후보 제안':'해당 없음'}</strong></div>
      </section>
      <section className="workspace"><article className="panel flow"><div className="panel-head"><div><h2>공정 의존성 그래프</h2><small>노드를 선택하면 근거와 대응 방법이 표시됩니다.</small></div><span className="muted">DAG · NetworkX</span></div>
        <div className="graph"><ReactFlow key={run.id} nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodeClick={(_,n)=>setSelected(n.data.stage||n.id)} fitView fitViewOptions={{padding:.17}} minZoom={.25} maxZoom={2} nodesConnectable={false} nodesDraggable={false} proOptions={{hideAttribution:false}}><Background gap={20} color="#dce5ee"/><Controls showInteractive={false}/><MiniMap nodeColor={n=>colors[n.data.status]} pannable zoomable/></ReactFlow></div>
        <div className="legend">{Object.entries(labels).map(([k,v])=><span key={k}><i style={{background:colors[k]}}/>{v}</span>)}<span>황색 점선 = 차단된 단계 · 보라색 점선 = 원인 후보 관계</span></div>
      </article><article className="panel detail"><div className="panel-head"><div><h2>단계 상세</h2><small>{node?.label||'노드를 선택하세요'}</small></div>{node&&<span style={{color:colors[node.status]}}>{labels[node.status]}</span>}</div>
        {node&&<div className="details-body">
          {failure?<><h3>원인 후보</h3><p className="cause">{failure.candidate.cause}</p><p>{failure.explanation}</p><h3>구조적 영향 범위</h3><div className="tags">{failure.impact.length?failure.impact.map(id=><span key={id}>{stageName(id)}</span>):'후속 단계 없음'}</div><h3>재개 후보</h3><p>{failure.restart?stageName(failure.restart)+' · 담당자 검토 필요':'판단 보류 · 추가 근거 필요'}</p><h3>관련 문서</h3>{failure.documents.length?failure.documents.map(d=><div className="document" key={d.id}><b>{d.title}</b><small>{d.id} / 합성</small><p>{d.excerpt}</p></div>):<p>관련 근거 문서 없음</p>}</>:<><h3>관측 상태</h3><p>{labels[node.observed_status]}{node.derived?' · 상위 실패로 차단 추론':''}</p>{node.blocked_by.length>0&&<p>상위 실패: {node.blocked_by.map(stageName).join(', ')}</p>}</>}
          <h3>분석 근거 로그</h3>{node.logs.length?node.logs.map(l=><div className="log" key={l.id}><small>{l.time} · {l.id} · {l.status}</small><b>{l.code||'—'}</b><p>{l.message}</p></div>):<p>관측 로그 없음</p>}
        </div>}</article></section>
      <section className="panel priorities"><div className="panel-head"><div><h2>해결 우선순위</h2><small>구조적 영향 범위 및 관측 시각 기반 · 실제 원인 확정 아님</small></div></div>
        {result.failures.length?<div className="table-wrap"><table><thead><tr><th>순위</th><th>실패 단계</th><th>오류 코드</th><th>영향 범위</th><th>재개 후보</th></tr></thead><tbody>{result.failures.map(f=><tr key={f.stage} onClick={()=>setSelected(f.stage)}><td>{f.priority}</td><td><button className="link" onClick={()=>setSelected(f.stage)}>{stageName(f.stage)}</button></td><td><code>{f.code}</code></td><td>{f.impact.length}개 단계</td><td>{f.restart?stageName(f.restart):'판단 보류'}</td></tr>)}</tbody></table></div>:<p className="empty">관측된 실패가 없습니다.</p>}</section>
      <p className="disclaimer">이 화면은 합성 데이터와 규칙 기반 설명으로 구성된 PoC입니다. 실제 LLM/RAG 연결, 운영 승인 및 재실행은 수행하지 않습니다.</p></>}
    </main>
  </div>
}
createRoot(document.getElementById('root')).render(<App/>)
