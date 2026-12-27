import json
import re
from datetime import date
from constants import ResumeData
from llm import call_llm
from prompts import prompt_experiance_extraction, prompt_profile_extraction


def to_float(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    if match:
        return float(match.group())
    return None


def parse_year_month(value, today):
    if not value or not isinstance(value, str):
        return None
    v = value.strip().lower()
    if v == "present":
        return (today.year, today.month, True)

    match = re.match(r"^(\d{4})(?:[-/.](\d{1,2})(?:[-/.]\d{1,2})?)?$", v)
    if match:
        year = int(match.group(1))
        if not match.group(2):
            return (year, 1, False)
        month = int(match.group(2))
        if month >= 1 and month <= 12:
            return (year, month, True)
        return None

    match = re.match(r"^(\d{1,2})[-/.](\d{4})$", v)
    if match:
        month = int(match.group(1))
        year = int(match.group(2))
        if month >= 1 and month <= 12:
            return (year, month, True)
        return None

    return None


def get_months_range(start_date, end_date, today):
    start = parse_year_month(start_date, today)
    end = parse_year_month(end_date, today)
    if not start or not end:
        return None

    sy, sm, s_has_month = start
    ey, em, e_has_month = end
    start_idx = sy * 12 + sm - 1

    if not e_has_month:
        if not s_has_month and ey > sy:
            end_idx = ey * 12
        else:
            end_idx = ey * 12 + 12
    else:
        end_idx = ey * 12 + em

    now_idx = today.year * 12 + today.month - 1
    if start_idx > now_idx:
        return None

    if end_idx > now_idx + 1:
        end_idx = now_idx + 1
    if end_idx > start_idx:
        return (start_idx, end_idx)
    return None


def merge_intervals(intervals):
    if len(intervals) == 0:
        return 0
    intervals.sort()
    start, end = intervals[0]
    total = 0
    for s, e in intervals[1:]:
        if s <= end:
            if e > end:
                end = e
        else:
            total = total + (end - start)
            start, end = s, e
    return total + (end - start)


def calculate_experiance(experiences, stated_years, today):
    work_spans = []
    intern_spans = []
    work_extra = 0.0
    intern_extra = 0.0
    has_work = False
    has_intern = False

    for exp in experiences:
        if not isinstance(exp, dict):
            continue
        is_intern = bool(exp.get("is_internship"))
        if is_intern:
            has_intern = True
        else:
            has_work = True

        span = get_months_range(exp.get("start_date"), exp.get("end_date"), today)
        if span:
            if is_intern:
                intern_spans.append(span)
            else:
                work_spans.append(span)
            continue

        months = to_float(exp.get("duration_months"))
        if months and months > 0:
            if is_intern:
                intern_extra = intern_extra + months
            else:
                work_extra = work_extra + months

    work_months = merge_intervals(work_spans) + work_extra
    intern_months = merge_intervals(intern_spans) + intern_extra

    if work_months > 0:
        calculated = round(work_months / 12, 1)
    else:
        calculated = None

    if stated_years is not None and stated_years >= 0:
        stated = round(stated_years, 1)
    else:
        stated = None

    if calculated is not None and stated is not None:
        if calculated > stated:
            return calculated
        return stated
    if calculated is not None:
        return calculated
    if has_intern and not has_work:
        intern_years = round(intern_months / 12, 1)
        if stated is not None and stated > intern_years + 0.5:
            return stated
        return 0.0
    return stated


def same_skill(a, b):
    if a.lower() != b.lower():
        return False
    if a.isupper() or a.islower() or b.isupper() or b.islower():
        return True
    a_caps = []
    for c in a:
        a_caps.append(c.isupper())
    b_caps = []
    for c in b:
        b_caps.append(c.isupper())
    return a_caps == b_caps


def is_redundnt(short, full):
    s_words = short.lower().split()
    f_words = full.lower().split()
    if len(f_words) > len(s_words) and short[0].isupper() and f_words[-len(s_words):] == s_words:
        return True

    has_upper = False
    for c in short:
        if c.isupper():
            has_upper = True
            break

    if " " not in short and has_upper and len(short) >= 3:
        full_words = []
        for w in re.split(r"[\s/-]+", full.lower()):
            if w:
                full_words.append(w)
        short_lower = short.lower()
        if short_lower in full_words:
            return False
        if len(full_words) >= 2:
            acronym = ""
            for w in full_words:
                acronym = acronym + w[0]
            if short_lower == acronym:
                return True
        if len(full_words) == 2:
            for i in range(1, len(short_lower)):
                if full_words[0].startswith(short_lower[:i]) and full_words[1].startswith(short_lower[i:]):
                    return True

    return False


def clean_skills(skills):
    cleaned = []
    for raw in skills:
        if not isinstance(raw, str):
            continue
        skill = " ".join(raw.split()).strip(" \t\r\n.,;:-")
        if not skill:
            continue

        skip = False
        for s in cleaned:
            if same_skill(skill, s) or is_redundnt(skill, s):
                skip = True
                break
        if skip:
            continue

        new_list = []
        for s in cleaned:
            if not is_redundnt(s, skill):
                new_list.append(s)
        cleaned = new_list
        cleaned.append(skill)
    return cleaned


def ask_llm_json(prompt):
    res = call_llm(prompt)
    if not res["success"]:
        raise RuntimeError(f"LLM call failed: {res['data']}")
    data = json.loads(res["data"])
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object from LLM")
    return data


def extract_resume(resume_text):
    exp_data = ask_llm_json(prompt_experiance_extraction(resume_text))
    profile_data = ask_llm_json(prompt_profile_extraction(resume_text))

    experiences = exp_data.get("experiences")
    if not experiences:
        experiences = []
    stated_years = to_float(exp_data.get("stated_experience_years"))
    total_exp = calculate_experiance(experiences, stated_years, date.today())

    raw_skills = profile_data.get("skills")
    if not raw_skills:
        raw_skills = []
    skills = clean_skills(raw_skills)

    return ResumeData(
        name=profile_data.get("name"),
        email=profile_data.get("email"),
        total_years_of_experience=total_exp,
        skills=skills,
    ).model_dump_json()
