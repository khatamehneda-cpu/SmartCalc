import base64
import os
import re
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel

app = FastAPI(title="SmartCalc AI Solver", version="1.0.0")

# In production, set FRONTEND_ORIGINS to your deployed site URL(s), comma-separated.
origins = [
    item.strip()
    for item in os.getenv(
        "FRONTEND_ORIGINS",
        "https://smartcalc-app-2026.onrender.com"
    ).split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}

class SolveResponse(BaseModel):
    status: Literal["success", "unreadable", "error"]
    mode: str
    recognized_problem: str = ""
    answer: str = ""
    steps: list[str] = []
    message: str = ""

@app.get("/")
def health():
    return {"service": "SmartCalc AI Solver", "status": "ok"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/solve", response_model=SolveResponse)
async def solve_image(
    image: UploadFile = File(...),
    mode: Literal["technical", "procedural"] = Form("procedural"),
    language: str = Form("English"),
):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="Server is missing OPENAI_API_KEY.")

    content_type = (image.content_type or "").lower()
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail="Please upload a JPG, PNG, WEBP, or GIF image.")

    data = await image.read()
    if not data:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large. Maximum size is 10 MB.")

    mime = content_type
    encoded = base64.b64encode(data).decode("ascii")
    data_url = f"data:{mime};base64,{encoded}"

    if mode == "technical":
        style = (
            "Give the shortest useful solution: identify the exact expression, "
            "show the essential calculation, and give the final answer. "
            "Do not add a long explanation."
        )
    else:
        style = (
            "Solve carefully step by step. Explain each mathematical operation "
            "in a clear numbered sequence, then state the final answer."
        )

    instructions = f"""
You are SmartCalc, a careful mathematics image solver.
Read the mathematical problem visible in the image and solve only what is
actually present. The requested response language is: {language}.
Requested mode: {mode}. {style}

Important rules:
- Preserve the exact numbers, signs, parentheses, fractions, and operators.
- Recognize × as multiplication and ÷ as division.
- Never guess unclear characters or invent a problem.
- If the image is not a readable math question, return status "unreadable".
- If multiple separate problems are visible, solve the clearest/main one only
  and mention that choice in recognized_problem.
- Return concise, valid JSON with exactly these keys:
  status ("success" or "unreadable"), recognized_problem (string),
  answer (string), steps (array of strings), message (string).
- If unreadable, leave answer empty and explain briefly in message.
"""

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            instructions=instructions,
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_text", "text": "Read and solve this image."},
                    {"type": "input_image", "image_url": data_url, "detail": "high"},
                ],
            }],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "smartcalc_solution",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "status": {"type": "string", "enum": ["success", "unreadable"]},
                            "recognized_problem": {"type": "string"},
                            "answer": {"type": "string"},
                            "steps": {"type": "array", "items": {"type": "string"}},
                            "message": {"type": "string"},
                        },
                        "required": ["status", "recognized_problem", "answer", "steps", "message"],
                        "additionalProperties": False,
                    },
                }
            },
        )
        import json
        result = json.loads(response.output_text)
        return SolveResponse(mode=mode, **result)
    except HTTPException:
        raise
    except Exception as exc:
        # Keep internal provider details out of the public response.
        print(f"SmartCalc solve error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status_code=502,
            detail="AI could not process this image right now. Please try again."
        )
