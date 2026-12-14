# Apna eMitra 2.3 — SEO एवं Search Console
## वास्तविक बदलाव
- 8 अलग category landing pages: unique Hindi descriptions, useful category guidance, existing actual listings unchanged; no keyword stuffing.
- 12 detail pages accessible at their existing URLs; breadcrumb navigation and structured data, canonical URLs and social previews.
- 5 detail pages are noindex (expired job, missing official recruitment link, or missing official source/public PDF). They remain available to site users. 17 eligible URLs in sitemap, no fabricated lastmod for static pages. A valid source domain or PDF is not proof of accurate information.
- Article schema only for eligible detail pages; no JobPosting rich result markup until complete verified job data and applicable Google rules are met.
- Admin and offline pages use noindex; crawler can see that directive. Admin authentication and Supabase policies unchanged. Noindex is not access control.
- Future generator: preserves existing URLs, excludes noindex pages from sitemap, replaces obsolete generated detail content with a neutral noindex page only on complete nonempty published-only live fetch; does not delete any database records. Offline fixtures require explicit published status; no stale retirement on partial snapshot.
- Validation on CI and before existing SEO publishing workflow. Preview workflow has read-only GitHub permissions, no Supabase credentials, no --write, no publishing, reports actual source failures.

## Google Search Console (owner account required)
1. Open https://search.google.com/search-console/ and select verified apnaemitra.in property. If missing, use DNS verification in your domain provider account; do not invent verification token.
2. Sitemaps → submit https://apnaemitra.in/sitemap.xml only after deployment. Inspect homepage and priority categories, then request indexing for genuinely updated eligible URLs if appropriate.
3. Review Page indexing (especially noindex, duplicate canonical, crawled/discovered currently not indexed), Performance (clicks, impressions, CTR, average position), Core Web Vitals and mobile performance.
4. Capture baseline and compare weekly for 28 days. Indexing/ranking/traffic not guaranteed; avoid artificial link schemes or automated mass requests.
5. Search terms to monitor (not verified search volume): Rajasthan govt jobs, RSSB recruitment, admit card, sarkari result, Hindi current affairs PDF, Rajasthan GK, online eMitra services, age calculator.
6. Publish regular useful summaries with official-source links and material verified by editor. For noindex detail pages, add proper sources and useful verified content, or keep expired records for readers only.
7. No account or DNS modification performed by this release. No analytics or advertising tracking added.

References: Google Search Central job posting structured data, canonical consolidation and sitemaps:
- https://developers.google.com/search/docs/appearance/structured-data/job-posting
- https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- https://developers.google.com/search/docs/crawling-indexing/sitemaps/large-sitemaps

## Source preview follow-up
Full read-only run 49246769348: 0 candidates, 10 skipped; SBI page reachable, 400 PDF anchors but names were generic. SBI public notice cards use an explicit advertisement number, cutoff button and a separately linked accordion panel. Added guarded adapter for active advertisement PDFs only. Targeted preview branch runs SBI only; manual workflow can preview all sources after release. No bypass or PDF download, no draft writes in preview.
