# Notes

## 1. Approach & Model Choice
- **How did I approach the task?**

  I used the LLM to read the resume and Python to do the math. First, I send two prompts to Groq:
  1. One prompt gets all work date ranges.
  2. One prompt gets `name`, `email`, and `skills`.

  Then Python merges overlapping dates to calculate `total_years_of_experience` and cleans the skills list.

- **Why did I choose an LLM API?**

  Because the project needs to run easily on any machine with no heavy setup.
  - **Why not rule-based / regex:**
    - We would have to do a lot of hard coding and add lots of keywords, and still miss edge cases.
    - If there are multiple names or emails (like references), or they are not in the header, rules pick the wrong one.
    - Resumes often have diffrent experiance numbers in the header, summary, and job list. Rules can also wrongly count internships, training, or apprenticeships as full-time work.
    - Rules usually only read the skills section and miss skills in projects or experience. They also confuse normal words with skills (like "go" in "go through the code" counted as the "Go" programming language).
  - **Why not a classical model:** Needs training data and takes time to build and tune, and it still struggles with messy or new resume formats.
  - **Why not a small local model:** Hard to set up because of big downloads and needing good hardware to run it smoothly.

## 2. Key Decisions
- **Decision 1: What decision did I make in the codebase, and what alternative did I reject?**

  I used two separate LLM prompts (`prompt_experiance_extraction` and `prompt_profile_extraction`) instead of one big prompt for everything. One single prompt was too long and the model sometimes missed skills or messed up dates. Splitting it made each task simpler and more accurate.

- **Decision 2: What decision did I make in the codebase, and what alternative did I reject?**

  I let Python calculate `total_years_of_experience` (`calculate_experiance` and `merge_intervals`) instead of asking the LLM to return the final number. LLMs are bad at date math and can double-count overlapping jobs or count internships by mistake. So the LLM only pulls out the dates, and Python does the actual math.

## 3. Evaluation Dataset
- **How did I create the 20+ resume evaluation set (and hand-written ground truth)?**

  I put 20 text resumes (`1.txt` to `20.txt`) in `test_files/`. I started with my own real resume (`1.txt`) which has lots of skills, and made 19 other resumes to test diffrent layouts and tricky edge cases—like missing name, missing email, missing experience, zero experience (fresher), no skills, all-caps names, and non-English characters.

  Then I went through each resume manualy and wrote the expected `name`, `email`, `total_years_of_experience`, and `skills` into `test_files/ground_truth.json`.

## 4. Evaluation Results
- **What is the accuracy per field?**

  From `eval_result.json` across 20 resumes (14/20 exact matches, 99.57% overall):
  - `name`: 100.0%
  - `email`: 100.0%
  - `total_years_of_experience`: 100.0%
  - `skills`: 98.29% (avg F1 score)

  **F1 Score:**
  It's a score from 0 to 1 (we multiply it by 100 to show it as a percentage) that checks how close the extracted skills are to the expected skills. It balances both wrong extra skills and missed skills:
  - Precision = matched / extracted (how many extracted skills were right)
  - Recall = matched / expected (how many expected skills were found)
  - F1 = 2 * (precision * recall) / (precision + recall)

## 5. Error Analysis (5 Worst Failures)
`name`, `email`, and `total_years_of_experience` are correct for all 20 resumes. Mostly the issue is missing or extra skills during extraction.

1. **`1.txt` (Score: 97.42, Skills F1: 0.8969):**

   Missed 18 skills (like `Agentic AI`, `Tools`, `Text-to-SQL`, `Snowflake`, `Pydantic`, `Voice AI`, `Anthropic`, `Claude`) and pulled `Vertex AI`, `Cloud Run` without the `GCP` prefix. This resume is super packed with 105 skills, and some were category labels (`Agentic AI:`) or hidden inside project bullets, so the LLM missed a few.

2. **`17.txt` (Score: 98.53, Skills F1: 0.9412):**

   Missed `Firebase` and pulled extra `Firebase analytics`. The resume says `"Integrated Firebase analytics"` in an experience bullet, so the LLM grabbed the longer phrase instead of just `Firebase`.

3. **`8.txt` (Score: 98.69, Skills F1: 0.9474):**

   Missed `Clinical Informatics`. It only showed up in the Summary sentence (`"Clinical informatics professional..."`), so the LLM treated it as a role description instead of a skill.

4. **`12.txt` (Score: 98.81, Skills F1: 0.9524):**

   Missed nothing, but pulled extra `Machine Learning`. It came from the job title `"Machine Learning Intern"`, and the LLM counted it as a skill even though it wasn't in our expected list.

5. **`10.txt` (Score: 98.91, Skills F1: 0.9565):**

   Missed `Server-Side Rendering`. It was hidden in lowercase inside an experience bullet (`"optimized server-side rendering performance"`) instead of the Skills section, so the LLM skipped it as normal text.

## 6. Failed Experiment
- **What change did I try that did not help?**

  I tried making the skills prompt (`src/prompts.py`) stricter by adding more rules to exclude job titles, industry words (like `"B2B payments"`), and descriptive summary phrases, and to keep full multi-word names as written. I hoped it would remove extra wrong skills, but instead the LLM got too careful and missed more real skills on `1.txt` (and even grabbed longer phrases like `"Firebase analytics"` on `17.txt`).

- **Before and after numbers:**

  - Exact matches: Before `15/20` | After `14/20`
  - Skills avg F1: Before `98.69%` | After `98.29%`
  - Overall accuracy: Before `99.67%` | After `99.57%`

## 7. Known Issue / Limitation
- **What is one thing that is currently wrong or unfinished in the code?**

  - **Skill extraction is not 100% consistent:** Sometimes the LLM misses skills that are written inside Summary or Experience bullets, or pulls extra words from job titles.
  - **Only works on `.txt` files:** Right now it cannot read PDF or DOCX resumes.

## 8. Next Steps
- **What would I do with another day?**

  - Add PDF and DOCX support so it can parse real resume files, not just `.txt`.
  - Improve skill extraction by splitting long resumes or doing a quick second check so fewer skills get missed in Summary and Experience sections.
  - Add more messy test resumes (multi-column layouts, different languages, scanned PDFs) to test edge cases better.
  - Add multiple extraction modes so the user can choose:
    - Multiple LLM providers (not just Groq).
    - A deterministic mode, letting the user switch between the current hybrid mode (LLM + deterministic) or fully deterministic.
