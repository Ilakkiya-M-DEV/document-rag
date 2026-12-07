import { deleteRequest, getJson, postForm, postRequest } from './api/apiClient'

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
