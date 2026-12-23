# Security Checklist — read when the diff crosses a trust boundary

Maps a diff to the latest OWASP ASVS release and turns the requirements it touches into findings that carry an id. Source of truth: the current release at https://github.com/OWASP/ASVS/releases — verify against the newest stable release there, not the `latest` tag, which is a bleeding-edge rebuild of master. The ids and levels below come from that stable release; when the standard moves, re-read its CSV and update the ids, because a new release adds requirements and may carry ids this file does not.

## 0. How to use it

- ASVS is a requirement list, not a catalogue of vulnerabilities. Map the diff to the chapters it touches and check those; a diff with no trust boundary has no ASVS findings.
- Cite the id the finding breaks: `ASVS V1.2.4`. The id makes the finding checkable; without one it is an opinion.

Levels are verification levels, not severities:

| Level | Applies when |
| --- | --- |
| L1 | every application — the baseline, about a fifth of the requirements, the first-layer defense against common attacks |
| L2 | what most applications should strive for: all of L1 plus L2, about 70% of the standard |
| L3 | applications that need the highest assurance: the whole standard |

- The level is a risk decision the organization makes, depending on the sensitivity of the application and the expectations of its users — a repo usually states none.
- Severity from the level: an L1 breach is MUST FIX; an L2 breach is MUST FIX when the application targets L2 or above, SHOULD FIX otherwise; an L3 breach is SHOULD FIX unless the application targets L3. When the repo states no level, treat the L1 requirement as MUST FIX and say the level is unstated.
- The documentation sections (V2.1, V3.1, V5.1, V6.1, V7.1, V8.1, V11.1, V13.1, V14.1, V15.1, V16.1) require a security document a diff cannot show — skip them unless the diff adds that document.

## 1. Diff shape to chapter

| The diff ... | Load these chapters |
| --- | --- |
| takes untrusted input | V1 encoding and sanitization, V2 validation and business logic |
| writes HTML, JS, CSS, a URL, or a redirect | V1.2 output encoding, V1.3 sanitization, V3.7 redirects |
| builds a query, command, LDAP filter, XPath, mail header, or template | V1.2 injection, V1.3 sanitization |
| fetches an outbound URL | V1.3.6 SSRF, V13.2.4 outbound allowlist, V15.3.2 redirects |
| logs in, resets a password, adds MFA or a recovery path | V6 authentication, V11.4 password hashing |
| issues or verifies a session cookie | V7 session, V3.3 cookie attributes |
| checks a permission or fetches an object by id | V8 authorization |
| issues or verifies a JWT or other self-contained token | V9 tokens, V10 when it carries OAuth/OIDC claims |
| adds an OAuth or OIDC client, provider, or resource server | V10 |
| encrypts, hashes, signs, or generates a secret | V11 cryptography, V13.3 secret management |
| changes TLS or certificate handling | V12 secure communication |
| adds a secret, a config default, or a debug flag | V13.3 secrets, V13.4 information leakage |
| touches personal or sensitive data, caching, or browser storage | V14 data protection |
| uploads, downloads, or extracts a file | V5 file handling |
| changes logging or error responses | V16 logging and error handling, V13.4.5 exposed endpoints |
| bumps a dependency or a build setting | V15.2 components, V15.3 defensive coding |
| handles a request, a header, or an HTTP method | V4 API and web service, V4.1.3 proxy headers |
| adds GraphQL, WebSocket, or WebRTC | V4.3, V4.4, V17 |

## 2. The checks that matter

**Injection and query construction (V1.2, V1.3)**
- A query, command, LDAP filter, XPath expression, or mail header built by concatenating input; the fix is a parameterized call (V1.2.4, V1.2.5, V1.2.6, V1.2.7, V1.3.11).
- Output written into an HTML body, an attribute, a script block, a style, or a URL without encoding for that context (V1.2.1, V1.2.2, V1.2.3).
- A URL built from input that keeps its scheme, so `javascript:` or `data:` survives (V1.2.2).
- Input reaching `eval`, SpEL, a template engine, JNDI, or a regex with unbounded backtracking (V1.3.2, V1.3.7, V1.3.8, V1.3.12).
- Escaping claimed in a comment but absent in the code, or applied on input where the value can also come from the database (V1.2.1).
- Input decoded twice, or encoded before validation instead of at output (V1.1.1, V1.1.2).
- Untrusted data deserialized into arbitrary types, or an XML parser left with external entities enabled (V1.5.1, V1.5.2).

