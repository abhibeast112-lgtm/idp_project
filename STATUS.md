# MIRAGE: repo status (28 December 2026)

## Summary
The repo is a frontend prototype only. There is no backend, database, login or API. **The production build currently fails**, so the site cannot be deployed until that is fixed.

## What exists
React 19.3, Vite 8.3, react-router 7.18, plain CSS. No TypeScript, no tests.

| Route | File | State |
|---|---|---|
| `/` | `src/components/ShowcaseGallery.jsx` | Image gallery of 100 random picsum.photos pictures with made-up titles |
| `/review` | `src/Pages/ReviewPage.jsx` | One ad at a time: name, 1-5 stars, eye-catch and clarity sliders, comment |
| `/upload` | `src/Pages/UploadPage.jsx` | Image or video, title, category, notes |
| `/history` | `src/Pages/HistoryPage.jsx` | All ads in this browser with their reviews, delete button |
| `/settings` | `src/Pages/SettingsPage.jsx` | Placeholder |

- **Data:** IndexedDB in the browser, with a localStorage fallback (`src/utils/adsStorage.js`), shared through `src/context/AdsContext.jsx`. Nothing leaves the user's machine.
- **API calls:** none.
- **Database schema:** none to preserve.
- **Backend and ML:** none.

## What runs
Checked on this machine with Node 22.22.1.

| Check | Result |
|---|---|
| `npm install` | Done, all packages present |
| `npm run lint` | Passes |
| Dev server | Starts, and `/`, `/review`, `/upload`, `/history` return 200 |
| `npm run build` | **Fails** |
| Clicking through in a browser | Not done |

## Broken
1. **Build failure.** `src/App.css` lines 22-37 are leftover rules with no parent selector, plus an extra closing brace. Removing those lines made the build pass on a scratch copy. The repo file is unchanged.
2. **Failed saves can look successful.** In the localStorage fallback, `writeFallback` ignores storage errors. This code is replaced by the API.
3. **Delete has no confirmation.**
4. **Review form keeps its values when you move to another ad.** This page is being rebuilt.

## Missing against the spec
- Accounts, roles, token ledger (the navbar shows a fixed "10").
- 5-ad best/worst tasks, rubric tags, own-ad exclusion, validity checks.
- Ranking, reviewer reliability, predictor, critique, moderation.
- Login, ad report and admin pages.
- Upload fields for declared audience and ad copy.

## Planned frontend changes
| Area | Change |
|---|---|
| Review page | Rebuilt as pick-best and pick-worst of 5, with reasons and tags |
| Upload page | Images only, product categories, audience and ad copy fields |
| History page | Own ads only, links to a report page |
| New pages | Login, register, ad report, admin |
| Navbar | Real token balance; replace Google's logo and the placeholder text |
| Data layer | `AdsContext` and `adsStorage` replaced by API calls |
| Reviewer name field | Removed, since reviewer identity is hidden from ad owners |

## Changes to the spec
- **Hosting:** one Render service serving both API and frontend. PostgreSQL online, SQLite locally, images stored in the database. Render's free database expires after 30 days.
- **AI critique:** Gemini free tier with a labelled template fallback, instead of the Anthropic API.
- **API:** add `DELETE /ads/{id}` and an image endpoint.
- **Schema:** add image storage, `is_synthetic` flags and a gold-ad marker.
- **Home gallery:** keeps stock pictures. Showing pilot ads there would let reviewers see them before judging them.

## Repo notes
- `main` and `gugugaga` have the same content. `gugugaga` differs only in line endings (CRLF).
- `.env` is not in `.gitignore` yet. It will be added before any key is stored.
- `idp_context.md` is not committed.

## Open items
- Render account and Gemini API key, needed by 30 December.
- 30-50 team-made seed ads and about 20 pilot reviewers.
- Public seed dataset license: not checked, so not used.

## To do
- Create an official Google account for MIRAGE. Use it to send sign-up codes to everyone, replacing the "console" email backend online (asked for by Aradhya, 31 December 2026; not started). Gmail's SMTP ports are blocked on Render's free plan, so sending needs an HTTPS route (Apps Script relay or Brevo).
- Google sign-in client ID: create it under that official account, not a personal one, and add the deployed address to its authorised origins.
- Profile editing, LinkedIn style: profile status and similar details (asked for by Aradhya, 31 December 2026; later, not now).
