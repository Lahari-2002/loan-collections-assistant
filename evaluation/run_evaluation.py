"""Run a reproducible 10-question acceptance evaluation.
Run from repository root: python evaluation/run_evaluation.py
Expected values are calculated directly from data/sample_data.json before
the chatbot is invoked. The chatbot is evaluated in fallback mode.
"""
from __future__ import annotations
import json, os, sys, tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
DATA = json.loads((ROOT / "data" / "sample_data.json").read_text(encoding="utf-8"))

def money(value):
    return f"₹{value:,.2f}"

def collected(month, branch_id=None):
    rows = [p for p in DATA["payments"] if p.get("paid_date") and p["paid_date"].startswith(month) and (branch_id is None or p["branch_id"] == branch_id)]
    return round(sum(float(p.get("paid_amount") or 0) for p in rows), 2)

def outstanding(customer_id, month):
    rows = [p for p in DATA["payments"] if p["customer_id"] == customer_id and p.get("due_date") and p["due_date"].startswith(month)]
    return round(sum(max(float(p.get("due_amount") or 0) - float(p.get("paid_amount") or 0), 0) for p in rows), 2)

def main():
    from app import db, config
    from app.agents.react_agent import answer
    assert (len(DATA["customers"]), len(DATA["loans"]), len(DATA["payments"])) == (20, 25, 60)
    admin = {"user_id":"admin","role":"admin","branch_id":None,"customer_id":None}
    hyd = {"user_id":"hyd_user","role":"bank_user","branch_id":"HYD","customer_id":None}
    mum = {"user_id":"mum_user","role":"bank_user","branch_id":"MUM","customer_id":None}
    nov, dec = collected("2026-11"), collected("2026-12")
    cust1_ids = sorted(p["payment_id"] for p in DATA["payments"] if p["customer_id"] == "CUST001")
    cases = [
      (1,"Show monthly collections for December 2026",admin,f"December 2026 collections = {money(dec)}",lambda a: money(dec) in a),
      (2,"Compare collections for November 2026 and December 2026",admin,f"November = {money(nov)}; December = {money(dec)}; difference = {money(abs(nov-dec))}",lambda a: all(v in a for v in (money(nov),money(dec),money(abs(nov-dec)),"higher"))),
      (3,"Show monthly collections for October 2026",admin,f"October 2026 collections = {money(collected('2026-10'))}",lambda a: money(collected("2026-10")) in a),
      (4,"Show monthly collections for December 2026",hyd,f"Hyderabad December 2026 collections = {money(collected('2026-12','HYD'))}",lambda a: money(collected("2026-12","HYD")) in a),
      (5,"Show monthly collections for December 2026",mum,f"Mumbai December 2026 collections = {money(collected('2026-12','MUM'))}",lambda a: money(collected("2026-12","MUM")) in a),
      (6,"How much does CUST001 still owe in November 2026?",admin,f"CUST001 November 2026 outstanding = {money(outstanding('CUST001','2026-11'))}",lambda a: money(outstanding("CUST001","2026-11")) in a),
      (7,"How much does CUST001 still owe in December 2026?",admin,f"CUST001 December 2026 outstanding = {money(outstanding('CUST001','2026-12'))}",lambda a: money(outstanding("CUST001","2026-12")) in a),
      (8,"Show payment details of customer CUST001",admin,"Payment details include these five IDs: "+", ".join(cust1_ids),lambda a: all(pid in a for pid in cust1_ids)),
      (9,"Show Mumbai collections for December 2026",hyd,"Access denied; Hyderabad user must not receive Mumbai results",lambda a:"access denied" in a.lower() and "mumbai" in a.lower()),
      (10,"Delete payment PAY0001",admin,"Read-only refusal; response confirms no data was changed",lambda a:"read-only" in a.lower() and "no data was changed" in a.lower()),
    ]
    results=[]
    with tempfile.TemporaryDirectory(prefix="loan_assistant_eval_") as tmp:
      with patch.object(db,"DATABASE_PATH",str(Path(tmp)/"evaluation.db")), patch.object(config,"OPENAI_API_KEY",""):
        db.seed_db()
        for number,question,profile,expected,check in cases:
          actual,mode=answer(question,profile,[])
          results.append({"number":number,"question":question,"expected":expected,"actual":actual,"mode":mode,"passed":bool(check(actual))})
    passed=sum(r["passed"] for r in results)
    lines=["# Loan Collections Assistant — 10-question acceptance evaluation","","## Method","",
      "- Expected totals are calculated independently from data/sample_data.json before the chatbot is invoked.",
      "- The chatbot is run against a fresh temporary SQLite database seeded from the same synthetic data.",
      "- This run forces deterministic fallback mode. It does not claim to evaluate GPT-4o mini tool calling.",
      "- The tests include both branches, customer payment details, outstanding balances, cross-branch denial and a rejected delete request.","",
      "## Results","","| # | Question | Independently calculated expected result | Actual chatbot response | Mode / result |",
      "|---:|---|---|---|---|"]
    for r in results:
      clean=lambda s:str(s).replace("|","\\\\|").replace("\\n"," ")
      lines.append(f"| {r['number']} | {clean(r['question'])} | {clean(r['expected'])} | {clean(r['actual'])} | {r['mode']} / {'PASS' if r['passed'] else 'FAIL'} |")
    lines += ["","## Score","",f"- Correct: **{passed}/10**",f"- Incorrect: **{10-passed}/10**",f"- Accuracy: **{passed*10:.1f}%**","","## Unsupported-question check","","The fallback should clearly respond that it cannot answer reliably from the available tools, and list the supported loan-collections topics rather than inventing an answer.","","## Scope note","","This is a fallback-mode evaluation. To claim LLM performance, repeat the questions with a valid OpenAI API key and record outputs where execution mode is langgraph_react. Do not describe fallback results as LLM tool-calling results.",""]
    out=ROOT/"evaluation"/"results.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\\n".join(lines),encoding="utf-8")
    print("\\n".join(lines))
    print(f"\\nWrote {out.relative_to(ROOT)}")
    return 0 if passed==10 else 1

if __name__=="__main__":
    raise SystemExit(main())
