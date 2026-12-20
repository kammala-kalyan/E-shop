"""Live project progress, worked out from the files that really exist.

python progress.py          show it once
python progress.py --watch  refresh every 5 seconds (Ctrl+C to stop)
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP, WEB, EVAL = ROOT / "backend/app", ROOT / "frontend", ROOT / "backend/eval"


def has(*paths):
    return [p.exists() and (p.is_dir() or p.stat().st_size > 0) for p in paths]


def env_has(path, text):
    return path.exists() and text in path.read_text(encoding="utf-8")


def comparison():
    """30 products x 2 systems to write, the same 60 pages to audit, then the summary."""
    def load(name):
        try:
            return json.loads((EVAL / "results" / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):  # missing, or being written right now
            return {}
    written = sum(len(v) for v in load("content.json").values())
    audited = len(load("content_audit.json"))
    summary = load("content_summary.json").get("products", 0) >= 30
    detail = f"{written}/60 pages written, {audited}/60 audited"
    return [0.6 * min(written / 60, 1) + 0.35 * min(audited / 60, 1) + 0.05 * summary], detail


def tasks():
    """(name, share of the project in %, checks). The shares are estimates of effort."""
    return [
        ("Architecture diagram", 5, has(WEB / "public/architecture.html")),
        ("JSON validation + injection filter", 10, has(APP / "schemas.py", APP / "intake.py", APP / "injection.py")),
        ("LangGraph agents + checks", 20, has(APP / "graph.py", APP / "prompts.py", APP / "checks.py", APP / "llm.py")),
        ("Chatbot + API", 8, has(APP / "chatbot.py", APP / "main.py", APP / "service.py")),
        ("Firebase database + login code", 8, has(APP / "firebase.py", ROOT / "firestore.rules", ROOT / "backend/make_admin.py")),
        ("Website (shop + admin)", 17, has(WEB / "app/page.tsx", WEB / "app/products/[id]/page.tsx", WEB / "app/admin/new/page.tsx",
                                           WEB / "app/admin/products/[id]/page.tsx", WEB / ".next/BUILD_ID")),
        ("Automated tests", 5, has(ROOT / "backend/tests/test_rules.py", ROOT / "backend/tests/test_workflow.py")),
        ("Evaluation: LLM judge", 7, has(EVAL / "judge_claims.py", EVAL / "results/judge_nli.json", EVAL / "results/judge_gemini-3.1-flash-lite.json")),
        ("Evaluation: single prompt vs agents", 8, comparison()),
        ("README + Docker", 5, has(ROOT / "README.md", ROOT / "backend/Dockerfile")),
        ("Your real Firebase project", 3, has(ROOT / "backend/serviceAccount.json")),
        ("Online deployment", 4, [env_has(ROOT / "README.md", "**Live demo:** https://")]),
    ]


def show():
    print("PROJECT PROGRESS   " + time.strftime("%H:%M:%S") + "\n")
    total = 0.0
    for name, share, checks in tasks():
        detail = f"{share}% of project"
        if isinstance(checks, tuple):
            checks, extra = checks
            detail += f", {extra}"
        done = sum(checks) / len(checks)
        total += share * done
        mark = "DONE" if done == 1 else "TO DO" if done == 0 else "PART"
        print(f"  {mark:<6}{name:<38}{done:>5.0%}   ({detail})")
    filled = round(total / 2.5)
    print(f"\n  [{'#' * filled}{'-' * (40 - filled)}]")
    print(f"  Done: {total:.0f}%    Left: {100 - total:.0f}%\n")


if __name__ == "__main__":
    try:
        while True:
            if "--watch" in sys.argv:
                os.system("cls" if os.name == "nt" else "clear")
            show()
            if "--watch" not in sys.argv:
                break
            time.sleep(5)
    except KeyboardInterrupt:
        pass
