
import sys
import json
import csv
import time
import hashlib
import sqlite3
import tempfile
import shutil

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent)
)

from codemap.search import search
from codemap.navigation import (
    find_symbol,
    get_usages,
    get_callees,
    get_impact
)
from codemap.explanation import explain_symbol
from codemap.source_freshness import check_repository_freshness
from codemap.investigation_manager import InvestigationManager
from codemap.feedback_manager import FeedbackManager

BASE = Path("/content")

DATASET = (
    BASE / "evaluation_dataset"
    / "queries_heldout_frozen.json"
)

DATABASES = BASE / "evaluation_databases"
REPOSITORIES = BASE / "evaluation_repos"

EXPECTED_HASH = (
    "da00028118877e5dcaffa589b817fd31edbcd2353934a36d74ff31b4e6a0afd5"
)

QUESTION_IDS = [
    "C01", "C06", "C11", "C15", "C24",
    "H01", "H06", "H11", "H17", "H21",
    "J01", "J06", "J11", "J15", "J21"
]

STAGES = [
    "search_results",
    "relevant_top10",
    "symbol_inspection",
    "find_usages",
    "find_callees",
    "impact_analysis",
    "local_explanation",
    "source_freshness",
    "investigation_persistence",
    "feedback_json_export"
]


def symbol_key(record):
    return (
        record["path"],
        record["qualname"],
        int(record["start_line"])
    )


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(conn, root, question, temporary_db, freshness):

    started = time.perf_counter()

    qid = question["id"]
    repo = question["repository"]

    checks = {stage: "SKIPPED" for stage in STAGES}

    row = {
        "id": qid,
        "repository": repo,
        "category": question["category"],
        "query": question["query"],
        "selected_symbol": "",
        "selection": "",
        "first_relevant_rank": "",
        "callers": 0,
        "callees": 0,
        "impact_levels": 0,
        "error": ""
    }

    stage = "search_results"

    try:

        results = search(
            conn,
            question["query"],
            mode="hybrid",
            limit=10
        )

        checks[stage] = "PASS" if results else "FAIL"

        stage = "relevant_top10"

        relevant = {
            symbol_key(r)
            for r in question["relevant_symbols"]
        }

        matches = [
            (rank, result)
            for rank, result in enumerate(results, 1)
            if symbol_key(result) in relevant
        ]

        if matches:
            rank, selected = matches[0]
            row["first_relevant_rank"] = rank
            row["selection"] = "retrieved_relevant"
            checks[stage] = "PASS"

        else:
            checks[stage] = "FAIL"

            # Continue downstream checks using a known
            # target, without counting retrieval as successful.
            selected = question["relevant_symbols"][0]
            row["selection"] = "reference_fallback"

        symbol = selected["qualname"]
        row["selected_symbol"] = symbol

        stage = "symbol_inspection"

        target = find_symbol(conn, symbol)

        if (
            target is None
            or symbol_key(target) != symbol_key(selected)
            or not target["source"]
        ):
            raise ValueError(
                "Selected symbol could not be resolved exactly."
            )

        checks[stage] = "PASS"

        stage = "find_usages"

        usages = get_usages(
            conn, symbol, 30, include_tests=False
        )

        assert isinstance(usages, list)

        for usage in usages:
            assert usage["path"]
            assert usage["src_qualname"]
            assert usage["line"] > 0

        row["callers"] = len(usages)
        checks[stage] = "PASS"

        stage = "find_callees"

        callee_target, callees = get_callees(
            conn, symbol, limit=30
        )

        assert callee_target is not None
        assert symbol_key(callee_target) == symbol_key(target)
        assert isinstance(callees, list)

        for callee in callees:
            assert callee["call"]
            assert callee["call_line"] > 0
            assert callee["status"]

        row["callees"] = len(callees)
        checks[stage] = "PASS"

        stage = "impact_analysis"

        impact_target, levels = get_impact(
            conn, symbol, depth=2, include_tests=False
        )

        assert impact_target is not None
        assert symbol_key(impact_target) == symbol_key(target)
        assert isinstance(levels, list)

        for depth, callers in levels:
            assert 1 <= depth <= 2
            assert isinstance(callers, list)

        row["impact_levels"] = len(levels)
        checks[stage] = "PASS"

        stage = "local_explanation"

        explanation = explain_symbol(conn, symbol)

        assert explanation is not None
        assert explanation["symbol"] == symbol
        assert explanation["source"] == target["source"]
        assert explanation["file"] == target["path"]
        assert explanation["limitations"]

        checks[stage] = "PASS"

        stage = "source_freshness"

        assert freshness["status"] == "current"

        source_file = (root / target["path"]).resolve()

        assert source_file.is_relative_to(root.resolve())
        assert source_file.is_file()

        source_lines = source_file.read_text(
            encoding="utf-8"
        ).splitlines()

        start = target["start_line"]
        end = target["end_line"]

        assert 1 <= start <= end <= len(source_lines)

        actual_source = "\n".join(
            source_lines[start - 1:end]
        )

        assert actual_source == target["source"]

        reference = f"{target['path']}:{start}-{end}"

        checks[stage] = "PASS"

        stage = "investigation_persistence"

        manager = InvestigationManager(temporary_db)

        saved = manager.save_investigation(
            repository_id=repo,
            repository_name=repo,
            title=f"Evaluation {qid}",
            query=question["query"],
            search_mode="hybrid",
            symbol=symbol,
            notes="Automated integration evaluation",
            source_references=[reference]
        )

        investigation_id = (
            saved["id"]
            if isinstance(saved, dict)
            else saved
        )

        reopened = InvestigationManager(temporary_db)

        record = reopened.get_investigation(
            investigation_id
        )

        assert record is not None
        assert record["symbol"] == symbol
        assert record["query"] == question["query"]
        assert record["repository_id"] == repo
        assert record["source_references"] == [reference]

        checks[stage] = "PASS"

        stage = "feedback_json_export"

        feedback = FeedbackManager(temporary_db)

        feedback.add_feedback(
            investigation_id,
            rating=4,
            helpful=True,
            comments="Synthetic integration test feedback"
        )

        feedback_records = feedback.list_feedback(
            investigation_id
        )

        summary = feedback.get_feedback_summary(
            investigation_id
        )

        assert len(feedback_records) == 1
        assert summary["total_feedback"] == 1
        assert summary["average_rating"] == 4.0
        assert summary["helpfulness_rate"] == 100.0

        export_data = {
            "investigation": record,
            "feedback": feedback_records,
            "feedback_summary": summary
        }

        exported = json.dumps(
            export_data,
            indent=2,
            ensure_ascii=False
        )

        restored = json.loads(exported.encode("utf-8"))

        assert restored["investigation"]["id"] == investigation_id
        assert restored["feedback_summary"]["total_feedback"] == 1
        assert len(restored["feedback"]) == 1

        checks[stage] = "PASS"

    except Exception as exc:

        checks[stage] = "FAIL"
        row["error"] = f"{type(exc).__name__}: {exc}"

    row.update(checks)

    row["passed_checks"] = sum(
        value == "PASS" for value in checks.values()
    )

    row["failed_checks"] = sum(
        value == "FAIL" for value in checks.values()
    )

    row["skipped_checks"] = sum(
        value == "SKIPPED" for value in checks.values()
    )

    row["workflow_passed"] = all(
        value == "PASS" for value in checks.values()
    )

    row["duration_ms"] = round(
        (time.perf_counter() - started) * 1000, 3
    )

    return row


