# Apna eMitra — safe SEO regeneration review
Base: main commit 43ecace73644b2103e37e4114cf76f7ca5ed3d65
Date: 30 December 2026

## Problem reproduced
The scheduled job generated and validated pages, but could not commit because the old RRB NTPC page lacked a confirmed official source and the new layout changed its bytes. The existing workflow correctly refused a changed recruitment detail with the missing-source warning. The 29 Dec and 30 Dec runs both failed in Commit & Push. In a local rehearsal using a read-only snapshot of the currently published public fields only, the old generator reproduced the same guard failure for exactly:
`updates/rrb-ntpc-under-graduate-2026-4b3eef7c.html`.

## Proposed fix
Only the Python SEO generator is edited. The original workflow and publication guard are unchanged. Existing source validation (including the official-domain allowlist) is unchanged. No official notice is invented or substituted.

- Preserve the exact reviewed legacy placeholder, including its warning, self-canonical, and noindex. Its SHA-256 is pinned to the examined base bytes; no arbitrary file with a warning qualifies.
- A new recruitment row with no accepted official URL is withheld: no generated detail, category link, sitemap entry, or social draft.
- If any other existing detail loses its official source, use a neutral unlisted noindex page rather than preserve questionable details. The pinned file also falls back to this if its bytes no longer match. An all-held snapshot fails closed before replacing website outputs.
- Valid source restoration still updates the same old URL using the existing validation. The official-domain check does not establish factual accuracy of a notice; editorial verification remains necessary.
- Keep other published content, study filters and related links intact. No change to Supabase, the live site, published rows, permissions, GitHub workflows, GSC, social publishing, or public homepage fetch logic.

## Review evidence (no remote write)
- Actual published-only snapshot: 39 rows, 25 study rows, one unsourced recruitment row (4b3eef7c). Original generator staged 53 changed detail pages; unchanged guard rejects the pinned RRB file. Patched generator stages 52 changed detail pages; guard finds zero blocked pages.
- RRB old bytes preserved exactly, SHA-256 5673f89a76b0b7eb9dcc12534ac2e6d5ce489f9956ba7766944c547039115391; noindex; excluded from generated admit cards, sitemap and Telegram queue.
- 65 local public HTML pages validated, no errors; exact same 47 sitemap URLs and 25 study detail URLs as the base. Study search/filter retained. Three eligible sampled study details each have 3 related study links and one Apna eMitra title suffix.
- 37 local social draft candidates, before posted-history filtering; no social messages sent.
- 73 Python + 27 JavaScript tests passed locally. Five new Python scenarios check exact placeholder preservation and new withheld record, changed-file neutralization, valid later restoration, all-held failure and invalid-row failure before output writes.
- Generated HTML was built in separate local clones for comparison only; not in the review patch. The review includes generator, tests and documentation. No actual webhook, scheduled run, commit, PR, merge, deployment or database write was performed. The production scheduler result still requires verification after approval and deployment.
