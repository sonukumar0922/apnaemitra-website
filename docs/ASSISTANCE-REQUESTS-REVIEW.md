# Assistance Requests — review only

Base: main at f5addd405c30505b33e94075e37f5e6b313238f7, 29 Dec 2026.

## Confirmed cause
The old header WhatsApp link used a pre-filled message and did not create a row. Admin read form_submissions. The database metadata (read only; no customer rows accessed) confirms that a restrictive policy intentionally pauses public inserts, while the verified admin can insert the three input columns and read/update existing records. Status and tracking token have existing defaults. No database policy or data was changed.

## Phase A — Admin manual registration (recommended first)
- Open Assistance Requests → Add Request; obtain the contact's consent, enter only name, 10-digit mobile and service, then Add Pending Request.
- The authenticated admin writes only student_name, mobile_number and form_name. Existing database defaults produce Pending, UUID ID and tracking token; the admin confirms the returned ID/token.
- Refresh, page through requests, filter loaded records, and explicitly save status changes. Existing records are not deleted or modified by the upgrade. WhatsApp opens a draft message only, and does not automatically send.
- Existing mobile + tracking token tracker stays unchanged. Never enter Aadhaar number, OTP, private documents, payment details or bank information.
- The header now leads to the help center. Direct WhatsApp remains available, labeled as not automatically saved.
- Phase A requires no schema/permissions change. The existing account's real end-to-end insert/update was not executed; it should be verified in an isolated test project or using a separately authorized synthetic record after release.

## Phase B — Public form (separate review, excluded from this PR)
- Separate prototype form is hidden unless publicEnabled is true AND a Turnstile site key is configured. The backend is independently disabled unless AEM_ASSISTANCE_ENABLED is true AND required secrets exist.
- The proposed Supabase Edge Function is restricted to POST from the site's origin, validates payload size, three fields, allowed service, consent, and server-validated single-use Turnstile CAPTCHA with matching action and hostname. CORS by itself is not authentication.
- The function only inserts the three allowlisted fields and returns the newly generated tracking token. It has no read/list/update/delete interface. Existing restrictive public-insert policy is preserved. The backend-only service role can bypass RLS, so its deployment and secrets need a separate security review/approval. No key appears in source.
- Do **not** deploy or enable this endpoint without owner authorization. Before enabling: create an authorized Turnstile widget confined to the site's domains, verify the privacy notice for Cloudflare technical processing and request retention, set the backend secret, establish abuse/rate-limit monitoring and blocking, deploy function with the appropriate publishable-key/no-legacy-JWT configuration, and test with a staging database. The endpoint must remain disabled until those steps pass. Do not weaken the original policies. See https://developers.cloudflare.com/turnstile/get-started/server-side-validation/ and https://supabase.com/docs/guides/functions/secrets.
- After the database confirms a new record, the site displays the token and a separate WhatsApp link. If acknowledgement is uncertain, no success is shown; ask admin before retrying. No direct WhatsApp inbox synchronization; that needs separately scoped official WhatsApp Business integration.

## Test boundaries
Automated tests exercise the exact browser modules and server handler against synthetic fixtures only. All real external network requests are blocked during browser tests; the mock CAPTCHA is not the actual Cloudflare service; it cannot prove that a live function deployment, production RLS or real CAPTCHA works. No real request was created, no policy changed, no commits or deploys made.

## Scope of this PR
Phase A only: the public form and associated backend are **not included**. No Supabase policy, migration, function deployment or data change. All local browser fixtures are synthetic. The new browser test covers authenticated manual registration, status, filtering, logout clearing and mobile layout.
