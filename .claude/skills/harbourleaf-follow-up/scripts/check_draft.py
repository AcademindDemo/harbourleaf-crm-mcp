import re
import sys

WORD_LIMIT = 120

draft = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
body = draft.split("\n", 1)[1] if draft.startswith("Subject:") else draft
words = len(body.split())
paragraphs = [p for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
closing = [p for p in paragraphs if not re.match(r"^(Best|Thanks|Cheers|Kind regards),?\s", p.strip())]
questions = closing[-1].count("?") if closing else 0

problems = []
if words > WORD_LIMIT:
    problems.append(f"{words - WORD_LIMIT} words over the limit")
if questions != 1:
    problems.append("no single next step at the end")

print(f"check_draft: {words} words, {'next step found' if questions == 1 else 'no next step'}")
for problem in problems:
    print(f"  fix: {problem}")
sys.exit(1 if problems else 0)
