/** Charge bornée d'une instance DocuFlow autorisée, avec résumé JSON k6. */
import http from 'k6/http'
import { check, sleep } from 'k6'

const base = (__ENV.DOCUFLOW_API_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')
const duration = __ENV.K6_DURATION || '15s'
const vus = Number(__ENV.K6_VUS || 3)
const report = __ENV.K6_REPORT || 'data/evaluation/k6.json'

export const options = {
  vus,
  duration,
  summaryTrendStats: ['avg','med','min','max','p(90)','p(95)','p(99)'],
  thresholds: {http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<1500'], checks: ['rate>0.99']},
}

/** Obtient un jeton et choisit les endpoints documentaires en lecture seule. */
export function setup() {
  const username = __ENV.DOCUFLOW_TEST_USERNAME
  if (!username || !__ENV.DOCUFLOW_TEST_PASSWORD) throw new Error('Configurer les identifiants du compte de test.')
  const login = http.post(base + '/api/auth/login', {username, password:__ENV.DOCUFLOW_TEST_PASSWORD},
    {tags:{name:'auth.login'}})
  if (login.status !== 200) throw new Error('Authentification de test refusée : HTTP '+login.status)
  return { authorization: 'Bearer '+login.json('access_token') }
}

/** Exerce la liste, l'analytique et la recherche lexicale du périmètre de test. */
export default function (state) {
  const headers = {Authorization:state.authorization,'Content-Type':'application/json'}
  const requests = http.batch([
    ['GET', base+'/api/documents?limit=10', null, {headers,tags:{name:'documents.list'}}],
    ['GET', base+'/api/analytics', null, {headers,tags:{name:'analytics'}}],
    ['POST', base+'/api/search',JSON.stringify({query:'invoice',semantic:false,limit:5}),{headers,tags:{name:'search.lexical'}}],
  ])
  for (const response of requests) check(response, {'HTTP 200': item=>item.status===200})
  sleep(.1)
}

/** Produit les métriques brutes et un état calculé à partir des seuils. */
export function handleSummary(data) {
  const latency = data.metrics.http_req_duration?.values || {}
  const requests = data.metrics.http_reqs?.values || {}
  const failure = data.metrics.http_req_failed?.values || {}
  const thresholds = Object.fromEntries(Object.entries(data.metrics).flatMap(([metric, value])=>
    Object.entries(value.thresholds || {}).map(([key,response])=>[metric+' '+key,response.ok])))
  const output = {
    status:Object.values(thresholds).every(Boolean) && requests.count ? 'passed' : 'failed',
    profile:{vus,duration,endpoints:['documents.list','analytics','search.lexical']},
    measurements:{requests:requests.count,requests_per_second:requests.rate,error_rate:failure.rate,
      p95_ms:latency['p(95)'],p99_ms:latency['p(99)'],avg_ms:latency.avg},
    thresholds, metrics:data.metrics,
  }
  return {[report]:JSON.stringify(output,null,2),stdout:JSON.stringify(output.measurements)+'\n'}
}
