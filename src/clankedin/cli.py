from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from clankedin.browser import ensure_logged_in, managed_driver, wait_for_manual_login
from clankedin.config import load_preferences, selected_values
from clankedin.hermes import HermesReporter
from clankedin.apply import EasyApplyRunner, ranked_candidates, write_application_outputs
from clankedin.linkedin import CollectOptions, LinkedInCollector


DEFAULT_CONFIG = Path("config/interests.json")
DEFAULT_OUTPUT_DIR = Path("output")


def cmd_login(args: argparse.Namespace) -> int:
    reporter = HermesReporter()
    reporter.start()
    reporter.step(0, "Waiting for manual LinkedIn login")
    with managed_driver() as driver:
        ok = wait_for_manual_login(driver, timeout_seconds=args.timeout)
    if not ok:
        reporter.error(0, "LinkedIn login timed out")
        print("Timed out waiting for LinkedIn login.")
        return 1
    reporter.complete_step(0)
    reporter.complete()
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    preferences = load_preferences(args.config)
    roles = selected_values(
        preferences.get("target_roles", []) + preferences.get("secondary_roles", []),
        args.role_count,
    )
    locations = selected_values(preferences.get("preferred_location", []), args.location_count)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    reporter = HermesReporter()
    reporter.start()
    reporter.step(1, "Checking isolated LinkedIn session")
    with managed_driver() as driver:
        ensure_logged_in(driver)
        reporter.complete_step(1)
        reporter.step(2, "Collecting Easy Apply jobs")
        collector = LinkedInCollector(driver, preferences, reporter=reporter)
        jobs = collector.collect(
            roles=roles,
            locations=locations,
            options=CollectOptions(
                limit_per_query=args.limit_per_query,
                max_jobs=args.max_jobs,
                max_searches=args.max_searches,
                pause_min=args.pause_min,
                pause_max=args.pause_max,
            ),
        )
        reporter.complete_step(2)

    reporter.step(3, "Writing ranked outputs")
    paths = write_outputs(jobs, output_dir)
    reporter.complete_step(3)
    reporter.complete()

    print(f"Collected {len(jobs)} Easy Apply jobs.")
    for label, path in paths.items():
        print(f"{label}: {path}")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    jobs_path = Path(args.jobs)
    jobs = json.loads(jobs_path.read_text(encoding="utf-8"))
    candidates = ranked_candidates(jobs, unique_companies=not args.allow_duplicate_companies)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    resume_path = Path(args.resume).resolve()
    if not resume_path.exists():
        raise FileNotFoundError(resume_path)

    existing_path = output_dir / "applications.json"
    existing_results = []
    if existing_path.exists() and not args.fresh:
        existing_results = json.loads(existing_path.read_text(encoding="utf-8"))
    completed_ids = {
        str(result.get("job", {}).get("job_id"))
        for result in existing_results
        if result.get("status") in {"submitted", "already_applied"}
    }

    runner_resume_path = f"/app/resume/{resume_path.name}"
    reporter = HermesReporter()
    reporter.start()
    reporter.step(1, "Checking isolated LinkedIn session")
    results = existing_results[:]
    submitted = sum(1 for result in results if result.get("status") in {"submitted", "already_applied"})
    attempted = 0
    with managed_driver() as driver:
        ensure_logged_in(driver)
        reporter.complete_step(1)
        reporter.step(2, "Submitting selected Easy Apply jobs")
        runner = EasyApplyRunner(driver, runner_resume_path)
        for job in candidates:
            if submitted >= args.limit or attempted >= args.max_attempts:
                break
            if str(job.get("job_id")) in completed_ids:
                continue
            attempted += 1
            print(f"Attempt {attempted}: {job.get('title')} at {job.get('company')}", flush=True)
            reporter.action(f"Applying to {job.get('title')} at {job.get('company')}")
            result = runner.apply_to_job(job)
            results.append(result.as_dict())
            if result.status == "submitted":
                submitted += 1
                completed_ids.add(str(job.get("job_id")))
            write_application_outputs(results, output_dir)
            print(f"Result: {result.status} - {result.reason}", flush=True)
            reporter.action(f"{result.status}: {job.get('title')} at {job.get('company')}")
        reporter.complete_step(2)

    reporter.step(3, "Writing application report")
    paths = write_application_outputs(results, output_dir)
    reporter.complete_step(3)
    reporter.complete()

    print(f"Submitted {submitted} applications from {attempted} attempts.")
    for label, path in paths.items():
        print(f"{label}: {path}")
    return 0


