import os
import json
import subprocess
import uuid
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from anthropic import Anthropic

app = FastAPI(title="Typst Resume Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Anthropic client (MiniMax Anthropic-compatible API)
# MINIMAX_API_KEY env var should contain your API key
# base_url should point to MiniMax's API endpoint
client = Anthropic(
    api_key=os.environ.get("MINIMAX_API_KEY", ""),
    base_url=os.environ.get("MINIMAX_BASE_URL", "https://api.minimax.io/anthropic"),
)

TEMPLATES_DIR = Path(__file__).parent / "templates"
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Data files
DATA_DIR = Path(__file__).parent.parent / "data"
MEMORY_FILE = DATA_DIR / "memory.json"
RESUME_TYPES_FILE = DATA_DIR / "resume_types.json"
COVER_LETTER_TYPES_FILE = DATA_DIR / "cover_letter_types.json"
RULES_FILE = Path(__file__).parent.parent / "base" / "rules.md"


def load_memory() -> dict:
    """Load memory data from JSON file."""
    if not MEMORY_FILE.exists():
        return {}
    with open(MEMORY_FILE, "r") as f:
        return json.load(f)


def load_rules() -> str:
    """Load rules from markdown file."""
    if not RULES_FILE.exists():
        return ""
    with open(RULES_FILE, "r") as f:
        return f.read()


def load_resume_types() -> dict:
    """Load resume types configuration."""
    if not RESUME_TYPES_FILE.exists():
        return {"types": []}
    with open(RESUME_TYPES_FILE, "r") as f:
        return json.load(f)


def load_cover_letter_types() -> dict:
    """Load cover letter types configuration."""
    if not COVER_LETTER_TYPES_FILE.exists():
        return {"types": []}
    with open(COVER_LETTER_TYPES_FILE, "r") as f:
        return json.load(f)


class GenerateRequest(BaseModel):
    job_description: str
    personal_details: Optional[dict] = None
    resume_type: Optional[str] = "classic"
    cover_letter_type: Optional[str] = "standard"


class FinalizeRequest(BaseModel):
    job_id: str
    resume_content: str
    cover_letter_content: str


def extract_key_info_with_ai(
    job_description: str,
    personal_details: dict,
    memory: dict,
    rules: str,
    resume_type: str = "classic",
    cover_letter_type: str = "standard"
) -> dict:
    """Use AI to extract and tailor resume/cover letter content."""

    memory_context = ""
    if memory:
        memory_context = f"""
## User Memory (Reference for projects, achievements, experience):
{json.dumps(memory, indent=2)}
"""

    rules_context = ""
    if rules:
        rules_context = f"""
## Content Rules (MUST follow these):
{rules}
"""

    prompt = f"""You are a professional resume writer. Analyze the job description and personal details below, then extract the most relevant information for a tailored application.

## Job Description:
{job_description}
{memory_context}
## Personal Details:
{json.dumps(personal_details, indent=2)}
{rules_context}
## Template Types
- Resume type: {resume_type}
- Cover letter type: {cover_letter_type}

## Your Task:
Extract and organize:
1. **summary**: A 2-3 sentence professional summary tailored to the job
2. **experience**: List of work experiences, highlighting relevant achievements for this role
3. **education**: Relevant education
4. **skills**: Key skills that match the job description
5. **cover_letter**:
   - subject: Job title/position
   - greeting: Appropriate greeting
   - body: 3-4 paragraphs covering: (1) enthusiasm/fit, (2) relevant qualifications, (3) specific achievements, (4) call to action
   - recipient: Any hiring manager info if available in the job description

Return ONLY valid JSON in this exact format, no markdown:
{{
  "summary": "string",
  "experience": [{{"title": "string", "company": "string", "dates": "string", "description": "string", "location": "string"}}],
  "education": [{{"degree": "string", "institution": "string", "dates": "string", "gpa": "string"}}],
  "skills": ["skill1", "skill2"],
  "cover_letter": {{
    "subject": "string",
    "greeting": "string",
    "body": ["para1", "para2", "para3", "para4"],
    "recipient": {{"name": "string", "company": "string", "address": "string"}}
  }}
}}
"""

    response = client.messages.create(
        model="MiniMax-M2.7",
        max_tokens=8000,
        messages=[{"role": "user", "content": prompt}]
    )

    # MiniMax returns content as list with ThinkingBlock and TextBlock - find the TextBlock
    from anthropic.types import TextBlock
    content = None
    for block in response.content:
        if isinstance(block, TextBlock):
            content = block.text.strip()
            break

    if content is None:
        raise ValueError(f"No TextBlock found in response.content: {response.content}")
    if content.startswith("```"):
        content = content.split("\n")[1:-1]
        content = "\n".join(content)

    return json.loads(content)


def generate_typst_content(template_name: str, data: dict) -> str:
    """Generate Typst content by filling template with data."""
    template_path = TEMPLATES_DIR / f"{template_name}.typ"

    if not template_path.exists():
        raise HTTPException(status_code=404, detail=f"Template {template_name} not found")

    with open(template_path, "r") as f:
        template = f.read()

    content = template

    def replace_value(match):
        key = match.group(1)
        keys = key.split(".")
        value = data
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, "")
            else:
                return ""
        return str(value) if value else ""

    import re
    content = re.sub(r'#\((\w+(?:\.\w+)?)\)', replace_value, content)

    if "experience" in data and data["experience"]:
        exp_block = []
        for exp in data["experience"]:
            title = exp.get("title", "")
            company = exp.get("company", "")
            dates = exp.get("dates", "")
            description = exp.get("description", "")
            location = exp.get("location", "")
            exp_str = '{{"title": "{}" , "company": "{}" , "dates": "{}" , "description": "{}" , "location": "{}"}}'.format(
                title, company, dates, description, location)
            exp_block.append(exp_str)
        content = content.replace(
            "experience: ()",
            "experience: (" + ", ".join(exp_block) + ")"
        )

    if "education" in data and data["education"]:
        edu_block = []
        for edu in data["education"]:
            degree = edu.get("degree", "")
            institution = edu.get("institution", "")
            dates = edu.get("dates", "")
            gpa = edu.get("gpa", "")
            edu_str = '{{"degree": "{}" , "institution": "{}" , "dates": "{}" , "gpa": "{}"}}'.format(
                degree, institution, dates, gpa)
            edu_block.append(edu_str)
        content = content.replace(
            "education: ()",
            "education: (" + ", ".join(edu_block) + ")"
        )

    if "skills" in data and data["skills"]:
        skills_block = ", ".join(['"{}"'.format(s) for s in data["skills"]])
        content = content.replace("skills: ()", "skills: (" + skills_block + ")")

    if "cover_letter" in data:
        cl = data["cover_letter"]
        if "subject" in cl:
            content = content.replace('subject: "Application for [Position Title]"', 'subject: "{}"'.format(cl.get("subject", "")))
        if "greeting" in cl:
            content = content.replace("greeting: \"Dear Hiring Manager,\"", "greeting: \"{}\"".format(cl.get("greeting", "")))
        if "body" in cl and cl["body"]:
            body_content = ", ".join(['"{}"'.format(p) for p in cl["body"]])
            content = content.replace("body: ()", "body: (" + body_content + ")")
        if "recipient" in cl:
            rec = cl["recipient"]
            rec_block = '(name: "{}" , company: "{}" , address: "{}")'.format(
                rec.get("name", ""), rec.get("company", ""), rec.get("address", ""))
            content = content.replace(
                'recipient: (name: "Hiring Manager", company: "Company Name", address: "456 Business Ave\\nCity, State 67890")',
                "recipient: " + rec_block
            )

    return content


