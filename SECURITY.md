# Security policy

Open Skills is an experimental instruction library and local workflow toolkit. Using a security skill does not certify the safety of analyzed code.

For a vulnerability in this repository, prefer the GitHub repository's **private vulnerability reporting** facility if its maintainer has enabled it. Otherwise contact the repository maintainer privately using an existing trusted channel. **Do not post exploit details, keys, personal data, or live sensitive endpoints in public issues.** We do not publish a response-time guarantee.

Scope restrictions:
- No scanning or exploit attempts against systems you do not control or have written permission to test.
- No automatic execution of untrusted repository scripts through ASTRA or the synthetic evaluation harness. `behavior_eval.py` reads text files only. It never calls model APIs, the network or fixture code.
- Fixtures use reserved `.invalid` hostnames. Published evaluation runs contain model text only, with no credentials.
- No secrets, private client artifacts, real credentials or production logs in evaluation fixtures.
- CI uses no production secrets and has read-only repository permissions; untrusted pull requests are not given privileged tokens.

If you install a skill into another project, audit its instructions and bundled scripts first. The installer refuses to overwrite existing targets; it does not determine that arbitrary third-party code is safe.