def write_outputs(jobs: list[dict[str, Any]], output_dir: Path) -> dict[str, Path]:
    jsonl_path = output_dir / "linkedin_easy_apply_jobs.jsonl"
    json_path = output_dir / "linkedin_easy_apply_jobs.json"
    csv_path = output_dir / "linkedin_easy_apply_jobs.csv"

    with jsonl_path.open("w", encoding="utf-8") as file:
        for job in jobs:
            file.write(json.dumps(job, ensure_ascii=False) + "\n")

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(jobs, file, ensure_ascii=False, indent=2)

    fields = [
        "score",
        "verdict",
        "title",
        "company",
        "location",
        "search_role",
        "search_location",
        "url",
        "job_id",
        "high_priority_hits",
        "boost_hits",
        "reject_hits",
        "downrank_hits",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for job in jobs:
            fit = job.get("fit", {})
            writer.writerow(
                {
                    "score": fit.get("score"),
                    "verdict": fit.get("verdict"),
                    "title": job.get("title"),
                    "company": job.get("company"),
                    "location": job.get("location"),
                    "search_role": job.get("search_role"),
                    "search_location": job.get("search_location"),
                    "url": job.get("url"),
                    "job_id": job.get("job_id"),
                    "high_priority_hits": "; ".join(fit.get("high_priority_hits", [])),
                    "boost_hits": "; ".join(fit.get("boost_hits", [])),
                    "reject_hits": "; ".join(fit.get("reject_hits", [])),
                    "downrank_hits": "; ".join(fit.get("downrank_hits", [])),
                }
            )

    return {"jsonl": jsonl_path, "json": json_path, "csv": csv_path}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clankedin")
    subparsers = parser.add_subparsers(dest="command", required=True)

    login = subparsers.add_parser("login", help="Open LinkedIn login in the isolated browser profile.")
    login.add_argument("--timeout", type=int, default=1800, help="Seconds to wait for manual login.")
    login.set_defaults(func=cmd_login)

    collect = subparsers.add_parser("collect", help="Collect and score LinkedIn Easy Apply jobs.")
    collect.add_argument("--config", default=str(DEFAULT_CONFIG))
    collect.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    collect.add_argument("--role-count", type=int, default=0, help="Limit roles. 0 means all configured roles.")
    collect.add_argument("--location-count", type=int, default=0, help="Limit locations. 0 means all configured locations.")
    collect.add_argument("--max-searches", type=int, default=30)
    collect.add_argument("--limit-per-query", type=int, default=8)
    collect.add_argument("--max-jobs", type=int, default=80)
    collect.add_argument("--pause-min", type=float, default=1.5)
    collect.add_argument("--pause-max", type=float, default=3.5)
    collect.set_defaults(func=cmd_collect)

    apply_parser = subparsers.add_parser("apply", help="Apply to ranked Easy Apply jobs and write an HTML report.")
    apply_parser.add_argument("--jobs", default=str(DEFAULT_OUTPUT_DIR / "linkedin_easy_apply_jobs.json"))
    apply_parser.add_argument("--resume", default="/app/resume/Suhas_Ghosal_Backend_AI_Tailored.pdf")
    apply_parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    apply_parser.add_argument("--limit", type=int, default=5, help="Number of submitted applications to target.")
    apply_parser.add_argument("--max-attempts", type=int, default=20, help="Maximum jobs to attempt while seeking submissions.")
    apply_parser.add_argument("--allow-duplicate-companies", action="store_true")
    apply_parser.add_argument("--fresh", action="store_true", help="Ignore previous application report and start a new one.")
    apply_parser.set_defaults(func=cmd_apply)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
