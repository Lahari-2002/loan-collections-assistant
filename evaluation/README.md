# Evaluation guide

From the repository root, run:

```powershell
python evaluation/run_evaluation.py
```

The script independently calculates expected totals from `data/sample_data.json`, creates a fresh temporary SQLite database, seeds the synthetic data, invokes the chatbot in deterministic fallback mode, checks the actual answers, and writes `evaluation/results.md` with all ten questions, expected answers, actual answers, execution modes, pass/fail results and the score.

The temporary database is discarded after the run; the normal local database is not changed.

**Honesty note:** This evaluation forces deterministic fallback mode and does not measure GPT-4o mini. The application uses the LangGraph ReAct agent when an OpenAI API key is configured. If you want to report LLM performance, run a separate evaluation with the key configured and record those results separately. Never label fallback results as LLM tool-calling results.

The ten scored cases cover all-branch and branch-scoped collections, a month comparison, customer outstanding balances, customer payment details, cross-branch access denial and a rejected delete request. Test an unsupported question separately as an additional demonstration.
