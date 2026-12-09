import { deleteRequest, getJson, postForm, postJson, postRequest } from './api/apiClient'

export interface DocumentMetadata {
  document_id: string
  original_filename: string
  file_type: 'pdf' | 'txt'
  file_size: number
  uploaded_at: string
  processing_status: 'completed'
  page_count: number | null
  extraction_status: 'completed'
}

export interface ChunkMetadata {
  chunk_id: string
  document_id: string
  chunk_index: number
  page_number: number | null
  page_start: number | null
  page_end: number | null
  text: string
  token_count: number
  original_filename: string
}

export interface ChunkListResponse {
  document_id: string
  chunking_status: 'not_started' | 'processing' | 'completed' | 'failed'
  total_chunks: number
  chunks: ChunkMetadata[]
}

export interface EmbeddingBatchSummary {
  document_id: string
  chunks_processed: number
  embedding_count: number
  embedding_model: string
  model_revision: string
  embedding_dimension: number | null
  max_seq_length: number | null
  sentence_transformers_version: string | null
  transformers_version: string | null
  torch_version: string | null
  truncated_chunk_count: number
  processing_status: 'not_started' | 'completed' | 'partial'
  vector_storage_status: 'empty' | 'ready' | 'partial'
  collection_name: string | null
  stored_embedding_count: number
  collection_record_count: number
  distance_metric: string
}

export interface EmbeddingMetadata {
  embedding_id: string
  chunk_id: string
  document_id: string
  chunk_index: number
  page_number: number | null
  page_start: number | null
  page_end: number | null
  original_filename: string
  embedding_model: string
  model_revision: string | null
  embedding_dimension: number
  max_seq_length: number
  sentence_transformers_version: string | null
  transformers_version: string | null
  torch_version: string | null
  token_count: number
  generated_at: string
}

export interface EmbeddingInspectionResponse {
  summary: EmbeddingBatchSummary
  embeddings: EmbeddingMetadata[]
  storage: VectorStorageSummary
}

export interface VectorStorageSummary {
  status: 'empty' | 'ready' | 'partial'
  collection_name: string | null
  stored_embedding_count: number
  collection_record_count: number
  embedding_model: string | null
  model_revision: string | null
  embedding_dimension: number | null
  distance_metric: string
}

export interface EmbeddingMigrationReport {
  document_id: string
  imported_count: number
  skipped_count: number
  failed_count: number
  issues: { embedding_id: string | null; reason: string }[]
}

export interface EmbeddingVectorPreview {
  embedding: EmbeddingMetadata
  chunk_text: string
  vector_dimension: number
  vector_preview: number[]
}

export interface SemanticSearchRequest {
  query: string
  top_k: number
}

export interface SemanticSearchResult {
  embedding_id: string
  document_id: string
  chunk_id: string
  chunk_index: number
  page_number: number | null
  page_start: number | null
  page_end: number | null
  original_filename: string
  text: string
  distance: number
}

export interface SemanticSearchResponse {
  query: string
  document_id: string
  document_filename: string
  embedding_model: string
  model_revision: string
  collection_name: string
  distance_metric: 'cosine' | 'l2' | 'ip' | string
  requested_top_k: number
  result_count: number
  stale_references_skipped: number
  results: SemanticSearchResult[]
}

export async function uploadDocument(file: File): Promise<DocumentMetadata> {
  const formData = new FormData()
  formData.append('file', file)
  return postForm<DocumentMetadata>('/api/documents/upload', formData)
}

export function listDocuments(): Promise<DocumentMetadata[]> {
  return getJson<DocumentMetadata[]>('/api/documents')
}

export function deleteDocument(documentId: string): Promise<void> {
  return deleteRequest(`/api/documents/${encodeURIComponent(documentId)}`)
}

export function generateDocumentChunks(documentId: string): Promise<ChunkListResponse> {
  return postRequest<ChunkListResponse>(`/api/documents/${encodeURIComponent(documentId)}/chunk`)
}

export function getDocumentChunks(documentId: string): Promise<ChunkListResponse> {
  return getJson<ChunkListResponse>(
    `/api/documents/${encodeURIComponent(documentId)}/chunks`,
  )
}

export function generateDocumentEmbeddings(documentId: string): Promise<EmbeddingBatchSummary> {
  return postRequest<EmbeddingBatchSummary>(
    `/api/documents/${encodeURIComponent(documentId)}/embeddings`,
  )
}

export function getDocumentEmbeddings(documentId: string): Promise<EmbeddingInspectionResponse> {
  return getJson<EmbeddingInspectionResponse>(
    `/api/documents/${encodeURIComponent(documentId)}/embeddings`,
  )
}

export function getEmbeddingPreview(
  documentId: string,
  embeddingId: string,
): Promise<EmbeddingVectorPreview> {
  return getJson<EmbeddingVectorPreview>(
    `/api/documents/${encodeURIComponent(documentId)}/embeddings/${encodeURIComponent(embeddingId)}`,
  )
}

export function migrateDocumentEmbeddings(documentId: string): Promise<EmbeddingMigrationReport> {
  return postRequest<EmbeddingMigrationReport>(
    `/api/documents/${encodeURIComponent(documentId)}/embeddings/migrate`,
  )
}

export function searchDocument(
  documentId: string,
  request: SemanticSearchRequest,
): Promise<SemanticSearchResponse> {
  return postJson<SemanticSearchResponse, SemanticSearchRequest>(
    `/api/documents/${encodeURIComponent(documentId)}/search`,
    request,
  )
}
