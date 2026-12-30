# AI SOC Report Analyzer

A command-line reviewer for SOC 2 vendor audit reports and Security Operations Center incident reports. It accepts text-based PDFs, UTF-8 text, and Markdown. The output is JSON with findings, source quotes, and open questions.

| Mode | Review focus |
| --- | --- |
| `soc2` | Audit period and scope, auditor opinion, exceptions, subservice organizations, customer controls, and vendor follow-ups |
| `incident` | Timeline, affected assets, reported impact, containment, recovery, and defensive follow-ups |

## Status

Early-stage personal project for security and compliance professionals. No production use, adoption metrics, or independent validation are claimed. This tool supports human review; it does not issue an audit opinion or determine compliance.

## Run locally

Use Python 3.10 or newer and set `OPENAI_API_KEY` in your environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyzer.py soc2 vendor-report.pdf > vendor-review.json
python analyzer.py incident incident-report.md > incident-review.json
```

The default model is `gpt-4.1-mini`. Set `OPENAI_MODEL` or pass `--model` to select a model that supports Structured Outputs through the Responses API.

## Try the synthetic example

The included [fictional SOC 2 excerpt](examples/synthetic-soc2.md) is safe to use as an example and contains no real client information. With your authorized API key configured:

```bash
mkdir -p local_outputs
python analyzer.py soc2 examples/synthetic-soc2.md > local_outputs/synthetic-review.json
```

The output will contain claims linked to source quotes and follow-up questions. Results vary by model; verify each claim manually. A live API call may incur charges.

## Source evidence and handling

- PDF citations use one-based physical PDF page numbers. Text and Markdown citations use section 1.
- The analyzer checks that each quote occurs in its cited section after whitespace normalization. The review omits unmatched findings and counts them in the output. A matching quote confirms its location. A human reviewer still needs to check whether the quote supports the claim.
- The CLI reads documents locally and sends extracted text to the OpenAI API with response storage disabled. Run it only with reports you are authorized to send. Shell redirection saves the result locally.
- Apply OCR before reviewing scanned documents. The program reports PDF pages with no extractable text. Inputs are capped at 25 MiB and 100,000 extracted characters.

## Run tests

```bash
python -m unittest discover -v
```

The tests use synthetic reports and simulated API responses. They run without an API key.

See [security and privacy guidance](SECURITY.md) before analyzing non-public documents. Store local inputs in `local_reports/` and generated reviews in `local_outputs/` to keep them out of version control.

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution and testing guidance. This project uses the MIT license; see [LICENSE](LICENSE).
