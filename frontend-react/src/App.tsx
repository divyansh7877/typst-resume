import { useState } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'

interface Experience {
  title: string
  company: string
  dates: string
  description: string
  location: string
}

interface Education {
  degree: string
  institution: string
  dates: string
  gpa: string
}

interface PersonalDetails {
  name: string
  email: string
  phone: string
  location: string
  linkedin: string
  experience: Experience[]
  education: Education[]
  skills: string[]
}

function App() {
  const [form, setForm] = useState<PersonalDetails>({
    name: '',
    email: '',
    phone: '',
    location: '',
    linkedin: '',
    experience: [{ title: '', company: '', dates: '', description: '', location: '' }],
    education: [{ degree: '', institution: '', dates: '', gpa: '' }],
    skills: [''],
  })
  const [jobDescription, setJobDescription] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<{
    resume_pdf: string
    cover_letter_pdf: string
    resume_typ: string
    cover_letter_typ: string
  } | null>(null)

  const updateExperience = (index: number, field: keyof Experience, value: string) => {
    const newExp = [...form.experience]
    newExp[index] = { ...newExp[index], [field]: value }
    setForm({ ...form, experience: newExp })
  }

  const addExperience = () => {
    setForm({ ...form, experience: [...form.experience, { title: '', company: '', dates: '', description: '', location: '' }] })
  }

  const removeExperience = (index: number) => {
    setForm({ ...form, experience: form.experience.filter((_, i) => i !== index) })
  }

  const updateEducation = (index: number, field: keyof Education, value: string) => {
    const newEdu = [...form.education]
    newEdu[index] = { ...newEdu[index], [field]: value }
    setForm({ ...form, education: newEdu })
  }

  const addEducation = () => {
    setForm({ ...form, education: [...form.education, { degree: '', institution: '', dates: '', gpa: '' }] })
  }

  const removeEducation = (index: number) => {
    setForm({ ...form, education: form.education.filter((_, i) => i !== index) })
  }

  const updateSkill = (index: number, value: string) => {
    const newSkills = [...form.skills]
    newSkills[index] = value
    setForm({ ...form, skills: newSkills })
  }

  const addSkill = () => {
    setForm({ ...form, skills: [...form.skills, ''] })
  }

  const removeSkill = (index: number) => {
    setForm({ ...form, skills: form.skills.filter((_, i) => i !== index) })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    const payload = {
      job_description: jobDescription,
      personal_details: {
        name: form.name,
        contact: {
          email: form.email,
          phone: form.phone,
          location: form.location,
          linkedin: form.linkedin,
        },
        experience: form.experience.filter(exp => exp.title || exp.company),
        education: form.education.filter(edu => edu.degree || edu.institution),
        skills: form.skills.filter(s => s.trim()),
      },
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
      setResult({
        resume_pdf: data.resume_pdf,
        cover_letter_pdf: data.cover_letter_pdf,
        resume_typ: data.resume_typ,
        cover_letter_typ: data.cover_letter_typ,
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header>
        <h1>Resume & Cover Letter Generator</h1>
        <p>Paste your job description to generate tailored documents</p>
      </header>

      <form onSubmit={handleSubmit}>
        <section>
          <h2>Personal Details</h2>
          <div className="grid-2">
            <input
              type="text"
              placeholder="Full Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              required
            />
            <input
              type="email"
              placeholder="Email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
            <input
              type="tel"
              placeholder="Phone"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
            <input
              type="text"
              placeholder="Location (City, State)"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
            />
          </div>
          <input
            type="text"
            placeholder="LinkedIn URL"
            value={form.linkedin}
            onChange={(e) => setForm({ ...form, linkedin: e.target.value })}
            style={{ width: '100%' }}
          />
        </section>

        <section>
          <h2>Experience</h2>
          {form.experience.map((exp, i) => (
            <div key={i} className="card">
              <div className="grid-2">
                <input
                  type="text"
                  placeholder="Job Title"
                  value={exp.title}
                  onChange={(e) => updateExperience(i, 'title', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Company"
                  value={exp.company}
                  onChange={(e) => updateExperience(i, 'company', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Dates (e.g., 2022-Present)"
                  value={exp.dates}
                  onChange={(e) => updateExperience(i, 'dates', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Location"
                  value={exp.location}
                  onChange={(e) => updateExperience(i, 'location', e.target.value)}
                />
              </div>
              <textarea
                placeholder="Description / Achievements"
                value={exp.description}
                onChange={(e) => updateExperience(i, 'description', e.target.value)}
              />
              {form.experience.length > 1 && (
                <button type="button" className="btn-remove" onClick={() => removeExperience(i)}>
                  Remove
                </button>
              )}
            </div>
          ))}
          <button type="button" className="btn-add" onClick={addExperience}>
            + Add Experience
          </button>
        </section>

        <section>
          <h2>Education</h2>
          {form.education.map((edu, i) => (
            <div key={i} className="card">
              <div className="grid-2">
                <input
                  type="text"
                  placeholder="Degree"
                  value={edu.degree}
                  onChange={(e) => updateEducation(i, 'degree', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Institution"
                  value={edu.institution}
                  onChange={(e) => updateEducation(i, 'institution', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="Dates"
                  value={edu.dates}
                  onChange={(e) => updateEducation(i, 'dates', e.target.value)}
                />
                <input
                  type="text"
                  placeholder="GPA (optional)"
                  value={edu.gpa}
                  onChange={(e) => updateEducation(i, 'gpa', e.target.value)}
                />
              </div>
              {form.education.length > 1 && (
                <button type="button" className="btn-remove" onClick={() => removeEducation(i)}>
                  Remove
                </button>
              )}
            </div>
          ))}
          <button type="button" className="btn-add" onClick={addEducation}>
            + Add Education
          </button>
        </section>

        <section>
          <h2>Skills</h2>
          <div className="skills-list">
            {form.skills.map((skill, i) => (
              <div key={i} className="skill-input">
                <input
                  type="text"
                  placeholder="Skill"
                  value={skill}
                  onChange={(e) => updateSkill(i, e.target.value)}
                />
                {form.skills.length > 1 && (
                  <button type="button" className="btn-remove-sm" onClick={() => removeSkill(i)}>
                    ×
                  </button>
                )}
              </div>
            ))}
          </div>
          <button type="button" className="btn-add" onClick={addSkill}>
            + Add Skill
          </button>
        </section>

        <section>
          <h2>Job Description</h2>
          <textarea
            placeholder="Paste the job description here..."
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            required
            rows={8}
          />
        </section>

        {error && <div className="error">{error}</div>}

        <button type="submit" disabled={loading}>
          {loading ? 'Generating...' : 'Generate Resume & Cover Letter'}
        </button>
      </form>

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
        </section>
      )}
    </div>
  )
}

export default App
