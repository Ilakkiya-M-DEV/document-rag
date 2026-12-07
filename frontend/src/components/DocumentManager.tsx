import { useEffect, useState, type FormEvent, type ChangeEvent } from 'react'
import {
  deleteDocument,
  listDocuments,
  uploadDocument,
  generateDocumentChunks,
  getDocumentChunks,
  type ChunkListResponse,
  type DocumentMetadata,
} from '../services/documentService'
import { ApiError } from '../services/api/apiClient'

function describeError(error: unknown, action: string): string {
  if (error instanceof ApiError) return error.message
  return `${action} failed. Check that the backend is running and try again.`
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function DocumentManager() {
  const [documents, setDocuments] = useState<DocumentMetadata[]>([])
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [hasLoadedList, setHasLoadedList] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [selectedDocumentId, setSelectedDocumentId] = useState('')
  const [chunkResult, setChunkResult] = useState<ChunkListResponse | null>(null)
  const [isChunking, setIsChunking] = useState(false)
  const [inputKey, setInputKey] = useState(0)

  useEffect(() => {
    let active = true
    listDocuments()
      .then((items) => {
        if (active) {
          setDocuments(items)
          setHasLoadedList(true)
        }
      })
      .catch((requestError: unknown) => {
        if (active) setError(describeError(requestError, 'Loading documents'))
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.currentTarget.files?.[0] ?? null)
    setError(null)
    setNotice(null)
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedFile) {
      setError('Choose a PDF or TXT file to upload.')
      return
    }

    setIsUploading(true)
    setError(null)
    setNotice(null)
    try {
      const uploaded = await uploadDocument(selectedFile)
      setDocuments((current) => [uploaded, ...current])
      setSelectedDocumentId(uploaded.document_id)
      setChunkResult(null)
      setNotice(`Uploaded ${uploaded.original_filename}.`)
      setSelectedFile(null)
      setInputKey((current) => current + 1)
    } catch (requestError: unknown) {
      setError(describeError(requestError, 'Upload'))
    } finally {
      setIsUploading(false)
    }
  }

  async function handleDelete(document: DocumentMetadata) {
    setDeletingId(document.document_id)
    setError(null)
    setNotice(null)
    try {
      await deleteDocument(document.document_id)
      setDocuments((current) => current.filter(
        (item) => item.document_id !== document.document_id,
      ))
      if (selectedDocumentId === document.document_id) {
        setSelectedDocumentId('')
        setChunkResult(null)
      }
      setNotice(`Deleted ${document.original_filename}.`)
    } catch (requestError: unknown) {
      setError(describeError(requestError, 'Delete'))
    } finally {
      setDeletingId(null)
    }
  }

  async function handleChunkAction(action: 'generate' | 'inspect') {
    if (!selectedDocumentId) return
    setIsChunking(true)
    setError(null)
    setNotice(null)
    try {
      const result = action === 'generate'
        ? await generateDocumentChunks(selectedDocumentId)
        : await getDocumentChunks(selectedDocumentId)
      setChunkResult(result)
    } catch (requestError: unknown) {
      setChunkResult(null)
      setError(describeError(requestError, action === 'generate' ? 'Chunk generation' : 'Chunk inspection'))
    } finally {
      setIsChunking(false)
    }
  }

  return (
    <section className="documents-panel" aria-labelledby="documents-title">
      <div className="documents-panel__heading">
        <div>
          <p className="eyebrow">YOUR LIBRARY</p>
          <h2 id="documents-title">Documents</h2>
        </div>
        <span className="document-count">{documents.length.toString().padStart(2, '0')}</span>
      </div>

      <form className="upload-form" onSubmit={handleUpload}>
        <label htmlFor="document-file">Add a PDF or TXT file</label>
        <div className="upload-form__controls">
          <input
            key={inputKey}
            id="document-file"
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={handleFileChange}
            disabled={isUploading}
          />
          <button type="submit" disabled={isUploading}>
            {isUploading ? 'Uploading...' : 'Upload document'}
          </button>
        </div>
      </form>

      {error && <p className="documents-message documents-message--error" role="alert">{error}</p>}
      {notice && <p className="documents-message documents-message--success" role="status">{notice}</p>}

      {isLoading ? (
        <p className="documents-empty" role="status">Loading documents...</p>
      ) : documents.length === 0 && hasLoadedList ? (
        <p className="documents-empty">Your library is empty. Add a PDF or TXT to get started.</p>
      ) : documents.length > 0 ? (
        <ul className="document-list" aria-label="Uploaded documents">
          {documents.map((document) => (
            <li className="document-row" key={document.document_id}>
              <div className="document-row__icon" aria-hidden="true">
                {document.file_type.toUpperCase()}
              </div>
              <div className="document-row__details">
                <strong>{document.original_filename}</strong>
                <span>
                  {formatFileSize(document.file_size)}
                  {document.page_count !== null && ` · ${document.page_count} pages`}
                  {` · ${document.processing_status}`}
                </span>
              </div>
              <button
                className="document-row__delete"
                type="button"
                onClick={() => void handleDelete(document)}
                disabled={deletingId !== null || isUploading}
                aria-label={`Delete ${document.original_filename}`}
              >
                {deletingId === document.document_id ? 'Deleting...' : 'Delete'}
              </button>
            </li>
          ))}
        </ul>
      ) : null}

      {documents.length > 0 && (
        <div className="chunk-controls">
          <label htmlFor="chunk-document">Inspect document chunks</label>
          <select
            id="chunk-document"
            value={selectedDocumentId}
            onChange={(event) => {
              setSelectedDocumentId(event.currentTarget.value)
              setChunkResult(null)
              setError(null)
            }}
            disabled={isChunking}
          >
            <option value="">Select a document</option>
            {documents.map((document) => (
              <option key={document.document_id} value={document.document_id}>
                {document.original_filename}
              </option>
            ))}
          </select>
          <div className="chunk-controls__actions">
            <button type="button" disabled={!selectedDocumentId || isChunking} onClick={() => void handleChunkAction('generate')}>
              {isChunking ? 'Processing...' : 'Generate chunks'}
            </button>
            <button type="button" disabled={!selectedDocumentId || isChunking} onClick={() => void handleChunkAction('inspect')}>
              Inspect saved chunks
            </button>
          </div>
        </div>
      )}

      {chunkResult && (
        <section className="chunk-results" aria-labelledby="chunks-title" aria-live="polite">
          <h3 id="chunks-title">Generated chunks <span>{chunkResult.total_chunks}</span></h3>
          {chunkResult.chunking_status !== 'completed' ? (
            <p className="documents-empty">Chunk status: {chunkResult.chunking_status}</p>
          ) : chunkResult.chunks.length === 0 ? (
            <p className="documents-empty">No chunks have been generated yet.</p>
          ) : (
            <ol className="chunk-list">
              {chunkResult.chunks.map((chunk) => (
                <li className="chunk-card" key={chunk.chunk_id}>
                  <div className="chunk-card__heading">
                    <strong>Chunk {chunk.chunk_index + 1}</strong>
                    <span>
                      {chunk.page_start === null
                        ? 'TXT source'
                        : chunk.page_start === chunk.page_end
                          ? `Page ${chunk.page_start}`
                          : `Pages ${chunk.page_start}–${chunk.page_end}`}
                      {` · ${chunk.token_count} tokens`}
                    </span>
                  </div>
                  <p>{chunk.text}</p>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </section>
  )
}
