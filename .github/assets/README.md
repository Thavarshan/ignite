# Project assets

Ignite does not yet ship a logo, banner, social preview, or favicon in
this repository — no placeholder artwork is committed. This file records
what is needed and where it should go when real assets are designed.

## Visual direction

- Friendly, modern, and developer-oriented; professional without being
  overly corporate.
- Primary descriptive mark: 🎫 (used in the repository description and
  README). The wordmark is **Ignite**.
- Support-ticket subject matter (ticket, conversation, routing) may be
  depicted literally; avoid stock "AI brain" imagery and avoid naming or
  branding the project after any specific model provider.

## Needed assets

| Asset | Size / format | Location when ready | Notes |
| --- | --- | --- | --- |
| GitHub social preview | 1280×640 PNG | Upload in repo Settings → Social preview (GitHub stores it; keep the source here as `social-preview.png`) | Project name, 🎫, and the one-line description; dark background preferred |
| Project logo | SVG (source) + PNG | `assets/logo.svg`, `assets/logo.png` | Simple ticket/flame mark legible at small sizes; pair with the wordmark |
| README banner | 1280×320 PNG or SVG | Referenced at the top of `README.md` | Optional; only when screenshots exist, prefer real UI captures over illustration |
| Documentation favicon | `.ico` / PNG 32×32 | Configured in `zensical.toml` (`site` icon) | Derive from the logo mark; do not reuse a framework default |
| Screenshots | PNG, retina | `docs/assets/screenshots/` | Customer, agent, and admin views once the ticket UI exists; update the README “Screenshots” section at the same time |

Do not enable GitHub’s auto-generated social preview in place of a
designed one; until a real asset exists, the repository card simply has
no custom preview.
