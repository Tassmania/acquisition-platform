"""Operator CLI. `assess` shares AssessmentApplicationService with control-api."""

from __future__ import annotations

import argparse
import sys

from acquisition.campaign import CampaignLoadError
from services.assessment import DomainValidationError, TransitionError, build_assessment_service


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="acquisition",
        description="Acquisition platform operator CLI",
    )
    subparsers = parser.add_subparsers(dest="command")
    assess = subparsers.add_parser("assess", help="Start an Assessment from a domain")
    assess.add_argument("--domain", required=True, help="Company domain")
    assess.add_argument("--campaign", required=True, help="Campaign id")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "assess":
        return 0
    try:
        service = build_assessment_service()
        result = service.assess_company(args.domain, args.campaign)
        advanced = service.request_next_step(result.assessment_id)
    except (CampaignLoadError, DomainValidationError, TransitionError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"assessment_id={result.assessment_id}")
    print(f"lifecycle_state={advanced.lifecycle_state}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
