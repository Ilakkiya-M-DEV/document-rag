import ConnectionStatus from './components/ConnectionStatus'
import DocumentManager from './components/DocumentManager'

export default function App() {
  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Document RAG Assistant home">
          <span className="brand__mark" aria-hidden="true">D</span>
          <span>papertrail<span className="brand__period">.</span></span>
        </a>
        <span className="stage-label">STAGE 01 <span>·</span> FOUNDATION</span>
      </header>

      <section className="hero">
        <p className="eyebrow"><span /> YOUR DOCUMENTS, IN CONVERSATION</p>
        <h1>A clearer way to<br /><em>find what matters.</em></h1>
        <p className="hero__copy">Your personal workspace for asking better questions of the documents you trust. The foundation is ready; the rest comes together one step at a time.</p>
        <ConnectionStatus />
      </section>

      <DocumentManager />

      <footer className="footer"><span>BUILT FOR CURIOSITY</span><span>LOCAL &amp; PRIVATE <i /></span></footer>
    </main>
  )
}
