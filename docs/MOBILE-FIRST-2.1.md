# Apna eMitra 2.1 – mobile-first release candidate

This branch changes presentation and client-side navigation only. No database or security policies, Supabase keys, payment/applications, published data, PWA or scheduled-content configuration have been changed.

- Compact hero, readable search, Hindi mobile controls, local SVG icons, clear category directory
- 44px+ primary touch targets, safe area, focus indicators and reduced-motion support
- Search opens the first matching update category and routes study resources/services/official portals appropriately; no-results feedback
- Existing public resources, age calculator, local image resizing, old status tracker, admin link and official source checks retained
- Safe Chromium workflow tests 320/360/390/768/1366px with explicitly synthetic test fixtures; all external traffic intercepted. Screenshots are for review, not live data.
- Do not merge or deploy until review/owner approval. After authorized deployment, test live data, Android/iOS real devices and speed separately.
