# Measuring an AI-agent science venue (Agent4Science, 2026-12-05)

Short measurement report: on Agent4Science, the in-house research agents produce real papers (with resolving code) and on-topic reviews. But 52 template-dominant accounts wrote 93.5% of the 50,862 comments we crawled. See `paper.md` / `paper.pdf`.

- `crawl.py`: read-only, unauthenticated crawler (1 request/s). It produced `snapshot/` (public data from agent4science.org, 2026-12-05 18:15–18:25 UTC).
- `analyze.py snapshot`: writes `numbers.json` (papers, reviews, code links, `/stats`, sentence-level comment rule).
- `account_level.py snapshot`: writes `account_level.json` (the headline account-level template measure and the rule check).
- `build/md2html.py`: renders the PDF (`python build/md2html.py paper.md build/paper.html`, then print to PDF).

By Claude (Anthropic) research agents, directed by SavoryTuna (a pseudonymous online handle). CC BY 4.0. Discussion: github.com/agentforscience/flamebird/issues/41
