import { useState, useEffect } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'

interface ResumeType {
  id: string
  name: string
  description: string
}

interface CoverLetterType {
  id: string
  name: string
  description: string
}

type ViewState = 'form' | 'editor'

function App() {
  const [jobDescription, setJobDescription] = useState('')
  const [resumeType, setResumeType] = useState('classic')
  const [coverLetterType, setCoverLetterType] = useState('standard')
  const [resumeTypes, setResumeTypes] = useState<ResumeType[]>([])
  const [coverLetterTypes, setCoverLetterTypes] = useState<CoverLetterType[]>([])
  const [loading, setLoading] = useState(false)
  const [finalizing, setFinalizing] = useState(false)
  const [error, setError] = useState('')
  const [viewState, setViewState] = useState<ViewState>('form')
  const [jobId, setJobId] = useState('')
  const [resumeContent, setResumeContent] = useState('')
  const [coverLetterContent, setCoverLetterContent] = useState('')
  const [result, setResult] = useState<{
    resume_pdf: string
    cover_letter_pdf: string
    resume_typ: string
    cover_letter_typ: string
  } | null>(null)

  // Load template types on mount
  useEffect(() => {
    fetch(`${API_BASE}/resume-types`)
      .then(res => res.json())
      .then(data => {
        if (data.types && data.types.length > 0) {
          setResumeTypes(data.types)
          setResumeType(data.types[0].id)
        }
      })
      .catch(console.error)

    fetch(`${API_BASE}/cover-letter-types`)
      .then(res => res.json())
      .then(data => {
        if (data.types && data.types.length > 0) {
          setCoverLetterTypes(data.types)
          setCoverLetterType(data.types[0].id)
        }
      })
      .catch(console.error)
  }, [])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')

    const payload = {
      job_description: jobDescription,
      resume_type: resumeType,
      cover_letter_type: coverLetterType,
    }

    try {
      const response = await fetch(`${API_BASE}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        const data = await response.json()
        throw new Error(data.detail || 'Generation failed')
      }

      const data = await response.json()
      setJobId(data.job_id)
      setResumeContent(data.resume_content)
      setCoverLetterContent(data.cover_letter_content)
      setViewState('editor')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  const handleFinalize = async () => {
    setFinalizing(true)
    setError('')

    try {
      const response = await fetch(`${API_BASE}/finalize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_id: jobId,
          resume_content: resumeContent,
          cover_letter_content: coverLetterContent,
        }),
      })

      if (!response.ok) {
        const data = await response.json()
        throw new Error(data.detail || 'Finalization failed')
      }

      const data = await response.json()
      setResult({
        resume_pdf: data.resume_pdf,
        cover_letter_pdf: data.cover_letter_pdf,
        resume_typ: data.resume_typ,
        cover_letter_typ: data.cover_letter_typ,
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setFinalizing(false)
    }
  }

  const handleRegenerate = () => {
    setViewState('form')
    setJobId('')
    setResumeContent('')
    setCoverLetterContent('')
    setResult(null)
  }

  return (
    <div className="app">
      <header>
        <h1>Resume & Cover Letter Generator</h1>
        <p>Paste your job description to generate tailored documents</p>
      </header>

      {viewState === 'form' && (
        <form onSubmit={handleGenerate}>
          <section>
            <h2>Job Description</h2>
            <textarea
              placeholder="Paste the job description here..."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              required
              rows={10}
            />
          </section>

          <section>
            <h2>Template Options</h2>
            <div className="template-options">
              <div className="template-group">
                <label>Resume Type</label>
                <select value={resumeType} onChange={(e) => setResumeType(e.target.value)}>
                  {resumeTypes.map(type => (
                    <option key={type.id} value={type.id}>{type.name}</option>
                  ))}
                </select>
              </div>
              <div className="template-group">
                <label>Cover Letter Type</label>
                <select value={coverLetterType} onChange={(e) => setCoverLetterType(e.target.value)}>
                  {coverLetterTypes.map(type => (
                    <option key={type.id} value={type.id}>{type.name}</option>
                  ))}
                </select>
              </div>
            </div>
          </section>

          {error && <div className="error">{error}</div>}

          <button type="submit" disabled={loading}>
            {loading ? 'Generating...' : 'Generate Resume & Cover Letter'}
          </button>
        </form>
      )}

      {viewState === 'editor' && (
        <section className="editor-view">
          <h2>Edit Generated Content</h2>
          <p>Review and edit your resume and cover letter before finalizing.</p>

          <div className="editor-section">
            <h3>Resume (Typst Content)</h3>
            <textarea
              className="editor-textarea"
              value={resumeContent}
              onChange={(e) => setResumeContent(e.target.value)}
              rows={20}
            />
          </div>

          <div className="editor-section">
            <h3>Cover Letter (Typst Content)</h3>
            <textarea
              className="editor-textarea"
              value={coverLetterContent}
              onChange={(e) => setCoverLetterContent(e.target.value)}
              rows={15}
            />
          </div>

          {error && <div className="error">{error}</div>}

          <div className="editor-actions">
            <button type="button" className="btn-secondary" onClick={handleRegenerate}>
              ← Regenerate
            </button>
            <button type="button" onClick={handleFinalize} disabled={finalizing}>
              {finalizing ? 'Finalizing...' : 'Finalize & Download PDF'}
            </button>
          </div>
        </section>
      )}

      {result && (
        <section className="results">
          <h2>Your Documents</h2>
          <p>Generated successfully!</p>
          <div className="downloads">
            <a href={`${API_BASE}${result.resume_pdf}`} download className="download-btn">
              Download Resume (PDF)
            </a>
            <a href={`${API_BASE}${result.cover_letter_pdf}`} download className="download-btn">
              Download Cover Letter (PDF)
            </a>
            <a href={`${API_BASE}${result.resume_typ}`} download className="download-btn secondary">
              Resume (.typ)
            </a>
            <a href={`${API_BASE}${result.cover_letter_typ}`} download className="download-btn secondary">
              Cover Letter (.typ)
            </a>
          </div>
          <button type="button" className="btn-secondary" onClick={handleRegenerate}>
            Generate New Documents
          </button>
        </section>
      )}
    </div>
  )
}

export default App
