<div align="center">

[**中文**](README.md) · [**English**](README.en.md)

# daily-micro-decision · Daily micro-decision list system

**Turn a daily 3-5 item decision list into a one-tap ritual: reply `1A` / `2B`, the handler routes each choice by your agent-governance red lines.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Runtime](https://img.shields.io/badge/Runtime-Hermes%20Agent-blueviolet)](https://hermes-agent.nousresearch.com)
[![Language](https://img.shields.io/badge/Language-Python%203.11+-blue)]()
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen)]()

> The decision list arrives at 8am; you reply `1A/2B/N done`, and the AI knows what to do.<br>
> Payments, real-money trades, external publishing — red-line actions are only ever flagged, never performed.

[What it solves](#what-it-solves) · [Quick start](#quick-start) · [Install](#install) · [Layout](#layout)

</div>

---

## What it solves

| Pain point | Solution |
|---|---|
| Dozens of small decisions daily, forgotten after replying | Numbered cards; one-line replies like `1A/2B/N done` |
| AI can't tell what it may do alone vs. what it must ask | Built-in red-line routing: payments/trading/publishing/relationships → flag, draft, or route to review — **never execute** |
| How are replies parsed? | `reply.py --reply "1A"` parses number + option, logs it, updates pending state |

Supported reply formats: `1A`, `2B`, `#1=A`, bare `A`, `N done` (done outside the system, removed from pending).

## Quick start

```bash
python3 reply.py --reply "1A"      # process a reply
python3 reply.py --scan            # scan pending actions
python3 reply.py --selftest        # self-check: routing / red lines / parsing (exit 0 = ok)
```

Full cron setup (recommended):

1. Every 08:00 an agent generates 3-5 decision cards (numbered, with options and red-line labels)
2. The user replies `1A/2B/...` in any chat window
3. `reply.py` parses the reply → routes per red lines → records state

State file: `~/.hermes/state/daily-micro-decision/` (auto-created).

## Install

```bash
git clone https://github.com/HDylanYueH/daily-micro-decision.git
cd daily-micro-decision
# Python 3.11+, pure standard library
```

### Dependencies

- Python 3.11+
- No third-party deps

## Layout

```text
reply.py                    Reply parser (number+option → red-line routing → state + log)
references/
  card-examples.md          Card format & reply examples (fictional, 8 cards across 6 topics)
```

## License

MIT © HDylanYueH
