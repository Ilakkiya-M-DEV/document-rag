import { deleteRequest, getJson, postForm } from './api/apiClient'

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