@app.post("/generate")
async def generate_resume(request: GenerateRequest):
    """Generate resume and cover letter content based on job description. Returns content for editor, not PDF."""
    try:
        # Load memory and rules
        memory = load_memory()
        rules = load_rules()

        # Use memory.json for personal details if not provided
        personal_details = request.personal_details if request.personal_details else memory

        # Extract tailored content using AI
        extracted = extract_key_info_with_ai(
            request.job_description,
            personal_details,
            memory,
            rules,
            request.resume_type,
            request.cover_letter_type
        )

        # Merge with personal details
        full_data = {**personal_details, **extracted}

        job_id = str(uuid.uuid4())[:8]

        # Generate Typst content
        resume_typst = generate_typst_content("resume", full_data)
        cover_typst = generate_typst_content("cover-letter", full_data)

        # Save Typst files for later finalization
        resume_typ_path = OUTPUT_DIR / f"resume_{job_id}.typ"
        cover_typ_path = OUTPUT_DIR / f"cover_letter_{job_id}.typ"

        with open(resume_typ_path, "w") as f:
            f.write(resume_typst)

        with open(cover_typ_path, "w") as f:
            f.write(cover_typst)

        return {
            "job_id": job_id,
            "resume_content": resume_typst,
            "cover_letter_content": cover_typst,
            "extracted_content": extracted
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/finalize")
async def finalize_documents(request: FinalizeRequest):
    """Compile edited Typst content to PDF."""
    try:
        job_id = request.job_id

        # Use the Typst files saved during generation
        resume_typ_path = OUTPUT_DIR / f"resume_{job_id}.typ"
        cover_typ_path = OUTPUT_DIR / f"cover_letter_{job_id}.typ"

        if not resume_typ_path.exists():
            raise HTTPException(status_code=404, detail="Resume file not found. Please generate again.")
        if not cover_typ_path.exists():
            raise HTTPException(status_code=404, detail="Cover letter file not found. Please generate again.")

        # Write the edited content
        with open(resume_typ_path, "w") as f:
            f.write(request.resume_content)

        with open(cover_typ_path, "w") as f:
            f.write(request.cover_letter_content)

        # Compile to PDF
        resume_pdf_path = OUTPUT_DIR / f"resume_{job_id}.pdf"
        cover_pdf_path = OUTPUT_DIR / f"cover_letter_{job_id}.pdf"

        try:
            subprocess.run(
                ["typst", "compile", str(resume_typ_path), str(resume_pdf_path)],
                check=True,
                capture_output=True
            )
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail="Resume compilation failed: " + (e.stderr.decode() if e.stderr else "Unknown error"))

        try:
            subprocess.run(
                ["typst", "compile", str(cover_typ_path), str(cover_pdf_path)],
                check=True,
                capture_output=True
            )
        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail="Cover letter compilation failed: " + (e.stderr.decode() if e.stderr else "Unknown error"))

        return {
            "resume_pdf": f"/download/resume_{job_id}.pdf",
            "cover_letter_pdf": f"/download/cover_letter_{job_id}.pdf",
            "resume_typ": f"/download/resume_{job_id}.typ",
            "cover_letter_typ": f"/download/cover_letter_{job_id}.typ"
        }

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/memory")
async def get_memory():
    """Get memory data."""
    return load_memory()


@app.get("/rules")
async def get_rules():
    """Get rules from markdown file."""
    return {"rules": load_rules()}


@app.get("/resume-types")
async def get_resume_types():
    """Get available resume types."""
    return load_resume_types()


@app.get("/cover-letter-types")
async def get_cover_letter_types():
    """Get available cover letter types."""
    return load_cover_letter_types()


@app.get("/download/{filename}")
async def download_file(filename: str):
    """Download a generated file."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    if filename.endswith(".pdf"):
        media_type = "application/pdf"
    elif filename.endswith(".typ"):
        media_type = "text/plain"
    else:
        media_type = "application/octet-stream"

    return FileResponse(file_path, media_type=media_type, filename=filename)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
