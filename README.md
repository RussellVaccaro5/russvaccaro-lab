# Russ Vaccaro Lab

This is the canonical consolidated package for `https://lab.russvaccaro.com`. It combines the strongest useful work from four overlapping Astro folders into one static site and intentionally leaves unfinished starter-blog content out of the publishable build.

## What is included

- Interview Drill: 36 questions, filters, no-repeat shuffling, timers, coaching prompts, copying, and locally stored progress
- Daily Scratchpad: date navigation, per-day auto-save, quick structures, live counts, legacy-note migration, and one chronological Markdown dump
- Learning Cards: 80 cards across five topics with a persistent no-repeat shuffle bag
- Reading Explorer: paginated sample catalog with list and grid views, saved filters and sorting
- MEDDPICC Scorecard: eight qualification ratings, separate written evidence coverage, local auto-save, and Markdown copy or download
- Account POV Builder: structured discovery prompts, live Markdown output, local auto-save, copying, and download
- Responsive navigation, persistent light/dark theme, changelog, custom 404 page, and social-preview metadata

Public tools work without authentication or server configuration. Drafts and practice data stay in the browser. The protected editor uses Vercel functions and the GitHub App setup below.

The Lab homepage and Sales directory use `src/data/experiments.ts`. The header and footer are Astro components. `src/styles/site.css`, `public/theme.js` and `public/favicon.svg` mirror `assets/site.css`, `assets/theme.js` and `favicon.svg` in the Jekyll repository. Keep these copies aligned. Tool styles live in `global.css` and page components. Preserve the redirects in `vercel.json` for old bookmarks.

The Reading Explorer remembers search text, topic, status, sort order and list preference in `rv-lab-reading-view-v1`. Clear filters resets the search and filters. When storage is blocked, tools keep working in memory. Copy or export drafts before leaving the page.

## Routes

```text
/
/reading/
/learning/
/changelog/
/editor/
/sales/
/sales/interview/
/sales/meddpicc/
/sales/pov-builder/
/tools/scratchpad/
/404.html
```

## Run locally

Use Node.js 22.12 or newer.

```bash
npm ci
npm run dev
```

To verify the production build:

```bash
npm run build
npm run preview
```

## Edit content

- Reading catalog: `src/data/books.json`
- Interview prompts: `src/data/interview-questions.json`
- Learning cards: `src/data/learning-cards.json`
- Account POV prompts: `src/data/discovery-questions.json`
- Public build record: `src/pages/changelog/index.astro`

Keep IDs stable after publishing so saved browser progress continues to map to the correct questions and cards.

All four datasets are validated when Astro imports them during the production build. Allowed values and TypeScript interfaces live in `src/data/schema.ts`; validation rules live in `src/data/validation.ts`.

## Protected content editor

The repository includes a form-based editor at `/editor/` with search, create, duplicate, delete, live validation, JSON import/export, previews, and GitHub pull-request publishing. It runs in the existing Vercel project: visit `https://lab.russvaccaro.com/editor/`, sign in with an approved GitHub account, make changes, and create a pull request.

### One-time GitHub App setup

1. Create or update a GitHub App owned by the account that owns this repository.
2. Set its callback URL to `https://lab.russvaccaro.com/api/auth/callback` and enable user authorization through the app.
3. Grant only **Contents: read/write** and **Pull requests: read/write** repository permissions, then install it only on this repository.
4. Generate a private key and note the App ID, client ID, client secret, and installation ID.
5. Add these encrypted environment variables to the existing Vercel project:
   - `EDITOR_SITE_URL=https://lab.russvaccaro.com`
   - `EDITOR_ALLOWED_GITHUB_LOGINS=your-github-username` (comma-separated for more than one editor)
   - `EDITOR_SESSION_SECRET=` followed by a random value of at least 32 characters (generate one with `openssl rand -hex 32`)
   - `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY`, and `GITHUB_APP_INSTALLATION_ID`
   - `GITHUB_REPOSITORY_OWNER` and `GITHUB_REPOSITORY_NAME`
   - Optional `GITHUB_BASE_BRANCH` (defaults to `main`)
6. Redeploy once so Vercel applies the variables.

Authentication uses an eight-hour, signed, HTTP-only cookie. Every publish request verifies that session server-side before using the GitHub App to create a timestamped branch, commit changed JSON files, and open a pull request. It never merges directly. Do not put authentication or GitHub secrets in variables beginning with `PUBLIC_`.

See `CONSOLIDATION_REPORT.md` for the source-folder comparison, intentional repetition, rejected conflicts, and merge decisions.

## Theme and browser checks

The system color scheme is the default. Switching themes saves the selection locally and, on the two production hosts, sets a one-year secure `rv-theme` preference cookie scoped to russvaccaro.com. It contains only `light` or `dark`.

After a production build, run the following in a Python 3.12 virtual environment.

```sh
python -m pip install playwright==1.58.0
python -m playwright install chromium
python tests/smoke.py
```

Set `CHROMIUM` to use an existing browser executable. Tests serve built files directly through Playwright and check links, keyboard access, responsive widths and theme persistence. Lab checks also cover blocked storage, malformed drafts, exports, pagination and practice tools. The editor session is stubbed as signed out. No authentication or publishing requests are made.
