import sys
import llm
from evals import run_evals
from evaluate_resume import evaluate_resume


def prnt_result(result):
    print(f"\n=== {result['filename']} ===")
    if "error" in result:
        print(f"Error: {result['error']}")
        return

    if result["exact_match"]:
        status = "Exact Match"
    else:
        status = "Partial Match"
    print(f"Score: {result['score']}% ({status})\n")

    for label, key in [("Name", "name"), ("Email", "email"), ("Experience", "experience")]:
        field = result[key]
        if field["matched"]:
            print(f"{label:<11} MATCH  {field['correct']}")
        else:
            print(f"{label:<11} MISS")
            print(f"  Correct:   {field['correct']}")
            print(f"  Extracted: {field['extracted']}")

    skills = result["skills"]
    if skills["matched"]:
        print(f"{'Skills':<11} MATCH  ({len(skills['correct'])} skills, F1: {skills['f1']})")
        if skills["correct"]:
            print(f"  {', '.join(skills['correct'])}")
    else:
        print(f"{'Skills':<11} MISS   (F1: {skills['f1']})")
        if skills["missing"]:
            print(f"  Missing: {', '.join(skills['missing'])}")
        if skills["extra"]:
            print(f"  Extra:   {', '.join(skills['extra'])}")


def run_test():
    llm.init()

    if len(sys.argv) == 1:
        run_evals()
        return

    for name in sys.argv[1:]:
        result = evaluate_resume(name)
        prnt_result(result)


run_test()
