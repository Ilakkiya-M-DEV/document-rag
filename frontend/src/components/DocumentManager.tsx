import { useEffect, useState, type FormEvent, type ChangeEvent } from 'react'
import {
  deleteDocument,
  listDocuments,
  uploadDocument,
  generateDocumentChunks,
  getDocumentChunks,
  generateDocumentEmbeddings,
  getDocumentEmbeddings,
  getEmbeddingPreview,
  migrateDocumentEmbeddings,
  type ChunkListResponse,
  type EmbeddingBatchSummary,
  type EmbeddingInspectionResponse,
  type EmbeddingVectorPreview,
  type EmbeddingMigrationReport,
  type DocumentMetadata,
} from '../services/documentService'
import { ApiError } from '../services/api/apiClient'
import SemanticSearchPanel from './SemanticSearchPanel'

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
  const [embeddingSummary, setEmbeddingSummary] = useState<EmbeddingBatchSummary | null>(null)
  const [embeddingList, setEmbeddingList] = useState<EmbeddingInspectionResponse | null>(null)
  const [embeddingPreview, setEmbeddingPreview] = useState<EmbeddingVectorPreview | null>(null)
  const [isEmbedding, setIsEmbedding] = useState(false)
  const [isMigrating, setIsMigrating] = useState(false)
  const [migrationReport, setMigrationReport] = useState<EmbeddingMigrationReport | null>(null)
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
      setEmbeddingSummary(null)
      setEmbeddingList(null)
      setEmbeddingPreview(null)
      setMigrationReport(null)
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
        setEmbeddingSummary(null)
        setEmbeddingList(null)
        setEmbeddingPreview(null)
        setMigrationReport(null)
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
      if (action === 'generate') {
        setEmbeddingSummary(null)
        setEmbeddingList(null)
        setEmbeddingPreview(null)
      }
    } catch (requestError: unknown) {
      setChunkResult(null)
      setError(describeError(requestError, action === 'generate' ? 'Chunk generation' : 'Chunk inspection'))
    } finally {
      setIsChunking(false)
    }
  }

  async function handleEmbeddingAction(action: 'generate' | 'inspect') {
    if (!selectedDocumentId) return
    setIsEmbedding(true)
    setError(null)
    setNotice(null)
    setEmbeddingPreview(null)
    try {
      if (action === 'generate') {
        setEmbeddingSummary(await generateDocumentEmbeddings(selectedDocumentId))
      }
      const result = await getDocumentEmbeddings(selectedDocumentId)
      setEmbeddingSummary(result.summary)
      setEmbeddingList(result)
      setMigrationReport(null)
    } catch (requestError: unknown) {
      setEmbeddingSummary(null)
      setEmbeddingList(null)
      setError(describeError(
        requestError,
        action === 'generate' ? 'Embedding generation' : 'Embedding inspection',
      ))
    } finally {
      setIsEmbedding(false)
    }
  }

  async function handleMigration() {
    if (!selectedDocumentId) return
    setIsMigrating(true)
    setError(null)
    try {
      const report = await migrateDocumentEmbeddings(selectedDocumentId)
      const inspection = await getDocumentEmbeddings(selectedDocumentId)
      setMigrationReport(report)
      setEmbeddingSummary(inspection.summary)
      setEmbeddingList(inspection)
    } catch (requestError: unknown) {
      setError(describeError(requestError, 'Embedding migration'))
    } finally {
      setIsMigrating(false)
    }
  }

  async function handleEmbeddingPreview(embeddingId: string) {
    if (!selectedDocumentId) return
    setError(null)
    try {
      setEmbeddingPreview(await getEmbeddingPreview(selectedDocumentId, embeddingId))
    } catch (requestError: unknown) {
      setEmbeddingPreview(null)
      setError(describeError(requestError, 'Embedding preview'))
    }
  }

  return (
    <>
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
                disabled={deletingId !== null || isUploading || isEmbedding || isChunking || isMigrating}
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
              setEmbeddingSummary(null)
              setEmbeddingList(null)
              setEmbeddingPreview(null)
              setMigrationReport(null)
              setError(null)
            }}
            disabled={isChunking || isEmbedding || isMigrating}
          >
            <option value="">Select a document</option>
            {documents.map((document) => (
              <option key={document.document_id} value={document.document_id}>
                {document.original_filename}
              </option>
            ))}
          </select>
          <div className="chunk-controls__actions">
            <button type="button" disabled={!selectedDocumentId || isChunking || isEmbedding || isMigrating} onClick={() => void handleChunkAction('generate')}>
              {isChunking ? 'Processing...' : 'Generate chunks'}
            </button>
            <button type="button" disabled={!selectedDocumentId || isChunking || isEmbedding || isMigrating} onClick={() => void handleChunkAction('inspect')}>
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

      {documents.length > 0 && selectedDocumentId && (
        <div className="embedding-controls">
          <h3>Embedding inspection</h3>
          <div className="chunk-controls__actions">
            <button type="button" disabled={isEmbedding || isChunking || isMigrating} onClick={() => void handleEmbeddingAction('generate')}>
              {isEmbedding ? 'Generating...' : 'Generate embeddings'}
            </button>
            <button type="button" disabled={isEmbedding || isChunking || isMigrating} onClick={() => void handleEmbeddingAction('inspect')}>
              Inspect saved embeddings
            </button>
          </div>
        </div>
      )}

      {embeddingSummary && (
        <section className="embedding-results" aria-labelledby="embeddings-title" aria-live="polite">
          <h3 id="embeddings-title">Embeddings <span>{embeddingSummary.embedding_count}</span></h3>
          <p className="embedding-summary">
            {embeddingSummary.processing_status} · {embeddingSummary.chunks_processed} chunks · {embeddingSummary.embedding_model}@{embeddingSummary.model_revision.slice(0, 12)}
            {embeddingSummary.embedding_dimension !== null && ` · ${embeddingSummary.embedding_dimension} dimensions`}
            {embeddingSummary.max_seq_length !== null && ` · ${embeddingSummary.max_seq_length} max sequence tokens`}
            {embeddingSummary.sentence_transformers_version && ` · sentence-transformers ${embeddingSummary.sentence_transformers_version}`}
            {embeddingSummary.transformers_version && ` · transformers ${embeddingSummary.transformers_version}`}
            {embeddingSummary.torch_version && ` · torch ${embeddingSummary.torch_version}`}
          </p>
          <p className="embedding-summary" data-testid="vector-storage-summary">
            Vector storage: {embeddingSummary.vector_storage_status} · {embeddingSummary.stored_embedding_count} records for this document · {embeddingSummary.collection_record_count} in collection · {embeddingSummary.distance_metric}
            {embeddingSummary.collection_name && ` · ${embeddingSummary.collection_name}`}
          </p>
          <button type="button" disabled={isMigrating || isEmbedding || isChunking} onClick={() => void handleMigration()}>
            {isMigrating ? 'Importing legacy vectors...' : 'Import legacy JSON embeddings'}
          </button>
          {migrationReport && (
            <p role="status" data-testid="migration-report">
              Migration: {migrationReport.imported_count} imported, {migrationReport.skipped_count} skipped, {migrationReport.failed_count} failed.
            </p>
          )}
          {embeddingList && embeddingList.embeddings.length > 0 && (
            <ul className="embedding-list" aria-label="Generated embeddings">
              {embeddingList.embeddings.map((embedding) => (
                <li key={embedding.embedding_id}>
                  <span>Chunk {embedding.chunk_index + 1} · {embedding.original_filename}</span>
                  <button type="button" onClick={() => void handleEmbeddingPreview(embedding.embedding_id)}>
                    Preview vector
                  </button>
                </li>
              ))}
            </ul>
          )}
          {embeddingPreview && (
            <p className="vector-preview" role="status">
              Chunk {embeddingPreview.embedding.chunk_index + 1}: {embeddingPreview.chunk_text}
              <br />{embeddingPreview.vector_dimension} values · first {embeddingPreview.vector_preview.length}: [{embeddingPreview.vector_preview.map((value) => value.toFixed(4)).join(', ')}]
            </p>
          )}
        </section>
      )}
    </section>
    <SemanticSearchPanel
      documents={documents}
      disabled={isLoading || isUploading || deletingId !== null || isChunking || isEmbedding || isMigrating}
    />
    </>
  )
}
