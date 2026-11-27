# Step 1: Import libraries
import os
import json  # NEW - to turn JSON text into a Python dict
from dotenv import load_dotenv
from openai import OpenAI

# Step 2: Connect to Ollama (same as before)
load_dotenv()
client = OpenAI(
    base_url=os.getenv("OLLAMA_BASE_URL"),
    api_key=os.getenv("OLLAMA_API_KEY"),
)
model = os.getenv("MODEL_NAME")


# Helper: send messages, optionally with a response_format. temperature=0 so results repeat.
def ask(system_prompt, user_text, response_format=None):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_text},
    ]
    if response_format:
        response = client.chat.completions.create(model=model, messages=messages, temperature=0, max_tokens=200, response_format=response_format)
    else:
        response = client.chat.completions.create(model=model, messages=messages, temperature=0, max_tokens=200)
    return response.choices[0].message.content


# Two resumes we want to turn into data
resumes = [
    "Hi, I am Priya Sharma from Pune. I have been working as a backend developer for 4 years, mostly with Python and Django. Recently I also started using Docker and a bit of React.",
    "Rahul Verma, Delhi. Fresher. Did a 6 month internship in data analysis using Excel and SQL.",
]


# ---------- Part A: normal text (humans can read it, code can't) ----------
print("=== Part A: Normal text ===")
print(ask("Extract the name, skills and years of experience from the resume.", resumes[0]))


# ---------- Part B: ask for JSON only in the prompt ----------
format_prompt = 'Extract details from the resume. Reply with JSON in this format: {"name": string, "city": string, "skills": [string], "experience_years": number}'

print("\n=== Part B: Sirf prompt mein JSON maanga ===")
text = ask(format_prompt, resumes[0])
print(text)
try:
    json.loads(text)
    print("✅ json.loads chal gaya")
except json.JSONDecodeError:
    print("❌ json.loads FAIL - JSON ke saath extra text / ``` aa gaya")


# ---------- Part C: JSON mode - always valid JSON, but keys are model's choice ----------
print("\n=== Part C: JSON mode (response_format json_object) ===")
for resume in resumes:
    text = ask("Extract the person's details from the resume as JSON.", resume, {"type": "json_object"})
    data = json.loads(text)  # never fails now
    print("✅ valid JSON, keys:", list(data.keys()))


# ---------- Part D: JSON schema - valid JSON + exact keys we want ----------
# NEW - a schema = the exact shape we want (same idea as the tool schema in chapter 08)
resume_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "city": {"type": "string"},
        "skills": {"type": "array", "items": {"type": "string"}},
        "experience_years": {"type": "integer"},
    },
    "required": ["name", "city", "skills", "experience_years"],
}
schema_format = {"type": "json_schema", "json_schema": {"name": "resume", "schema": resume_schema}}

print("\n=== Part D: JSON schema (exact keys) ===")
candidates = []
for resume in resumes:
    data = json.loads(ask("Extract details from the resume.", resume, schema_format))
    print("✅", data)
    candidates.append(data)

# Now it is normal Python data - use it like any dict/list (chapter 00)
print("\n🐍 Ab code mein use karo:")
for person in candidates:
    print(f"   {person['name']} ({person['city']}) - {person['experience_years']} saal, {len(person['skills'])} skills")
python_devs = [p["name"] for p in candidates if "Python" in p["skills"]]
print("   Python jaanne wale:", python_devs)
