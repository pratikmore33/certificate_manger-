import base64
import json
from pathlib import Path

from openai import OpenAI

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        from .config import settings
        _client = OpenAI(api_key=settings.openai_api_key or None)
    return _client

_FALLBACK = {
    "extracted": {},
    "confidence_score": 0.0,
    "discrepancies": [],
    "recommendation": "REVIEW",
    "reason": "AI extraction unavailable — manual review required.",
}


def extract_and_verify(file_path: str, cert_name: str, provider: str, employee_name: str, score) -> dict:
    """
    Send the certificate file to GPT-4o for extraction + cross-check.
    Always returns a result dict — never raises. On any failure returns _FALLBACK.
    """
    try:
        with open(file_path, "rb") as f:
            file_bytes = f.read()
        b64 = base64.b64encode(file_bytes).decode()
        suffix = Path(file_path).suffix.lower()
        mime = "application/pdf" if suffix == ".pdf" else f"image/{suffix.lstrip('.')}"

        score_str = str(score) if score is not None else "not provided"

        prompt = f"""Extract the following fields from this certificate document:
{{
  "holder_name": "full name on certificate",
  "cert_name": "certification title",
  "provider": "issuing organization",
  "issue_date": "YYYY-MM-DD",
  "expiry_date": "YYYY-MM-DD or null",
  "score": "numeric value or null",
  "cert_id": "certificate ID or null"
}}

Then compare each field against these expected values from the employee's request:
- Employee name: {employee_name}
- Certification: {cert_name}
- Provider: {provider}
- Score claimed: {score_str}

Return this exact JSON structure:
{{
  "extracted": {{ ...the fields above... }},
  "confidence_score": <float 0.0-1.0>,
  "discrepancies": [
    {{"field": "holder_name", "extracted": "...", "expected": "...", "severity": "HIGH|MEDIUM|LOW"}}
  ],
  "recommendation": "APPROVE|REVIEW|REJECT",
  "reason": "One sentence explanation for the manager"
}}"""

        response = _get_client().chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a certificate verification assistant. "
                        "Extract structured data from the certificate document and compare it "
                        "to the expected request data. Return only valid JSON."
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64}"},
                        },
                        {"type": "text", "text": prompt},
                    ],
                },
            ],
        )

        result = json.loads(response.choices[0].message.content)
        result["confidence_score"] = max(0.0, min(1.0, float(result.get("confidence_score", 0.0))))
        return result

    except Exception:
        return dict(_FALLBACK)
