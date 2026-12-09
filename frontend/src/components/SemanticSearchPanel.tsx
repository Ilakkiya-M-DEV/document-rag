import { useEffect, useState, type FormEvent } from 'react'
import { ApiError } from '../services/api/apiClient'
import {
  searchDocument,
  type DocumentMetadata,
  type SemanticSearchResponse,
} from '../services/documentService'

interface SemanticSearchPanelProps {
  documents: DocumentMetadata[]
  disabled?: boolean
}

const MAX_TOP_K = 20
const MAX_QUERY_LENGTH = 2_000

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message
  return 'Semantic search failed. Check that the backend is running and try again.'
}

function pageDescription(result: SemanticSearchResponse['results'][number]): string {
  if (result.page_start === null) return 'TXT source'
  if (result.page_start === result.page_end) return `Page ${result.page_start}`
  return `Pages ${result.page_start}–${result.page_end}`
}

export default function SemanticSearchPanel({
  documents,
  disabled = false,
}: SemanticSearchPanelProps) {
  const [documentId, setDocumentId] = useState('')
  const [query, setQuery] = useState('')
  const [topK, setTopK] = useState('5')
  const [result, setResult] = useState<SemanticSearchResponse | null>(null)
  const [isSearching, setIsSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (documentId && !documents.some((document) => document.document_id === documentId)) {
      setDocumentId('')
      setResult(null)
      setError(null)
    }
  }, [documentId, documents])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const numericTopK = Number(topK)
    if (!documentId) {
      setError('Select a document to search.')
      return
    }
    if (!query.trim()) {
      setError('Enter a question to search this document.')
      return
    }
    if (query.length > MAX_QUERY_LENGTH) {
      setError(`Questions must be ${MAX_QUERY_LENGTH} characters or fewer.`)
      return
    }
    if (!Number.isInteger(numericTopK) || numericTopK < 1 || numericTopK > MAX_TOP_K) {
      setError(`Top-K must be a whole number from 1 to ${MAX_TOP_K}.`)
      return
    }

    setIsSearching(true)
    setError(null)
    setResult(null)
    try {
      setResult(await searchDocument(documentId, { query, top_k: numericTopK }))
    } catch (requestError: unknown) {
      setError(errorMessage(requestError))
    } finally {
      setIsSearching(false)
    }
  }

  return (
    <section className="retrieval-panel" aria-labelledby="retrieval-title">
      <div className="documents-panel__heading">
        <div>
          <p className="eyebrow">SEARCH YOUR SOURCES</p>
          <h2 id="retrieval-title">Semantic retrieval</h2>
        </div>
      </div>

      {documents.length === 0 ? (
        <p className="documents-empty">Upload a document before searching its passages.</p>
      ) : (
        <form className="retrieval-form" noValidate onSubmit={(event) => void handleSubmit(event)}>
          <label htmlFor="search-document">Document</label>
          <select
            id="search-document"
            value={documentId}
            onChange={(event) => {
              setDocumentId(event.currentTarget.value)
              setResult(null)
              setError(null)
            }}
            disabled={disabled || isSearching}
          >
            <option value="">Select a document</option>
            {documents.map((document) => (
              <option key={document.document_id} value={document.document_id}>
                {document.original_filename}
              </option>
            ))}
          </select>

          <label htmlFor="search-query">Question</label>
          <textarea
            id="search-query"
            value={query}
            onChange={(event) => setQuery(event.currentTarget.value)}
            placeholder="What would you like to find in this document?"
            maxLength={MAX_QUERY_LENGTH}
            rows={3}
            disabled={disabled || isSearching}
          />
          <div className="retrieval-form__controls">
            <label htmlFor="search-top-k">Results (1–{MAX_TOP_K})</label>
            <input
              id="search-top-k"
              type="number"
              min={1}
              max={MAX_TOP_K}
              step={1}
              value={topK}
              onChange={(event) => setTopK(event.currentTarget.value)}
              disabled={disabled || isSearching}
            />
            <button type="submit" disabled={disabled || isSearching || documents.length === 0}>
              {isSearching ? 'Searching…' : 'Search passages'}
            </button>
          </div>
        </form>
      )}

      {error && <p className="documents-message documents-message--error" role="alert">{error}</p>}
      {isSearching && <p className="documents-empty" role="status">Searching document passages…</p>}
      {result && (
        <section className="retrieval-results" aria-labelledby="retrieval-results-title" aria-live="polite">
          <h3 id="retrieval-results-title">
            Retrieved passages <span>{result.result_count} / {result.requested_top_k}</span>
          </h3>
          <p className="retrieval-summary">
            {result.document_filename} · {result.embedding_model}@{result.model_revision.slice(0, 12)}
            <br />{result.collection_name} · raw {result.distance_metric} distance
          </p>
          {result.stale_references_skipped > 0 && (
            <p className="documents-message" role="status">
              Skipped {result.stale_references_skipped} stale vector reference(s) with no matching SQLite chunk.
            </p>
          )}
          {result.results.length === 0 ? (
            <p className="documents-empty">No passages were returned for this question.</p>
          ) : (
            <ol className="retrieval-list">
              {result.results.map((item, index) => (
                <li className="retrieval-card" key={item.embedding_id}>
                  <div className="retrieval-card__heading">
                    <strong>Rank {index + 1}</strong>
                    <span>{item.original_filename} · {pageDescription(item)} · Chunk {item.chunk_index + 1}</span>
                  </div>
                  <p>{item.text}</p>
                  <small>{result.distance_metric} distance: {item.distance.toFixed(6)}</small>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </section>
  )
}