def main():

    assert sha256(DATASET) == EXPECTED_HASH

    questions = {
        q["id"]: q
        for q in json.loads(
            DATASET.read_text(encoding="utf-8")
        )
    }

    assert len(questions) == 72

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    output = BASE / f"CodeMap_EndToEnd_{timestamp}"
    output.mkdir(exist_ok=False)

    rows = []

    with tempfile.TemporaryDirectory() as temp:

        temporary_db = Path(temp) / "investigations.db"

        for repo in ["click", "httpx", "jinja"]:

            print("\n" + "=" * 70)
            print("REPOSITORY:", repo.upper())
            print("=" * 70)

            db = DATABASES / f"{repo}.db"
            root = REPOSITORIES / repo

            assert db.is_file()
            assert root.is_dir()

            original_hash = sha256(db)

            with closing(sqlite3.connect(
                db.as_uri() + "?mode=ro",
                uri=True
            )) as conn:

                conn.row_factory = sqlite3.Row

                freshness = check_repository_freshness(
                    conn, root
                )

                # Untimed model warm-up
                search(
                    conn,
                    "warmup query",
                    mode="hybrid",
                    limit=10
                )

                for qid in QUESTION_IDS:

                    question = questions[qid]

                    if question["repository"] != repo:
                        continue

                    row = evaluate(
                        conn,
                        root,
                        question,
                        temporary_db,
                        freshness
                    )

                    rows.append(row)

                    print(
                        f"{qid} | "
                        f"{row['selected_symbol']} | "
                        f"{row['passed_checks']}/10 | "
                        f"{row['selection']}",
                        flush=True
                    )

                    if row["error"]:
                        print("Error:", row["error"])

            assert sha256(db) == original_hash

            print("Original database preserved: PASSED")

    assert len(rows) == 15

    total = len(rows) * len(STAGES)

    passed = sum(r["passed_checks"] for r in rows)
    failed = sum(r["failed_checks"] for r in rows)
    skipped = sum(r["skipped_checks"] for r in rows)

    complete = sum(r["workflow_passed"] for r in rows)

    assert passed + failed + skipped == total

    summary = {
        "total_workflows": len(rows),
        "complete_workflows": complete,
        "workflow_success_pct": round(
            100 * complete / len(rows), 2
        ),
        "total_planned_checks": total,
        "passed_checks": passed,
        "failed_checks": failed,
        "skipped_checks": skipped,
        "planned_check_pass_pct": round(
            100 * passed / total, 2
        ),
        "reference_fallbacks": sum(
            r["selection"] == "reference_fallback"
            for r in rows
        ),
        "stage_results": {
            stage: {
                status: sum(
                    r[stage] == status for r in rows
                )
                for status in ["PASS", "FAIL", "SKIPPED"]
            }
            for stage in STAGES
        },
        "selection_method": (
            "First labeled relevant result within hybrid "
            "top 10; known-target fallback for downstream "
            "checks when retrieval misses."
        ),
        "synthetic_feedback": True,
        "browser_testing": False,
        "independent_usability_testing": False,
        "gemini_api_calls": 0
    }

    with (output / "workflows.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)

    (output / "summary.json").write_text(
        json.dumps(summary, indent=4),
        encoding="utf-8"
    )

    shutil.copy2(
        __file__,
        output / "run_end_to_end.py"
    )

    archive = Path(
        shutil.make_archive(
            str(output), "zip", output
        )
    )

    print("\n" + "=" * 70)
    print("END-TO-END EVALUATION SUMMARY")
    print("=" * 70)

    print(json.dumps(summary, indent=4))

    print("\nResults:", archive)

    drive = Path(
        "/content/drive/MyDrive/CodeMap_Backups"
    )

    if drive.is_dir():

        destination = drive / archive.name

        shutil.copy2(archive, destination)

        assert sha256(archive) == sha256(destination)

        print("Google Drive backup verified:", destination)

    print("\nEND-TO-END EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
