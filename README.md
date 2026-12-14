# Lead generation with n8n

Find local businesses through OpenStreetMap, check public contact details and append new leads to Google Sheets. The default search looks for dentists within 8 km of Greater Noida.

[Workflow JSON](workflow/sahil-saeid-lead-generation-n8n.json) · [Setup guide](docs/sahil-saeid-assessment-explanation.pdf) · [Sheet template](docs/Leads.xlsx) · [Architecture PDF](docs/architecture-diagrams.pdf)

## Quick start

1. Import the JSON in n8n. Keep the schedule off while testing.
2. Convert the template to a Google Sheet. Preserve the Leads tab and the twelve column names. Keep Phone as plain text.
3. Select a Google Sheets OAuth credential with access to the file in both Sheets nodes. Keep credentials in n8n. Never commit a configured export or real lead list.
4. Paste the spreadsheet URL into **Config — edit me**. Choose a city and category. Use a small limit for the first run. Set **enrich** to false to skip external websites.
5. Execute manually. Check **Run summary**, then repeat with unchanged inputs. Existing records should keep their status. Enable the schedule and activate the workflow only after the live checks pass.

## Architecture

![Workflow stages and external services](docs/architecture.png)

The city name must identify a single mapped place. The radius uses its centre. The cap applies before contact filtering. Supported examples include dentist, cafe, gym, salon, clinic, restaurant, real_estate and coaching institute. Coaching uses broad training and education tags. Review the matches.

The lookup follows a single key per row, in order of preference from phone to domain to normalized name. A later addition of a phone can change the key. Two branches with the same switchboard may collapse into one row. Read and append are separate requests, so avoid concurrent runs.

![Decision paths, skips and failures](docs/decisions.png)

| Contact detail | Points |
| --- | ---: |
| Phone | 40 |
| Email | 30 |
| Website | 20 |
| Full address | 10 |

High starts at 70, Medium at 40. Lower scores are Low. Scores measure available contact details. They do not predict purchasing intent.

## Reproduce the local test

Run the following commands from the project root. The first needs Node.js. The second needs Python 3.10+ and an n8n CLI on PATH. The recorded tests used n8n 1.123.5 in isolation. Use a maintained installation for deployments.

```sh
node tests/check.mjs
python3 tests/integration.py
```

The integration test imports the original export into a temporary n8n directory, then runs a test copy using loopback HTTP endpoints for map results, websites and row storage. It checks a failed website, an email on /contact, existing email preservation, scores and repeat runs. The two categories use independent storage and identical synthetic cases. GitHub Actions runs the static checks only.

| Search | Fetched | Usable | Within-run duplicates | First additions | Repeat additions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dentist | 7 | 6 | 2 | 4 | 0 |
| Gym | 7 | 6 | 2 | 4 | 0 |

[Canvas](evidence/01-workflow.png) · [Config](evidence/02-config.png) · [First run](evidence/03-synthetic-run-1.png) · [Repeat](evidence/04-synthetic-run-2.png) · [Local rows](evidence/05-local-rows.png)

## Live checks and operating limits

See the [14 December field test](docs/live-test.md) for the Swiss Overpass results and Google Sheets readback. The default Overpass endpoint denied access here. Native n8n Sheets OAuth and the scheduler remain unverified. Before use, confirm the map response, sheet headers and append counts with two categories. Change a status manually and confirm it survives a repeat run.

Only request pages you have permission to access. Restrict outbound traffic to public destinations before enabling enrichment on self-hosted n8n. The website field comes from external data. The lookup skips redirects and checks just the homepage and /contact. Verify any addresses before outreach. Respect the service limits and use a suitable hosted or self-managed endpoint for larger workloads.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the ODbL. All records shown in the test output are synthetic.
