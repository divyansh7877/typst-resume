# Typst Resume Generator

Generate tailored resumes and cover letters using AI and Typst.

## Setup

1. **Install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Install Typst:**
   ```bash
   # macOS
   brew install typst

   # or follow instructions at https://github.com/typst/typst#installation
   ```

3. **Set your OpenAI API key:**
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

## Running

1. **Start the backend:**
   ```bash
   cd backend
   uvicorn main:app --reload --port 8000
   ```

2. **Start the frontend:**
   ```bash
   cd frontend-react
   bun install
   bun dev
   ```
   Then visit http://localhost:5173

## Usage

1. Fill in your personal details
2. Add your work experience and education
3. Paste the job description
4. Click "Generate Resume & Cover Letter"
5. Download the PDF files

## Templates

The Typst templates are in `backend/templates/`:
- `resume.typ` - Resume template
- `cover-letter.typ` - Cover letter template

Replace these with your custom templates when ready.
