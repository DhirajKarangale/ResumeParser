# Resume Parser

A Python project that uses Groq LLMs to extract `name`, `email`, `total_years_of_experience`, and `skills` from resume text as JSON.

## Architecture

- `src/main.py` - entry point for running one resume or all evals
- `src/evals.py` - runs all test resumes in parallel (4 workers) and writes `eval_result.json`
- `src/evaluate_resume.py` - compares predicted output with `ground_truth.json`
- `src/resume_extractor.py` - calls the LLM, calculates experiance from date ranges, and cleans skills
- `src/prompts.py` - prompts sent to Groq
- `src/llm.py` - handles Groq calls, key rotation, and model fallback
- `src/llm_parser.py` - cleans LLM output and checks API errors
- `src/constants.py` - Pydantic model and error enum

Flow: `main.py` loads `.env` keys -> `resume_extractor.py` sends two prompts (experience + profile) -> Python merges overlapping work dates and cleans skills -> returns JSON.

## Test Files & Evals

`test_files/` has 20 resumes (`1.txt` to `20.txt`) and `ground_truth.json` with expected values. Running full evals checks all 20 resumes and saves the report to `eval_result.json`.

## Score Calculation

Each resume is scored out of 100 (25% each):
- **Name**: `1` if matched (case-insensitive), else `0`
- **Email**: `1` if matched (case-insensitive), else `0`
- **Experience**: `1` if matched (rounded to 1 decimal), else `0`
- **Skills**: F1 score between extracted and expected skills

```text
score = (name_ok + email_ok + exp_ok + skills_f1) / 4 * 100
```

**How Skills F1 Score Works:**
- **Precision**: `matched_skills / extracted_skills` (how many extracted skills were actually right)
- **Recall**: `matched_skills / expected_skills` (how many expected skills were found)
- **F1**: `2 * precision * recall / (precision + recall)` (balances both missing and extra skills)
- If both lists are empty, F1 is `1.0`. If only one is empty, F1 is `0.0`.
- Matching is case-insensitive.

## Setup

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Env Setup

Add your Groq API key(s) in `.env`:

```env
Groq_API_KEYS=your_key_1,your_key_2
```

Multiple comma-separated keys are rotated automatically if one hits a rate limit or expires.

## How to Run

**Run seperate resume(s):**
```bash
python src/main.py 1
python src/main.py 1 2 5
```
Expected output in the terminal (does not create/overwrite `eval_result.json`):
```text
=== 1.txt ===
Score: 100.0% (Exact Match)

Name        MATCH  John Doe
Email       MATCH  john@example.com
Experience  MATCH  3.5
Skills      MATCH  (5 skills, F1: 1.0)
  Python, FastAPI, Docker, SQL, Git
```
If a field misses, it shows `Correct`, `Extracted`, and any `Missing` / `Extra` skills.

**Run full evals:**
```bash
python src/main.py
```
Expected output in the terminal:
```text
Evaluated 20 resumes in 44.98s
Exact matches: 14/20
Name: 100.0% | Email: 100.0% | Exp: 100.0%
Skills Avg F1: 98.29%
Overall Accuracy: 99.57%
Saved results to eval_result.json
```
The full report (overall metrics + per-resume breakdown) is saved in `eval_result.json` in the project root folder.
