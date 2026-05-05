"""RRI orchestrator — Generate → Validate → Inject → Post-validate loop.

Hard cap: 3 iterations per SELF-REFINE research. After max iters with
unresolved errors, returns FAILED_MAX_ITERS with full history.

Loop algorithm:
    1. Parse MD → Document
    2. Validate Document (schema gates)
       - If ERROR + reviewer available → repair → re-validate
    3. Inject Document → output.xlsx
    4. Post-validate output.xlsx (placeholder leaks, style drift)
    5. If all-green → SUCCESS
    6. Else if iter < max → retry from step 2 with patched Document
    7. Else → FAILED_MAX_ITERS
"""
from __future__ import annotations

from pathlib import Path

from models import Document
from parser import parse_md

from .iteration_logger import dump_iteration_state
from .llm_reviewer import ReviewerRequest, make_reviewer
from .pipeline_result import Iteration, PipelineResult, RRIConfig
from .repair_advisor import build_repair_prompt


def _run_validation_gates(doc: Document):
    """Run validator → ValidationReport."""
    from validator import validate
    return validate(doc)


def _run_inject(doc: Document, template: Path, out: Path,
                screen_dir: Path | None = None):
    """Run injector → InjectorReport."""
    from injector import inject
    return inject(doc, template, out, screen_dir=screen_dir)


def _run_post_validate(out: Path, template: Path, exclude_sheets: set[str] | None = None):
    """Run post-validator → PostValidationReport."""
    from post_validator import post_validate
    return post_validate(out, template, exclude_sheets=exclude_sheets or set())


def run_pipeline(
    md_path: Path,
    template_path: Path,
    output_path: Path,
    config: RRIConfig | None = None,
    screen_dir: Path | None = None,
) -> PipelineResult:
    """Run the full pipeline with RRI loop.

    Args:
        md_path: input `.md` file
        template_path: upgraded template.xlsx (phase-01)
        output_path: destination xlsx
        config: RRI config; defaults to stub reviewer + 3 iter cap
        screen_dir: optional path containing S*.png screenshots to re-inject
            into 画面レイアウト sheet (openpyxl drops images on load)
    """
    config = config or RRIConfig()
    result = PipelineResult(status="FAILED_PARSE", output_path=None)
    reviewer = make_reviewer(config.reviewer_provider, model=config.reviewer_model)

    # 1. Parse (unrecoverable if fails)
    try:
        document, warnings = parse_md(md_path)
    except Exception as exc:  # noqa: BLE001
        result.status = "FAILED_PARSE"
        result.iterations.append(Iteration(
            iter_index=0, stage="PARSE", issue_count=1,
            repair_explanation=f"Parse crashed: {exc}",
        ))
        return result

    # 2. RRI loop
    for iter_idx in range(1, config.max_iterations + 1):
        # Validate
        val_report = _run_validation_gates(document)
        iter_state = Iteration(
            iter_index=iter_idx,
            stage="VALIDATE",
            issue_count=len(val_report.issues),
            issues=list(val_report.issues),
        )
        result.iterations.append(iter_state)

        if val_report.error_count > 0:
            # Attempt repair
            prompt = build_repair_prompt(
                document.model_dump(),
                val_report.issues,
                schema_excerpt="",
            )
            req = ReviewerRequest(
                document=document.model_dump(),
                issues=prompt.issues_summary,
                schema_excerpt=prompt.schema_excerpt,
            )
            resp = reviewer.review(req)
            iter_state.repair_explanation = resp.explanation
            if resp.status == "REPAIRED" and resp.patched_document:
                try:
                    document = Document.model_validate(resp.patched_document)
                    iter_state.repaired = True
                    continue  # retry loop with patched doc
                except Exception as exc:  # noqa: BLE001
                    iter_state.repair_explanation += f"; patch invalid: {exc}"
            # Cannot repair → exhaust loop
            if iter_idx >= config.max_iterations:
                result.status = "FAILED_MAX_ITERS"
                result.final_error_count = val_report.error_count
                result.final_warning_count = val_report.warning_count
                result.iter_count = iter_idx
                return result
            continue  # retry; stub reviewer will fail again but loop respects cap

        # Inject
        try:
            inj_report = _run_inject(document, template_path, output_path,
                                     screen_dir=screen_dir)
        except Exception as exc:  # noqa: BLE001
            result.status = "FAILED_INJECT"
            result.iterations.append(Iteration(
                iter_index=iter_idx, stage="INJECT", issue_count=1,
                repair_explanation=f"Inject crashed: {exc}",
            ))
            result.iter_count = iter_idx
            return result

        # Post-validate
        exclude = set(inj_report.added_rows.keys())
        post_report = _run_post_validate(output_path, template_path, exclude_sheets=exclude)
        post_iter = Iteration(
            iter_index=iter_idx,
            stage="POST_VALIDATE",
            issue_count=len(post_report.all_issues),
            issues=list(post_report.all_issues),
        )
        result.iterations.append(post_iter)

        if config.iteration_log_dir:
            dump_iteration_state(config.iteration_log_dir, iter_idx, {
                "validation": len(val_report.issues),
                "post_validation": len(post_report.all_issues),
                "output_path": str(output_path),
            })

        if post_report.passed:
            result.status = "SUCCESS"
            result.output_path = output_path
            result.iter_count = iter_idx
            result.final_error_count = 0
            result.final_warning_count = (
                sum(1 for i in post_report.all_issues if i.severity == "WARNING")
            )
            return result

        # Post-validate failed → retry (stub reviewer won't fix, will hit cap)
        if iter_idx >= config.max_iterations:
            result.status = "FAILED_MAX_ITERS"
            result.output_path = output_path
            result.iter_count = iter_idx
            result.final_error_count = post_report.error_count
            return result

    # Unreachable (loop returns), but satisfy type checker
    result.status = "FAILED_MAX_ITERS"
    return result
