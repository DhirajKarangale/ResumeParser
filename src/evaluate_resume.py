import json
from resume_extractor import extract_resume


def clean_text(value):
    if value is None:
        return None
    return " ".join(value.split()).lower()


def clean_exp(value):
    if value is None:
        return None
    return round(float(value), 1)


def compare_field(correct, extracted, matched):
    if matched:
        return {
            "correct": correct,
            "matched": True,
        }
    return {
        "correct": correct,
        "extracted": extracted,
        "matched": False,
    }


def compare_skills(expcted, predicted):
    gt = []
    for s in expcted:
        s = " ".join(s.split())
        if s:
            gt.append(s)

    pred = []
    for s in predicted:
        s = " ".join(s.split())
        if s:
            pred.append(s)

    pred_left = []
    for s in pred:
        pred_left.append(s.lower())

    matched = []
    missing = []
    for s in gt:
        key = s.lower()
        if key in pred_left:
            matched.append(s)
            pred_left.remove(key)
        else:
            missing.append(s)

    gt_left = []
    for s in gt:
        gt_left.append(s.lower())

    extra = []
    for s in pred:
        key = s.lower()
        if key in gt_left:
            gt_left.remove(key)
        else:
            extra.append(s)

    if len(gt) == 0 and len(pred) == 0:
        f1 = 1.0
    elif len(gt) == 0 or len(pred) == 0:
        f1 = 0.0
    else:
        precison = len(matched) / len(pred)
        recall = len(matched) / len(gt)
        if precison + recall > 0:
            f1 = 2 * precison * recall / (precison + recall)
        else:
            f1 = 0.0

    is_exact = len(missing) == 0 and len(extra) == 0
    if is_exact:
        return {
            "correct": gt,
            "matched": True,
            "f1": round(f1, 4),
        }

    return {
        "correct": gt,
        "extracted": pred,
        "missing": missing,
        "extra": extra,
        "matched": False,
        "f1": round(f1, 4),
    }


def evaluate_resume(resume_name):
    filename = str(resume_name)
    if not filename.endswith(".txt"):
        filename = filename + ".txt"

    try:
        with open(f"test_files/{filename}", "r", encoding="utf-8") as f:
            text = f.read()

        with open("test_files/ground_truth.json", "r", encoding="utf-8") as f:
            ground_truth = json.load(f)

        expected = ground_truth[filename]
        pred = json.loads(extract_resume(text))

        gt_name = expected.get("name")
        pred_name = pred.get("name")
        name_ok = clean_text(gt_name) == clean_text(pred_name)

        gt_email = expected.get("email")
        pred_email = pred.get("email")
        email_ok = clean_text(gt_email) == clean_text(pred_email)

        gt_exp = clean_exp(expected.get("total_years_of_experience"))
        pred_exp = clean_exp(pred.get("total_years_of_experience"))
        exp_ok = gt_exp == pred_exp

        skills = compare_skills(expected.get("skills", []), pred.get("skills", []))
        score = (int(name_ok) + int(email_ok) + int(exp_ok) + skills["f1"]) / 4 * 100

        return {
            "filename": filename,
            "score": round(score, 2),
            "exact_match": name_ok and email_ok and exp_ok and skills["matched"],
            "name": compare_field(gt_name, pred_name, name_ok),
            "email": compare_field(gt_email, pred_email, email_ok),
            "experience": compare_field(gt_exp, pred_exp, exp_ok),
            "skills": skills,
        }
    except Exception as e:
        return {
            "filename": filename,
            "score": 0.0,
            "exact_match": False,
            "error": str(e),
            "name": None,
            "email": None,
            "experience": None,
            "skills": None,
        }
