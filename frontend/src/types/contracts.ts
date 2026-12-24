/** Contrats partagés avec les routes FastAPI. */
export type User = {id: string; username: string; role: 'admin' | 'operator' | 'reviewer'}
export type Box = [number, number, number, number]
export type Proof = {page: number; box: Box; excerpt: string; ocr_confidence: number | null; provider: string}
export type Page = {number: number; text: string; blocks: {text: string; box: Box; confidence: number | null}[]; ocr: Record<string, unknown>; errors: string[]}
export type Flag = {code: string; field: string | null; detail: string}
export type Doc = {
  id: string; name: string; owner_id: string; status: string; kind: string; collection: string; mode: string;
  synthetic: boolean; archived: boolean; attempt: number; created_at: string; updated_at: string; review_note: string;
  pages: Page[]; fields: Record<string, unknown>; evidence: Record<string, {support: string; references: Proof[]}>;
  flags: Flag[]; errors: {message: string; attempt: number; page?: number}[]; timings: Record<string, number>;
  providers: Record<string, unknown>;
}
export type Batch = {id: string; created_at: string; documents: Doc[]; errors: {name: string; error: string}[]; dispatch_pending?: number}
export type Audit = {id: string; event: string; actor: string; document_id: string | null; created_at: string; detail: Record<string, unknown>}
export type Stats = {
  documents: number; completed: number; pending_review: number; average_ms: number | null; synthetic: number;
  status: Record<string, number>; kinds: Record<string, number>; throughput: {day: string; count: number}[];
  coverage: number | null; verified_fields: number; measured_fields: number; estimated_saved_seconds: number; baseline_seconds: number;
  corrections: number; approved_totals: Record<string, string>; latencies_ms: Record<string, number>;
  workflows: Record<string, number>; providers: {name: string; status: string; count: number; total: number}[];
}
export type Models = {
  settings: {ocr_provider: string; ocr_profile: string; ocr_languages: string; llm_model: string; embedding_model: string; similarity_threshold: number; baseline_seconds: number};
  queue: string; private_mode: boolean; smtp_configured: boolean; llm_ready: boolean; embedding_ready: boolean;
  tesseract: {ready: boolean; version?: string; languages: string[]; missing_languages: string[]; reason?: string};
  paddle: {ready: boolean; version?: string; language?: string; reason?: string};
  layout: {ready: boolean; model?: string; version?: string; reason?: string};
  ollama: {reachable: boolean; models: Record<string, string>};
}
export type Hit = {document_id: string; name: string; page: number; excerpt: string; match: string; offset: number}
export type SearchResult = {hits: Hit[]; mode: string; status?: string; citations?: Hit[]; answer?: string; llm_model?: string}
export type FlowNode = {id: string; type: string; label: string; x: number; y: number; format?: string; kind?: string | null; url?: string | null}
export type FlowEdge = {source: string; target: string; branch: string}
export type Flow = {id?: string; version?: number; name: string; enabled: boolean; graph: {nodes: FlowNode[]; edges: FlowEdge[]}}
export type Run = {id: string; document_id: string; workflow_id: string; version: number; status: string; steps: Record<string, {state: string; reason?: string; artifact?: string}>; created_at: string}
