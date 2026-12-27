# 009 — Legal pages and transparency

## Scope and acceptance criteria
- **LEGAL-01** Add independent, server-rendered `/politica-de-privacidade` and `/termos` routes in Portuguese (Brazil), with unique titles and metadata, Playfeed branding, semantic headings and readable responsive layout. Legal pages do not start a feed fetch, SSE or tracking.
- **LEGAL-02** Link both routes in the shared footer on home, games and legal pages. Preserve the existing notices and back-to-top link, avoid overflow at 390px, and use same-tab navigation for legal pages.
- **LEGAL-03** Describe the actual current service: automatic aggregation of public structured feeds, brief supplied excerpts, source links, permitted thumbnails, offer listings, no accounts, no advertising or behavioral trackers implemented, technical logs (including searches), external services, public contributor names, email correspondence if provided, reasonable retention criteria, applicable privacy rights and contact for requests. Identify the operator and contact as confirmed by the owner. No invented identity, email, consent or unsupported legal/compliance guarantees. Update this policy before enabling new analytics/ads/personalization. Terms explain attribution, external links, offer limitations, legitimate use, intellectual property, corrections and removal requests, preserving mandatory rights.
- **LEGAL-04** Tests exercise navigation from both current routes, legal cross-links, mobile overflow, direct loading without API calls and headings. Review the content against the actual code and current provider privacy notices. Owner reviews legal text and contact before deployment; legal review remains recommended.

## Legal references (reviewed 2026-12-26)
- LGPD (Lei 13.709/2018): https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- ANPD, rights of data subjects: https://www.gov.br/anpd/pt-br/assuntos/titular-de-dados/direito-dos-titulares
- Copyright (Lei 9.610/1998, especially arts. 29, 46 and 79): https://www.planalto.gov.br/ccivil_03/leis/l9610.htm. News aggregation does not imply a blanket license to reproduce images.
- Provider policies: https://vercel.com/legal/privacy-notice, https://render.com/privacy, https://turso.tech/privacy-policy. GitHub Actions runs scheduled ingestion; it does not receive visitor searches or access requests from the app.

## Owner confirmation

On 2026-12-26 the owner confirmed the public contact `social.mwilson@gmail.com` for privacy and removal requests and identification as Playfeed (independent project, no incorporated entity). The legal controller identity and documents should be reviewed if the project later changes operator or incorporates.
