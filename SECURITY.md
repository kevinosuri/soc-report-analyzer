# Security and privacy

The analyzer extracts document text locally and sends the extracted text to an external OpenAI API when a live analysis is requested. It is not a local-only document review system. Disabling response storage is not a guarantee of zero retention or compliance with a particular privacy regime.

Only process content that you are authorized to disclose to the selected API provider. Do not submit sensitive audit reports, personal data, credentials, or regulated information unless the necessary approvals and contractual safeguards are in place. Keep API keys in environment variables. Treat model outputs as untrusted; matching evidence to a source section does not establish that a finding is correct.

Use synthetic examples and mocked API responses for demonstrations and development tests. Never attach sensitive reports or exploit details to a public issue. If you discover a vulnerability, contact the repository maintainer privately before disclosing sensitive details.
