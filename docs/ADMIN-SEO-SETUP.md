# Advanced SEO editor
Optional metadata for public portal_content only. No RLS changes, no content updates, no storage changes. Existing canonical detail URLs stay unchanged. New custom slugs get the existing record ID suffix. Tags appear as readable topics, not meta keywords.

## Database prerequisite (manual, requires explicit owner approval)
Run only on the existing Apna eMitra project after reviewing column permissions. The following transaction adds nullable fields; it does not populate existing rows or change permissions/policies.
```sql
BEGIN;
ALTER TABLE public.portal_content
  ADD COLUMN IF NOT EXISTS seo_title text,
  ADD COLUMN IF NOT EXISTS meta_description text,
  ADD COLUMN IF NOT EXISTS seo_slug text,
  ADD COLUMN IF NOT EXISTS seo_tags text;
NOTIFY pgrst, 'reload schema';
COMMIT;
```
The Editor probes all four fields after login; if they cannot be selected, custom fields remain disabled and current publishing behavior is preserved. The generator falls back on known missing-column errors only. Review and publish public content as before. No fake posts or test rows on production.

## Release checks
- Run Node admin tests and Python SEO tests.
- Confirm the four fields can be inspected via public API on published rows only; verify existing RLS remains intact.
- Confirm admin inputs and preview, without uploading or publishing test posts.
- Scheduled sitemap job builds detail pages for real published content only.
- Cover upload and download analytics are out of scope for this SEO editor update.
