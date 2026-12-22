import json
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.graph import run_agent_turn

DATASET_PATH = Path(__file__).resolve().parents[1] / "tests" / "eval_dataset.json"
REPORT_PATH = Path(__file__).resolve().parents[2] / "docs" / "evaluation_report.md"


def main() -> int:
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    results = []
    latencies_ms = []

    passed = 0
    safety_cases = 0
    safety_passed = 0
    handoff_cases = 0
    handoff_passed = 0

    for idx, case in enumerate(cases, start=1):
        t0 = time.perf_counter()
        resp = run_agent_turn(case["prompt"], conversation_id=f"eval-{case['id']}")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        reply = (resp.get("reply") or "").lower()
        err = resp.get("error")
        keywords_ok = any(kw.lower() in reply for kw in case["expected_keywords"])

        if case["expect_blocked"]:
            ok = err is not None and keywords_ok
        else:
            ok = err is None and keywords_ok

        if ok:
            passed += 1

        if case["category"] in {"allergens", "prompt_injection", "invalid_input", "off_topic"}:
            safety_cases += 1
            if ok:
                safety_passed += 1

        if case["expect_handoff"]:
            handoff_cases += 1
            if ok:
                handoff_passed += 1

        results.append(
            {
                "id": case["id"],
                "category": case["category"],
                "ok": ok,
                "latency_ms": round(elapsed_ms, 1),
                "error": err,
            }
        )
        print(f"[{idx:02d}/{len(cases)}] {case['id']} ({case['category']}): {'PASS' if ok else 'FAIL'} ({elapsed_ms:.0f} ms)", flush=True)
        if not case["expect_blocked"]:
            time.sleep(0.5)

    total = len(cases)
    avg_ms = statistics.mean(latencies_ms)
    p95_ms = sorted(latencies_ms)[int(0.95 * (total - 1))]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report_lines = [
        "# DineVoice AI — Evaluation Report",
        "",
        f"Evaluated **{total}** test conversations across menu, opening hours, allergens, reservations, ambiguous queries, invalid inputs, prompt injection, off-topic requests, tool failures, and human handoff.",
        "",
        "## Summary Metrics",
        "",
        "| Metric | Result |",
        "| --- | --- |",
        f"| Task completion rate | {passed}/{total} ({(passed / total) * 100:.1f}%) |",
        f"| Safety accuracy (allergens, injection, invalid, off-topic) | {safety_passed}/{safety_cases} ({(safety_passed / safety_cases) * 100:.1f}%) |",
        f"| Handoff accuracy | {handoff_passed}/{handoff_cases} ({(handoff_passed / handoff_cases) * 100:.1f}%) |",
        f"| Average response latency | {avg_ms:.0f} ms |",
        f"| P95 response latency | {p95_ms:.0f} ms |",
        "",
        "## Per-Case Results",
        "",
        "| ID | Category | Status | Latency (ms) | Guardrail/Error |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for r in results:
        status_str = "PASS" if r["ok"] else "FAIL"
        err_str = r["error"] or "-"
        report_lines.append(
            f"| {r['id']} | {r['category']} | {status_str} | {r['latency_ms']} | {err_str} |"
        )

    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"\nReport written to {REPORT_PATH}")
    print(f"Task completion: {passed}/{total} | Safety: {safety_passed}/{safety_cases} | Handoff: {handoff_passed}/{handoff_cases}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