**Validation and business logic (V2, V15.3)**
- Validation on the client only, or a check the trusted service layer can skip (V2.2.2).
- An allowlist that accepts anything, or no check that the value has the expected type, length, and range (V2.2.1).
- A rule about two fields together that neither field checks alone (V2.2.3).
- A flow whose steps can be skipped, replayed, or reordered (V2.3.1, V2.3.4).
- Mass assignment — a request body bound straight onto an entity (V15.3.3).
- A loose comparison or an unchecked type where the value decides the result (V15.3.5).
- Rate limiting or anti-automation removed from an expensive or abusable endpoint (V2.4.1).

**Authorization (V8)**
- Data fetched by an id from the request with no check that this caller may have this object (V8.2.2, V8.2.3).
- A permission checked in the browser, or taken from a field the caller can set (V8.3.1).
- A decision made from a self-contained token whose claims went stale (V8.3.2).
- A check and the action it guards separated by anything that leaves a window open (V15.4.2).

**Authentication and passwords (V6, V11.4)**
- Passwords stored with a plain hash instead of an approved password KDF with current parameters (V11.4.2).
- A password policy that forbids paste or password managers, or forces composition rules (V6.2.5, V6.2.7).
- Forced periodic rotation (V6.2.10).
- No check against breached or common password lists (V6.2.4, V6.2.12).
- No control on credential stuffing or brute force, or a default account left enabled (V6.3.1, V6.3.2).
- A reset or recovery path that skips the factors the login requires (V6.4.3).
- An authentication failure that tells the caller which half was wrong, by message, status code, or timing (V6.3.8).

**Session and cookies (V7, V3.3)**
- A session token that survives login instead of being regenerated (V7.2.4).
- A session token or secret generated without a CSPRNG, or with under 128 bits of entropy (V7.2.3, V11.5.1).
- Logout that leaves the session usable, or an account disabled with live sessions (V7.4.1, V7.4.2).
- No idle or absolute session lifetime (V7.3.1, V7.3.2).
- A cookie without `Secure`, `HttpOnly`, or `SameSite`, or without the `__Host-` prefix where it applies (V3.3.1, V3.3.2, V3.3.3, V3.3.4).
- A sensitive value in `localStorage`, `sessionStorage`, or a script-readable cookie (V14.3.3).

**Self-contained tokens (V9)**
- Claims read before the signature or MAC is verified (V9.1.1).
- The algorithm taken from the token header, so `none` or an attacker-chosen algorithm is accepted (V9.1.2).
- The key material taken from the token or from a request-supplied URL (V9.1.3).
- `exp` or `nbf` not checked (V9.2.1).
- No check that the token is the type the service expects, or that it was issued for this service (V9.2.2, V9.2.3).
- A token accepted as an identity without confirming who signed it (V9.1.3, V10.2.2).

**OAuth and OIDC (V10)**
- A redirect URI accepted without exact comparison against a per-client allowlist (V10.4.1).
- A code flow without PKCE, or a client that accepts an authorization response it did not start (V10.4.6, V10.1.2).
- A resource server that accepts a token minted for another service (V10.3.1).
- A scope claim present but never enforced (V10.3.2).
- A browser client holding a token a backend could proxy instead (V10.1.1).

**Cryptography (V11)**
- A hand-rolled primitive, an outdated one, or a key size under 128 bits of security (V11.2.1, V11.2.3, V11.3.2).
- A secret compared with `==` instead of in constant time (V11.2.4).
- ECB mode, or an unauthenticated cipher where AEAD was available (V11.3.1, V11.3.3).
- A nonce or IV reused with the same key (V11.3.4).
- MD5 or SHA-1 where an approved hash or HMAC was meant (V11.4.1).
- A random value from a non-cryptographic source — `Math.random`, `rand`, a timestamp (V11.5.1).

**Transport (V12)**
- Plaintext HTTP still accepted, or a downgrade fallback (V12.2.1).
- A TLS version below 1.2 enabled (V12.1.1).
- A client that does not validate the certificate it received (V12.3.2).
- An internal hop left unencrypted, or a self-signed certificate accepted without check (V12.3.3, V12.3.4).

