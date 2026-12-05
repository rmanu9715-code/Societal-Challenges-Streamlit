import os
import re

def analyze_problem(text):
    """Uses Gemini when configured; otherwise returns a transparent rule-based suggestion."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                "You are an assistant for a university societal-challenges collaboration platform. "
                "Analyse the user's problem description. Return concise plain text with exactly these labels: "
                "SUMMARY:, CATEGORY: (choose Education, Healthcare, Environment, Transport, Public safety, "
                "Accessibility, Water & sanitation, Employment, Other), URGENCY: (Low, Medium, High, Critical), "
                "NEXT STEPS: (three numbered practical steps). Do not invent facts.\\n\\nProblem: " + text
            )
            response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
            raw = response.text or ""
            summary = _extract(raw, "SUMMARY:", "CATEGORY:") or raw[:500]
            category = _extract(raw, "CATEGORY:", "URGENCY:") or "Other"
            urgency = _extract(raw, "URGENCY:", "NEXT STEPS:") or "Medium"
            steps_text = raw.split("NEXT STEPS:",1)[1] if "NEXT STEPS:" in raw else ""
            steps = [re.sub(r"^\s*\d+[.)-]?\s*", "", x).strip() for x in steps_text.splitlines() if x.strip()]
            return {"summary":summary.strip(), "category":category.strip(), "urgency":urgency.strip(),
                    "steps":steps[:5] or ["Consult affected community members.", "Identify relevant local stakeholders.", "Pilot and evaluate a practical intervention."],
                    "source_note":"Generated using Gemini. Review suggestions before acting."}
        except Exception as e:
            fallback_note = f"Gemini was unavailable ({type(e).__name__}); showing rule-based suggestions."
    else:
        fallback_note = "Rule-based analysis is active. Add GEMINI_API_KEY to .env to enable Gemini AI."

    low = text.lower()
    mapping = {
        "Education": ["school","student","teacher","college","library","learning","education"],
        "Healthcare": ["hospital","health","doctor","clinic","medicine","patient"],
        "Environment": ["pollution","waste","plastic","tree","air quality","water body","climate"],
        "Transport": ["bus","road","traffic","transport","commute","footpath"],
        "Public safety": ["safety","crime","streetlight","accident","harassment"],
        "Accessibility": ["wheelchair","disability","accessible","ramp","blind"],
        "Water & sanitation": ["toilet","drain","sewage","sanitation","drinking water"],
        "Employment": ["job","employment","unemployment","skill","livelihood"]
    }
    scores = {k:sum(1 for term in terms if term in low) for k,terms in mapping.items()}
    category = max(scores, key=scores.get) if max(scores.values(), default=0) else "Other"
    urgency = "High" if any(w in low for w in ["urgent","critical","unsafe","danger","emergency"]) else "Medium"
    steps = [
        "Speak with people directly affected and document the issue respectfully.",
        "Identify the local authority, university group or industry partner relevant to this challenge.",
        "Define a small, measurable pilot and agree how its impact will be evaluated."
    ]
    return {"summary":"This description appears to describe a community-level challenge. Validate its scale and causes with affected people before selecting an intervention.",
            "category":category,"urgency":urgency,"steps":steps,"source_note":fallback_note}

def _extract(text, start, end):
    if start not in text: return ""
    value = text.split(start,1)[1]
    if end in value: value = value.split(end,1)[0]
    return value.strip()
