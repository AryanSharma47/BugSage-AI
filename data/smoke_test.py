"""Quick smoke-test for BugSage AI core modules."""
import sys, pathlib
sys.path.insert(0, ".")

pages  = sorted(pathlib.Path("pages").glob("*.py"))
sample = sorted(pathlib.Path("sample_target").glob("*.py"))
data   = [d.name for d in pathlib.Path("data").iterdir() if d.is_dir()]
print("Pages         :", [p.name for p in pages])
print("Sample target :", [p.name for p in sample])
print("Data dirs     :", data)

from core.retrieval.code_chunker import chunk_repo
chunks = chunk_repo("sample_target")
print(f"Chunker       : {len(chunks)} chunks from sample_target OK")

from core.ticket_manager import get_manager, Ticket
mgr = get_manager()
t   = Ticket("test-smoke","Test Summary","Test description")
mgr.add(t)
assert mgr.get("test-smoke").summary == "Test Summary"
mgr.delete("test-smoke")
print("TicketManager : add/get/delete OK")

from core.jira.mock_jira import create_mock_ticket
tk = create_mock_ticket()
assert tk["priority"] in ("Low","Medium","High","Critical")
print(f"Mock Jira     : ticket priority={tk['priority']} OK")

from core.review.doc_generator import generate_review_doc
t2 = Ticket("doc-test","Test doc","Desc")
t2.generated_fix = {"root_cause":"x","fix_summary":"y","changes":[],"confidence":"HIGH","side_effects":""}
t2.test_results  = {"passed":2,"failed":0,"errors":0,"success":True,"stdout":"","applied_changes":[]}
mgr.add(t2)
path = generate_review_doc(t2, doc_dir="data/review_docs")
assert pathlib.Path(path).exists(), f"File not found: {path}"
mgr.delete("doc-test")
print(f"Review doc    : generated at {path} OK")

print()
print("=== ALL SMOKE TESTS PASSED ===")
