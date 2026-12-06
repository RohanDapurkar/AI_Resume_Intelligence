import json
import os
import random
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

PRIMARY_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

FALLBACK_MODEL = os.getenv(
    "GEMINI_FALLBACK_MODEL",
    "gemini-3.8-flash"
)


def get_gemini_client():

    if not API_KEY:
        raise ValueError(
            "Gemini API key not found in .env"
        )

    return genai.Client(api_key=API_KEY)


def generate_ai_response(prompt, retries=2):

    client = get_gemini_client()

    models = list(dict.fromkeys([
        PRIMARY_MODEL,
        FALLBACK_MODEL
    ]))

    last_error = None

    for model in models:

        for attempt in range(retries):

            try:

                print(f"Trying Gemini model: {model}")

                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                if response.text:
                    return response.text.strip()

                raise ValueError(
                    "Gemini returned an empty response."
                )

            except errors.APIError as error:

                last_error = error

                if error.code == 503:

                    print(
                        f"{model} is overloaded."
                    )

                    if attempt < retries - 1:

                        wait_time = (
                            2 ** attempt
                            + random.uniform(0, 1)
                        )

                        time.sleep(wait_time)

                    continue

                elif error.code in [429, 500, 502, 504]:

                    if attempt < retries - 1:

                        time.sleep(2 ** attempt)

                    continue

                else:
                    raise RuntimeError(
                        f"Gemini API Error: {error}"
                    )

    raise RuntimeError(
        "Both Gemini models are currently unavailable. "
        "Please try again after some time. "
        f"Last error: {last_error}"
    )


def generate_detailed_screening_report(resume_text: str, jd_text: str) -> dict:
    """Generates a structured JSON screening report using the existing retry-enabled Gemini helper."""
    prompt = f"""
    You are an expert Senior Technical Recruiter and ATS Screening Engine.
    Analyze the following Resume against the Job Description and return ONLY valid JSON
    matching this exact schema (no markdown fences, no extra commentary):

    {{
      "candidate_name": "Extracted full name or 'Candidate'",
      "target_role": "Extracted job title from JD",
      "verdict": "Strong Hire | Shortlist | Borderline | Reject",
      "overall_score": 85,
      "skills_score": 88,
      "experience_score": 82,
      "education_score": 90,
      "executive_summary": "3-4 sentence executive synthesis of fit, core strengths, and key gaps.",
      "matched_skills": ["Skill 1", "Skill 2"],
      "missing_skills": ["Missing Skill 1", "Missing Skill 2"],
      "requirement_matrix": [
        {{
          "requirement": "Key requirement from JD",
          "evidence": "Specific evidence or lack thereof in resume",
          "status": "Met | Partial | Missing"
        }}
      ],
      "strengths": ["Quantified strength 1", "Strength 2"],
      "red_flags": ["Gap or risk 1", "Risk 2"],
      "interview_questions": [
        "Targeted technical or behavioral question probing a gap or key claim"
      ]
    }}

    JOB DESCRIPTION:
    {jd_text}

    RESUME:
    {resume_text}
    """

    raw = generate_ai_response(prompt)
    cleaned = re.sub(r"^```json\s*|\s*```$", "", raw.strip())
    return json.loads(cleaned)