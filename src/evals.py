import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from evaluate_resume import evaluate_resume

output_file = "eval_result.json"


def run_evals():
    with open("test_files/ground_truth.json", "r", encoding="utf-8") as f:
        ground_truth = json.load(f)

    filenames = list(ground_truth.keys())
    start = time.time()

    pool = ThreadPoolExecutor(max_workers=4)
    results = list(pool.map(evaluate_resume, filenames))
    pool.shutdown()

    elapsed = round(time.time() - start, 2)
    total = len(results)

    exact = 0
    name_ok = 0
    email_ok = 0
    exp_ok = 0
    skills_f1_sum = 0.0
    score_sum = 0.0

    for r in results:
        if r["exact_match"]:
            exact = exact + 1
        if r["name"] and r["name"]["matched"]:
            name_ok = name_ok + 1
        if r["email"] and r["email"]["matched"]:
            email_ok = email_ok + 1
        if r["experience"] and r["experience"]["matched"]:
            exp_ok = exp_ok + 1
        if r["skills"]:
            skills_f1_sum = skills_f1_sum + r["skills"]["f1"]
        score_sum = score_sum + r["score"]

    if total > 0:
        name_acc = round(name_ok / total * 100, 2)
        email_acc = round(email_ok / total * 100, 2)
        exp_acc = round(exp_ok / total * 100, 2)
        skills_avg_f1 = round(skills_f1_sum / total * 100, 2)
        overal_acc = round(score_sum / total, 2)
    else:
        name_acc = 0.0
        email_acc = 0.0
        exp_acc = 0.0
        skills_avg_f1 = 0.0
        overal_acc = 0.0

    report = {
        "overall_metrics": {
            "total_resumes": total,
            "exact_matches": exact,
            "name_accuracy": name_acc,
            "email_accuracy": email_acc,
            "exp_accuracy": exp_acc,
            "skills_avg_f1": skills_avg_f1,
            "overall_accuracy": overal_acc,
            "wall_time_sec": elapsed,
        },
        "results": results,
    }

    if os.path.exists(output_file):
        os.remove(output_file)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Evaluated {total} resumes in {elapsed}s")
    print(f"Exact matches: {exact}/{total}")
    print(f"Name: {name_acc}% | Email: {email_acc}% | Exp: {exp_acc}%")
    print(f"Skills Avg F1: {skills_avg_f1}%")
    print(f"Overall Accuracy: {overal_acc}%")
    print(f"Saved results to {output_file}")

    return report
