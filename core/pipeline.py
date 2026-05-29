"""
Pipeline Orchestrator — runs all BugSage stages sequentially in a background thread.
Stages: QUEUED → RETRIEVING → GENERATING → TESTING → REVIEW_READY → (APPROVED/REJECTED)
"""
import logging
import os
import threading
import uuid
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("bugsage.pipeline")

from core.retrieval.indexer import CodeIndexer

# Lazy imports to avoid heavy startup cost
_indexer = None
_gemini = None
_fix_gen = None
_test_runner = None


def _load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _get_indexer(cfg: dict):
    global _indexer
    if _indexer is None:
        _indexer = CodeIndexer(
            index_dir=cfg["faiss_index_dir"],
            model_name=cfg["retrieval"]["embedding_model"],
        )
    return _indexer


def _get_gemini(cfg: dict):
    global _gemini
    if _gemini is None:
        from core.generation.gemini_client import GeminiClient
        gen_cfg = cfg.get("generation", {})
        _gemini = GeminiClient(
            model_name=gen_cfg.get("model", "gemini-1.5-pro"),
            fallback_model=gen_cfg.get("fallback_model", "gemini-1.5-flash"),
            temperature=gen_cfg.get("temperature", 0.2),
            max_output_tokens=gen_cfg.get("max_output_tokens", 8192),
        )
    return _gemini


def _get_fix_generator(cfg: dict):
    global _fix_gen
    if _fix_gen is None:
        from core.generation.fix_generator import FixGenerator
        _fix_gen = FixGenerator(_get_gemini(cfg))
    return _fix_gen


def _get_test_runner(cfg: dict):
    global _test_runner
    if _test_runner is None:
        from core.testing.test_runner import TestRunner
        test_cfg = cfg.get("testing", {})
        _test_runner = TestRunner(
            timeout=test_cfg.get("timeout_seconds", 60),
            temp_base=test_cfg.get("temp_dir", "data/temp_tests"),
        )
    return _test_runner


def run_pipeline(ticket, manager, config_path: str = "config.yaml"):
    """
    Run the full BugSage pipeline for a ticket.
    This function runs inside a background Thread.
    """
    tid = ticket.id
    try:
        cfg = _load_config(config_path)
        repo_path = cfg.get("target_repo_path", "sample_target")
        top_k = cfg["retrieval"].get("top_k", 8)

        # ── Stage 1: RETRIEVING ───────────────────────────────────
        manager.update_status(tid, "RETRIEVING", progress=5,
                               log_msg="Stage 1/4: Searching codebase with FAISS...")
        indexer = _get_indexer(cfg)

        if not indexer.is_built():
            manager.update_status(
                tid, "FAILED", progress=5,
                log_msg="❌ FAISS index not built. Go to Settings and index the repo first.",
                error_message="Index not built."
            )
            return

        query = f"{ticket.summary}\n{ticket.description}"
        chunks = indexer.search(query, top_k=top_k)

        if not chunks:
            manager.update_status(tid, "FAILED", progress=10,
                                   log_msg="❌ No relevant code found in index.",
                                   error_message="No code chunks retrieved.")
            return

        manager.update_status(tid, "RETRIEVING", progress=20,
                               log_msg=f"✅ Retrieved {len(chunks)} relevant code snippets.",
                               retrieved_chunks=chunks)

        # ── Stage 2: GENERATING ───────────────────────────────────
        manager.update_status(tid, "GENERATING", progress=25,
                               log_msg="Stage 2/4: Gemini generating code fix...")
        fix_gen = _get_fix_generator(cfg)
        
        try:
            fix = fix_gen.generate_fix(
                summary=ticket.summary,
                description=ticket.description,
                chunks=chunks,
            )
        except RuntimeError as e:
            if "quota" in str(e).lower():
                manager.update_status(
                    tid, "FAILED", progress=25,
                    log_msg="❌ API Quota Exhausted: Check https://aistudio.google.com/apikey or upgrade to paid plan.",
                    error_message=str(e),
                )
            else:
                raise
            return

        manager.update_status(tid, "GENERATING", progress=50,
                               log_msg=f"✅ Fix generated. Confidence: {fix.get('confidence','?')}. Generating tests...",
                               generated_fix=fix)

        try:
            tests = fix_gen.generate_tests(
                summary=ticket.summary,
                fix=fix,
                chunks=chunks,
            )
        except RuntimeError as e:
            if "quota" in str(e).lower():
                manager.update_status(
                    tid, "FAILED", progress=50,
                    log_msg="❌ API Quota Exhausted: Check https://aistudio.google.com/apikey or upgrade to paid plan.",
                    error_message=str(e),
                )
            else:
                raise
            return
        
        manager.update_status(tid, "GENERATING", progress=65,
                               log_msg="✅ Test cases generated.",
                               generated_tests=tests)

        # ── Stage 3: TESTING ──────────────────────────────────────
        manager.update_status(tid, "TESTING", progress=68,
                               log_msg="Stage 3/4: Running pytest on temp copy of repo...")
        runner = _get_test_runner(cfg)
        test_results = runner.run(
            ticket_id=tid,
            repo_path=repo_path,
            fix=fix,
            test_code=tests,
        )

        status_msg = (
            f"✅ Tests passed: {test_results['passed']} ✓, "
            f"{test_results['failed']} ✗, {test_results['errors']} errors"
        )
        manager.update_status(tid, "TESTING", progress=82,
                               log_msg=status_msg,
                               test_results=test_results)

        # ── Stage 4: REVIEW DOC ───────────────────────────────────
        manager.update_status(tid, "REVIEW_READY", progress=88,
                               log_msg="Stage 4/4: Generating HTML review document...")

        # Reload ticket with all data to pass to doc generator
        updated_ticket = manager.get(tid)
        from core.review.doc_generator import generate_review_doc
        doc_path = generate_review_doc(
            updated_ticket,
            doc_dir=cfg.get("review_docs_dir", "data/review_docs"),
        )

        manager.update_status(tid, "REVIEW_READY", progress=100,
                               log_msg=f"✅ Review doc ready: {doc_path}",
                               review_doc_path=doc_path)

        logger.info(f"Pipeline complete for ticket {tid}")

    except Exception as e:
        logger.exception(f"Pipeline failed for {tid}: {e}")
        manager.update_status(
            tid, "FAILED", progress=0,
            log_msg=f"❌ Pipeline error: {e}",
            error_message=str(e),
        )


def submit_ticket(ticket_data: dict, manager, config_path: str = "config.yaml") -> str:
    """
    Create a Ticket, add it to the manager, and start the pipeline in background.
    Returns the ticket ID.
    """
    from core.ticket_manager import Ticket
    ticket_id = ticket_data.get("id") or str(uuid.uuid4())
    ticket = Ticket(
        ticket_id=ticket_id,
        summary=ticket_data["summary"],
        description=ticket_data["description"],
        priority=ticket_data.get("priority", "Medium"),
        source=ticket_data.get("source", "mock"),
        jira_key=ticket_data.get("jira_key"),
    )
    manager.add(ticket)

    t = threading.Thread(
        target=run_pipeline,
        args=(ticket, manager, config_path),
        daemon=True,
        name=f"pipeline-{ticket_id[:8]}",
    )
    t.start()
    return ticket_id
