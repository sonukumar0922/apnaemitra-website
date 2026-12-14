# Apna eMitra 2.2 — Smart Content Review (proposed release)
## Workflow
1. Existing scheduled official-source collector scans every six hours; it never automatically publishes. TLS and robots restrictions remain enforced. Scheduled workflow behavior (draft inserts only) is unchanged.
2. Download auto-fetch-report in GitHub Actions: source-report.json, preview.json, review-report.json and current-affairs-review.json. Skipped sources are not counted as new content. The worksheet has verified:false and empty facts/MCQs; never place it in study-data until an editor validates real facts and MCQs.
3. Admin → Smart Content Review → draft review; open original source, review dates/qualification/fee, edit fields, choose Published, check explicit review box and confirm. Search by title/department, status/category filters, 20-row pages. Archive retains the record.
4. For daily/weekly/monthly Hindi PDF, use existing study-pdf workflow with independently verified JSON. Download the artifact; only manually upload a reviewed public PDF via Admin. No automatic public upload is added.
5. If a source is blocked or unavailable, do not bypass it; use the official site manually and enter the actual notification in Admin only after verification.

## Baseline evidence
2026-12-14 GitHub Actions run 49203050638 showed 0 candidates, 0 successful sources, 8 skipped (robots HTTP 403, TLS and timeouts, SSC JS layout). No new facts were inferred. RSSB configured URL now points to its existing official advertisements page; SBI Careers and RRB Chandigarh are additional configured official sources, not verified scraping success. Their availability must be checked in an authorized preview run.
## Safety
No Supabase schema/policy/config changes, no database calls during development or unit testing, no private documents accessed. Existing login and assistance functions retained; private requests now load only after the admin explicitly clicks Refresh. Existing deletion action retained but never exercised during testing. Browser review gate is editorial UX, not a replacement for server-side RLS.
## Testing
Node review helper tests and Python mocked report test; GitHub Actions runs full safe test suite (no secrets). Live release and authenticated real-data testing require separate approval. The source report does not assert facts or current job eligibility. Public homepage remains unchanged.
