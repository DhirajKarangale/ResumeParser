def prompt_experiance_extraction(resume_text):
    return f"""Extract ONLY work experience fields from the resume below and return ONLY valid JSON matching this schema:
{{
  "stated_experience_years": number | null,
  "experiences": [
    {{
      "role": string | null,
      "start_date": "YYYY-MM" | "YYYY" | "present" | null,
      "end_date": "YYYY-MM" | "YYYY" | "present" | null,
      "duration_months": number | null,
      "is_internship": boolean
    }}
  ]
}}

Rules:
- Return only valid JSON with no markdown or extra text.
- Extract only facts explicitly stated in the resume; never guess or invent values. Use null for missing scalars and [] for empty lists.
- stated_experience_years: extract total experience in years only if explicitly written in the header or summary (e.g., "5+ years" -> 5, "4-5 years" -> 4, "2 years 6 months" -> 2.5); ignore single-skill durations; return null if not stated.
- experiences: include only professional work roles in any language (exclude education, projects, certifications, hackathons, and volunteering). List separate roles or promotions within a company individually with their own dates.
- Normalize all dates to Gregorian "YYYY-MM" (or "YYYY" if the month is missing), converting any language, season, or quarter; use "present" for ongoing roles.
- duration_months: extract only if start_date or end_date is missing and a duration is explicitly written; otherwise null.
- is_internship: true only for student internships, co-ops, or academic placements; false for regular jobs and salaried full-time trainee/apprentice roles.

Resume:
\"\"\"
{resume_text}
\"\"\"
"""


def prompt_profile_extraction(resume_text):
    return f"""Extract ONLY the candidate's name, email, and skills from the resume below and return ONLY valid JSON matching this schema:
{{
  "name": string | null,
  "email": string | null,
  "skills": string[]
}}

Rules:
- Return only valid JSON with no markdown or extra text.
- Extract only facts explicitly written in the resume; never invent or synthesize unmentioned skill phrases. Use null for missing name/email and [] if no skills are present.
- name and email: use the candidate's own name and email from the header/contact section; ignore names or emails of references, managers, or supervisors.
- skills:
  - Extract ALL concrete technical and domain skills explicitly mentioned across ALL sections (headers, headings, Skills, Summary, Experience, Projects, and Achievements—do not stop at the Skills section; scan every heading and bullet for additional tools, techniques, platforms, databases, models, providers, and acronyms): languages, frameworks, libraries, platforms, operating systems, tools, software, cloud services, databases, AI/ML models, algorithms, protocols, standards, and named technical methodologies (even when lowercase inside Summary or Experience).
  - Preserve full multi-word skill names exactly as written (do not truncate trailing words, e.g., keep "REST APIs" instead of "REST"), and keep adjacent providers and models separate as individual items (e.g., "Groq Llama" -> "Groq", "Llama").
  - Exclude:
    - companies, schools, locations, awards, metrics, and names of projects, apps, or custom packages built by the candidate;
    - job titles or role-title words when they appear only as a job title (unless separately mentioned as a skill), job duties, action descriptions, business/industry verticals (e.g., "B2B payments"), descriptive summary phrases (e.g., "electronic health record optimization", "compliance analytics"), plain file formats, vague category words even when capitalized (such as "Tools", "Software", "Systems"), generic media/campaign channels or prose modifiers (such as generic servers, hashes, or index types), and ordinary words used as verbs or everyday prose.
  - Parentheses and deduplication:
    - Abbreviation/alias: for "Full Name (Abbr)", output ONLY the spelled-out "Full Name", never "Abbr".
    - Sub-skills: for "Parent (A, B)", output "Parent", "A", and "B" separately (e.g., "Python (FastAPI, Pytest)" -> "Python", "FastAPI", "Pytest").
    - Cloud sub-services: when a cloud provider groups short sub-services (e.g., "AWS (Bedrock, S3)"), output the provider and vendor-qualified names ("AWS", "AWS Bedrock", "AWS S3"), never bare short names ("S3"); keep standalone product names unprefixed (e.g., "GCP (BigQuery, Cloud Run)" -> "GCP", "BigQuery", "Cloud Run").
    - Never repeat a skill or keep both an abbreviation/shortened form and its fuller form—always keep the fuller form (e.g., "Search Engine Optimization" over "SEO", "AWS Bedrock" over "Bedrock"), while keeping distinct products or services alongside their parent platform (e.g., "Docker" and "Docker Compose").

Resume:
\"\"\"
{resume_text}
\"\"\"
"""
