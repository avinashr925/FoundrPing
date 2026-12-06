# Founder Email Finder Sample Results (`docs/EMAIL_SAMPLE_RESULTS.md`)

Ran the `email_finder` verification ladder on **20 verified founders** across distinct Indian startups.

> **IMPORTANT CAVEAT:** **No emails were sent.** Active SMTP `RCPT TO` probing was kept **OFF** (`enable_smtp_probe=False`) to respect mail servers and avoid sender IP reputation damage. Results reflect domain resolution, polite public-page inspection (honoring `robots.txt`), syntax checks, role/disposable filtering, and live DNS MX lookups (`dnspython`).

| # | Founder | Startup | Domain | MX Ok | Mail Provider | Top Candidate | Confidence | Public Emails Found |
|---:|---|---|---|:---:|---|---|---|---|
| 1 | Vivek Raghavan | Sarvam AI | `sarvam.ai` | Yes | Google Workspace | `vivek@sarvam.ai` | `pattern+MX-ok` | None |
| 2 | Bhavish Aggarwal | Krutrim | `chat.olakrutrim.com` | No | none | `bhavish@chat.olakrutrim.com` | `unverified` | None |
| 3 | Soham Ganatra | Composio | `composio.dev` | Yes | Google Workspace | `soham@composio.dev` | `pattern+MX-ok` | None |
| 4 | Nikunj Bajaj | TrueFoundry | `truefoundry.com` | Yes | Google Workspace | `nikunj@truefoundry.com` | `pattern+MX-ok` | None |
| 5 | Tanmai Gopal | Hasura | `hasura.io` | Yes | Google Workspace | `tanmai@hasura.io` | `pattern+MX-ok` | None |
| 6 | Abhishek Nayak | Appsmith | `appsmith.com` | Yes | Google Workspace | `abhishek@appsmith.com` | `pattern+MX-ok` | None |
| 7 | Navaneeth P.K. | ToolJet | `tooljet.ai` | Yes | Custom / Other MX | `navaneeth@tooljet.ai` | `pattern+MX-ok` | None |
| 8 | Pranav Raj S | Chatwoot | `chatwoot.com` | Yes | Google Workspace | `pranav@chatwoot.com` | `pattern+MX-ok` | None |
| 9 | Vamsi Kurama | Plane | `plane.so` | Yes | Google Workspace | `vamsi@plane.so` | `pattern+MX-ok` | None |
| 10 | Pranay Prateek | SigNoz | `signoz.io` | Yes | Google Workspace | `pranay@signoz.io` | `pattern+MX-ok` | None |
| 11 | Sudarshan Kamath | Smallest.ai | `smallest.ai` | Yes | Google Workspace | `sudarshan@smallest.ai` | `pattern+MX-ok` | None |
| 12 | Maitreya Wagh | Bolna | `bolna.ai` | Yes | Google Workspace | `maitreya@bolna.ai` | `pattern+MX-ok` | None |
| 13 | Rohit Agarwal | Portkey | `portkey.ai` | Yes | Enterprise Gateway | `rohit@portkey.ai` | `pattern+MX-ok` | None |
| 14 | Akshay Deo | Maxim AI | `getmaxim.ai` | Yes | Google Workspace | `akshay@getmaxim.ai` | `pattern+MX-ok` | None |
| 15 | Prajwal Prakash | Clueso | `clueso.io` | Yes | Google Workspace | `prajwal@clueso.io` | `pattern+MX-ok` | privacy@clueso.io |
| 16 | Mukesh Bansal | Nurix AI | `nurix.ai` | Yes | Google Workspace | `mukesh@nurix.ai` | `pattern+MX-ok` | None |
| 17 | Sharad Sanghi | Neysa | `neysa.ai` | Yes | Microsoft 365 | `sharad@neysa.ai` | `pattern+MX-ok` | partners@neysa.ai, whistleblower@neysa.ai |
| 18 | Ankur Edkie | Murf AI | `murf.ai` | Yes | Google Workspace | `ankur@murf.ai` | `pattern+MX-ok` | enterprise@murf.ai, alliances@murf.ai |
| 19 | Nishant Modak | Last9 | `last9.io` | Yes | Google Workspace | `nishant@last9.io` | `pattern+MX-ok` | None |
| 20 | Rukmangada Kandyala | Testsigma | `testsigma.com` | Yes | Google Workspace | `rukmangada@testsigma.com` | `pattern+MX-ok` | None |

## Summary Statistics
- **Sample size:** 20 founders
- **`verified-public`:** 0
- **`pattern+MX-ok`:** 19 (domain accepts mail; specific mailbox unconfirmed without sending)
- **`unverified`:** 1

### Mail Provider Breakdown (from MX Records)
- Google Workspace: 16
- none: 1
- Custom / Other MX: 1
- Enterprise Gateway: 1
- Microsoft 365: 1

### Honest Takeaways
- Almost all Indian tech startups use **Google Workspace** or **Microsoft 365 / Zoho**, which accept `MX` lookups cleanly but either act as catch-alls or rate-limit SMTP `RCPT TO` probes.
- Therefore, `pattern+MX-ok` means *the company domain receives email and the candidate matches common startup naming priors* — **not** that the individual inbox is confirmed.
