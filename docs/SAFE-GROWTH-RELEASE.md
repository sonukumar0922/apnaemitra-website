# Apna eMitra 2.0 — safe growth release
Baseline main: a373f03. This branch is staging. No changes to existing database records are required for the frontend to run.
- Draft-only official-source jobs fetch; failure on zero successful source adapters, pagination for dedupe and manual preview default.
- Public content only. Legacy private bucket links are suppressed; no bucket permission is widened; re-upload only authorized study PDF in public portal-pdfs via admin after editorial review. Do not move student documents.
- Admin defaults to draft, requires explicit editorial confirmation and official source for recruitment/ scheme publication. RLS verified separately; client checks are not a database security boundary.
- SEO build creates eight category pages, individual articles and sitemap. Existing UUID-based suffixes preserved. No unverified JobPosting claims; no inactive paid form CTA. New category pages available from homepage.
- PDF workflow generates preview artifacts from verified JSON; each fact has a cited source. Admin review and public upload required.
- Telegram preview queue produced without sending; explicit `--send` is opt-in and requires channel credentials. No automated social post in this release.
- PWA serves a clear offline page for navigation, not potentially stale job notices.
- API policy approval pending: public legacy student/assistance inserts and private upload are still allowed unless separately approved and applied. No private data was read.
- Deployment: inspect PR checks, review staging, then merge only after authorization. After GitHub Pages deployment, verify home, category URLs, source links and search; do not reactivate payments/private document submissions. Rollback code by reverting merge, preserve database records. No paid resources.
