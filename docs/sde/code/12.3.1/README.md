# Acme Freight Monitor

Inspect synthetic invoice job statuses through a small Next.js App Router application. The first invoice list is rendered on the server. The client component selects and refreshes one job through a same-origin route that relays reads to a local backend fixture.

## Run the verified browser suite

From `docs/sde`, copy the lab into a scratch directory so builds and browser test output stay out of the study tree.

```sh
freight_dir=$(mktemp -d)
cp -R code/12.3.1/. "$freight_dir/"
cd "$freight_dir"
npm ci
npx playwright install chromium --only-shell
npm run build
npm test
```

The verified stack used Node.js 24.18.0, Next.js 16.5.3, React 19.3.1, Tailwind CSS 4.3.5 and Playwright 1.66.1 with headless Chromium. Playwright starts and stops the two loopback processes. Use free ports 3112 and 3113. Chromium needs its normal operating-system libraries.

The tests check the initial list without page JavaScript, API response codes and cache header, cancellation when switching jobs, retry after an injected 502, responsive layout, and keyboard focus. The data consists of three synthetic jobs. The fixture implements read-only routes for the exercise.

## Open the monitor manually

Inside the scratch copy, run `npm run backend` in one shell and `npm run dev` in another. Open `http://127.0.0.1:3112`. The backend listens on loopback port 3113. When running an alternative authorized local backend, set `FREIGHT_BACKEND_ORIGIN` on the Next.js process and keep it out of browser-facing properties. Stop both processes when finished.

## Follow the data

- [backend.mjs](backend.mjs) exposes the fixture's list and individual records.
- [app/page.jsx](app/page.jsx) requests the list directly on the server.
- [app/backend.js](app/backend.js) owns the backend address, timeout, and response checks.
- [app/job-monitor.jsx](app/job-monitor.jsx) renders the list snapshot and owns the selection and refresh revision.
- [app/use-job-status.js](app/use-job-status.js) owns the browser request and its cleanup.
- [Job Route Handler](app/api/jobs/[id]/route.js) translates backend outcomes at the browser-facing boundary.
- [tests/monitor.spec.mjs](tests/monitor.spec.mjs) checks the production build in the browser and by HTTP.

The invoice list shows its initial server snapshot. The refresh button updates the selected invoice's detail. This example uses public synthetic data. A real multi-tenant deployment needs authentication and authorization at the relevant read boundaries.
