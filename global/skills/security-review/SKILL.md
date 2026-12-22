---
name: security-review
description: "Use for defensive security review of project changes and trust boundaries."
---

# Security Review

Review only authorized local project material. Identify assets and boundary crossings, then inspect relevant authn/authz, validation, injection, serialization, secret handling, transport, data retention and dependencies. Prefer explicit deny-by-default authorization and least privilege. Flag unsafe defaults, sensitive logs and data exposure. For each finding include location, evidence, impact, confidence, remediation and safe local test suggestion. No external scans or exploitation. Do not claim compliance or absence of vulnerabilities from partial review.
