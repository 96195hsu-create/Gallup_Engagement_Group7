# frontend/

Next.js 16 + Tailwind web app. It only shows strings the backend already formatted and never computes a statistic. Needs the backend on port 8000 (`/api` is proxied there by `next.config.ts`).

| file | what it is |
| --- | --- |
| `app/` | One folder per screen (Next.js App Router), plus layout and design tokens |
| `components/` | Shared UI pieces |
| `lib/` | API client, data hooks, per-browser conveniences |
| `public/` | Static files: the EnvolAI logo |
| `AGENTS.md` | Next.js's own notes for coding agents (this version differs from older Next.js) |
| `next.config.ts`, `tsconfig.json`, `eslint.config.mjs` | Build (with the `/api` proxy), TypeScript and lint settings |
| `package.json`, `package-lock.json` | Dependencies (`npm install`) and scripts |
| `scripts/` | `render-diagrams.mjs`: draws `docs/diagrams/*.mmd` as SVG (`npm run diagrams`) |
| `.gitignore` | Build output and `node_modules/` stay out of Git |

```bash
npm install
npm run dev     # http://localhost:3000
```