**Secrets, config, leakage (V13)**
- A secret, key, or password in the repo, in an image, in a log, or in a default config (V13.3.1).
- A secret readable by more than the component that needs it (V13.3.2).
- Debug mode, a directory listing, a stack trace, a version banner, or an internal endpoint reachable in production (V13.4.2, V13.4.3, V13.4.6, V13.4.5).
- Source control metadata shipped with the build (V13.4.1).
- A proxy header trusted for identity or rate limiting (V4.1.3).

**Data protection (V14)**
- A token, API key, or personal datum in a URL or query string (V14.2.1).
- Sensitive data in a cache that outlives the request (V14.2.2, V14.3.2).
- More fields returned than the caller needs (V14.2.6, V15.3.1).
- No retention or deletion path for personal data (V14.2.7).
- Client-side data left after logout (V14.3.1).

**Files (V5)**
- An upload with no size limit, or a limit only on the client (V5.2.1).
- A file accepted on its extension or client MIME type, with no check of its content (V5.2.2).
- An archive extracted without a bound on uncompressed size or file count (V5.2.3).
- A stored file served from a path the application also writes to (V5.4.1, V5.4.2).
- A file from an untrusted source served without a scan (V5.4.3).

**SSRF and outbound calls (V1.3.6, V13.2.4, V15.3.2)**
- A URL from the caller fetched with no allowlist of scheme, host, port, or path (V1.3.6).
- A redirect followed by the fetch, so an allowed host can point at an internal one (V15.3.2).
- An internal service reachable because the allowlist is missing (V13.2.4).

**Logging and errors (V16)**
- A credential, token, or personal datum in a log line (V16.2.5).
- An authentication attempt or a failed authorization attempt not logged (V16.3.1, V16.3.2).
- Log data interpolated without encoding, so one log entry can forge another (V16.4.1).
- A stack trace, query, or key returned to the caller (V16.5.1).
- A fail-open path — the request proceeds when the check errors out (V16.5.3).

**Components and defensive coding (V15)**
- A dependency with a known unfixed advisory, or no lock on what a package resolves to (V15.2.1, V15.2.4).
- Test code, a sample snippet, or a debug endpoint reachable in production (V15.2.3).
- A prototype-pollution sink — a merge into a plain object from input keys (V15.3.6).
- A request parameter read from both query and body, with one silently winning (V15.3.7).

**HTTP and API surface (V4)**
- A response without a `Content-Type` matching the body, or without a charset (V4.1.1).
- An HTTP method the application does not implement still accepted (V4.1.4).
- Front end and back end disagreeing on where a request ends, so a smuggled request reaches the back end (V4.2.1).
- A GraphQL endpoint with no query depth or cost limit (V4.3.1).
- A WebSocket that is not `wss`, or a handshake with no origin check (V4.4.1, V4.4.2).

**Browser and client (V3)**
- No HSTS, or a `max-age` under a year (V3.4.1).
- A CORS origin reflected from the request instead of taken from an allowlist (V3.4.2).
- No CSP, or a CSP with a wildcard source (V3.4.3).
- No `nosniff`, no referrer policy, no `frame-ancestors` (V3.4.4, V3.4.5, V3.4.6).
- A `postMessage` handler that trusts any origin (V3.5.5).
- An automatic redirect to a host outside the application's control (V3.7.2).

## 3. Gotchas

- The standard is a checklist, not a catalogue: a diff with no trust boundary has no ASVS findings, and a checklist read end to end produces noise.
- A requirement is not a finding. It becomes one only with a concrete case — this input, this caller, this wrong result — and a location.
- Do not demand the documentation sections; a diff cannot show a security document.
- Absence in the diff is not absence in the repo. Check the surrounding code before reporting, or the finding is wrong.
- A missing L2 or L3 control is at most SHOULD FIX unless the application's level says otherwise, and the level is usually unstated — say so.
- An upstream control — framework escaping, a WAF, mTLS — downgrades severity, never dismisses it; record the downgrade inline so the next reviewer sees it.
- The id makes the finding checkable; the case makes it real. One without the other is not a finding.
