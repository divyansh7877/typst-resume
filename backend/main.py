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
from openai import OpenAI

app = FastAPI(title="Typst Resume Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))

TEMPLATES_DIR = Path(__file__).parent / "templates"
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


class GenerateRequest(BaseModel):
    job_description: str
    personal_details: dict
    resume_template: Optional[str] = None
    cover_letter_template: Optional[str] = None


def extract_key_info_with_ai(job_description: str, personal_details: dict) -> dict:
    """Use Claude AI to extract and tailor resume/cover letter content."""

    prompt = f"""You are a professional resume writer. Analyze the job description and personal details below, then extract the most relevant information for a tailored application.

## Job Description:
{job_description}

## Personal Details:
{json.dumps(personal_details, indent=2)}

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

    response = client.chat.completions.create(
        model="gpt-4o",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )

    content = response.choices[0].message.content.strip()
    if content.startswith("```"):
        content = content.split("\n")[1:-1]
        content = "\n".join(content)

    return json.loads(content)


def render_typst(template_path: Path, data: dict, output_path: Path):
    """Render a Typst template with data to PDF."""
    # Convert data to Typst-compatible format
    typst_data = convert_to_typst(data)

    # Write data file
    data_file = output_path.with_suffix(".json")
    with open(data_file, "w") as f:
        json.dump(typst_data, f)

    # Run typst compile
    result = subprocess.run(
        ["typst", "compile", str(template_path), str(output_path)],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise Exception(f"Typst compilation failed: {result.stderr}")


def convert_to_typst(data: dict) -> dict:
    """Convert Python dict to Typst-compatible format."""
    # Handle nested dicts and lists for Typst
    result = {}
    for key, value in data.items():
        if isinstance(value, dict):
            result[key] = convert_to_typst(value)
        elif isinstance(value, list):
            result[key] = [convert_to_typst(v) if isinstance(v, dict) else v for v in value]
        elif isinstance(value, bool):
            result[key] = value
        elif value is None:
            result[key] = ""
        else:
            result[key] = value
    return result


def generate_typst_content(template_name: str, data: dict) -> str:
    """Generate Typst content by filling template with data."""
    template_path = TEMPLATES_DIR / f"{template_name}.typ"

    if not template_path.exists():
        raise HTTPException(status_code=404, detail=f"Template {template_name} not found")

    with open(template_path, "r") as f:
        template = f.read()

    # Simple template replacement
    content = template

    # Flatten data for simple replacements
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

    # Replace simple key values
    import re
    content = re.sub(r'#\((\w+(?:\.\w+)?)\)', replace_value, content)

    # Handle lists (experience, education, skills) - using .format() to avoid f-string issues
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
    """Generate resume and cover letter based on job description."""
    try:
        # Extract tailored content using AI
        extracted = extract_key_info_with_ai(request.job_description, request.personal_details)

        # Merge with personal details
        full_data = {**request.personal_details, **extracted}

        job_id = str(uuid.uuid4())[:8]

        # Generate Typst content
        resume_typst = generate_typst_content("resume", full_data)
        cover_typst = generate_typst_content("cover-letter", full_data)

        # Save Typst files
        resume_typ_path = OUTPUT_DIR / f"resume_{job_id}.typ"
        cover_typ_path = OUTPUT_DIR / f"cover_letter_{job_id}.typ"

        with open(resume_typ_path, "w") as f:
            f.write(resume_typst)

        with open(cover_typ_path, "w") as f:
            f.write(cover_typst)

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
            "job_id": job_id,
            "resume_pdf": f"/download/resume_{job_id}.pdf",
            "cover_letter_pdf": f"/download/cover_letter_{job_id}.pdf",
            "resume_typ": f"/download/resume_{job_id}.typ",
            "cover_letter_typ": f"/download/cover_letter_{job_id}.typ",
            "extracted_content": extracted
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
