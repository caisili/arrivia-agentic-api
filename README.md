# Agentic Travel Recommendations Service

Proof-of-concept internal service for arrivia's AI Concierge. It exposes a REST API plus a minimal MCP-style JSON-RPC endpoint that an AI agent can discover and invoke.

## Quick Start

```bash
cd arrivia-agentic-travel-recs
python -m app.server
```

In another terminal:

```bash
python -m app.cli --member-id m-1001
curl http://127.0.0.1:8080/mcp/tools
curl -X POST http://127.0.0.1:8080/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_recommendations","arguments":{"member_id":"m-1001"}}}'
```

## Test Scenarios

- `m-1001`: Platinum member under `bank-alpha`; recommendations are capped at 3 and cruise offers are excluded.
- `m-2002`: Gold member under `club-beta`; no recommendation cap and no excluded categories.
- `m-3003`: Silver member under `retail-gamma`; capped at 2 and excludes cruise/luxury.

Run tests:

```bash
PYTHONPATH=. python -m unittest discover -s tests
```
python -m pip install -r requirements.txt
pytest
```

---

# Section A — Architecture & Trade-offs

## Architecture Overview

The service is intentionally small and production-minded for a four-week first step. A Python HTTP service exposes three surfaces: a health endpoint, REST endpoints for direct internal use, and a minimal MCP-style endpoint for AI-agent discovery and invocation. The mocked member data service returns the member ID, loyalty tier, partner ID, and recent travel history. The mocked partner configuration service returns read-only rules such as recommendation caps and excluded categories. The recommendation engine sits between those two upstream services and the AI agent. It loads the member profile, reads the partner configuration for that member's partner, builds candidate recommendations, removes excluded categories, applies the partner cap, and returns an auditable response showing which rules were applied.

The MCP layer supports `tools/list` and `tools/call`. The agent can discover `get_member_profile` and `get_recommendations`, then invoke them with a `member_id`. The REST layer mirrors the same flow for easier testing and future internal integration. In production, this service would run as a container in arrivia's existing cloud/container environment behind standard routing, logging, monitoring, and authentication controls.

## Design Trade-offs

First, I chose a simple synchronous request flow instead of adding queues, event streams, or a new data platform. That keeps the proof-of-concept realistic for one engineer in four weeks and respects the constraint to use existing infrastructure only. The downside is that slow upstream calls would directly affect latency, so production hardening would need timeouts, retries with backoff, and circuit-breaker behavior.

Second, I made partner rule enforcement deterministic and centralized in the recommendation engine instead of trusting the AI agent to filter results. This reduces flexibility but is safer: business rules should be enforced by the service owner, not by prompt instructions. The response also includes `partner_config_applied` so support engineers can verify exactly which cap and exclusions were used.

Third, the MCP endpoint is minimal rather than a full production MCP framework. This is enough to demonstrate discoverable tools and invocation, while avoiding unnecessary dependencies for the first step. Later, I would align the endpoint with arrivia's official MCP server standards once those are finalized.

## Handling Partner Configuration Changes

Because partner configuration is read-only and fetched at recommendation time, a changed cap or new excluded category should take effect without code changes as long as the config schema remains compatible. For example, if `bank-alpha` changes its cap from 3 to 2, the next recommendation request will apply 2. If it adds `luxury` to `excluded_categories`, the service will filter luxury offers automatically. If the configuration service introduces a new field or changes field names, the service needs schema validation, default handling, and contract tests to prevent silent rule failures.

## Four-Week First Step vs. Later

First four weeks: ship the mocked upstream services, recommendation engine, MCP tool discovery/call endpoint, REST API, CLI demo, basic tests for partner caps and exclusions, structured logs, health check, and a short runbook.

Later: add real service authentication, production MCP framework integration, OpenAPI documentation, distributed tracing, metrics dashboards, alerting, config schema validation, caching with safe TTLs, rate limiting, audit logs, canary deploys, and integration tests against staging member/config APIs.

---

# Section B — Production Readiness & Incident Response

## Incident Runbook Entry

**Incident:** A member reports that AI Concierge is showing cruise recommendations even though their partner configuration excludes cruises.

**Severity:** Start as customer-impacting Sev2 if multiple members or a major partner are affected; Sev3 if isolated to one member/session.

**Diagnosis steps:**

1. Collect member ID, partner ID, timestamp, session/request ID, and the exact recommendation shown.
2. Query service logs for that request and confirm the `partner_config_applied` object. Check whether `excluded_categories` contained `cruise` at the time of the request.
3. Call the partner configuration service directly for the partner ID and compare the live config to the value logged by the recommendation service.
4. Reproduce with the REST endpoint and MCP `get_recommendations` tool using the same member ID.
5. Check whether the cruise recommendation came from this service or was added later by the AI agent/UI layer.
6. Inspect recent deployments and config-service changes. Pay special attention to category casing, spelling differences such as `Cruise` vs. `cruise`, stale cache behavior, or schema changes.

**Confirm:** The incident is confirmed if this service returns a recommendation whose normalized category is `cruise` while the partner config contains `cruise` in excluded categories.

**Resolve:** If the bug is in this service, roll back the last deployment if available, or patch the filtering logic to normalize categories and apply exclusions before caps. Add a regression test for that partner. If the issue is stale config, reduce/disable the unsafe cache and refresh config. If the issue is downstream UI/agent behavior, block cruise rendering for that partner at the downstream layer and open a follow-up bug. After resolution, replay affected member requests and notify support with the confirmed cause and fix.

## Part B2 — Required Reasoning Question

A plausible but incorrect AI coding assistant answer would be: "Filter excluded categories after ranking and applying the partner recommendation cap." At first this sounds harmless because the final list still removes blocked categories. However, it can create fewer recommendations than allowed and can hide valid offers. For example, if a partner has a cap of 3 and the top three ranked items include two cruise offers, applying the cap first leaves only one valid recommendation after filtering. The correct order is to apply hard business exclusions first, then rank and cap the remaining valid recommendations.

I would catch this by writing tests that include blocked categories in the highest-ranked candidates and then verifying the service returns up to the allowed cap using only eligible categories. I would also inspect the response payload to confirm the applied partner config, check logs for the filtering step, and compare behavior against product requirements before shipping. I would not accept AI-generated code for partner rules unless the tests prove the ordering, tenant isolation, and default behavior are correct.

---

# Section C — AI Usage Log

1. **Initial architecture brainstorming**
   - Asked AI to outline a small architecture for an Agentic Travel Recommendations API with MCP support.
   - It suggested adding queues, vector databases, and a more complex orchestration layer.
   - I rejected those parts because the prompt requires existing infrastructure and a four-week first step. I kept the idea of separating member lookup, partner config lookup, and recommendation rule enforcement.

2. **MCP endpoint shape**
   - Asked AI for a simple way to expose discoverable tools for an AI agent.
   - It suggested `tools/list` and `tools/call` JSON-RPC-style operations.
   - I kept that simplified interface because it demonstrates MCP-style discovery/invocation without adding a heavy dependency. I changed the implementation to keep all business-rule enforcement inside the service instead of in prompts.

3. **Rule-enforcement tests**
   - Asked AI what failure cases should be tested for partner-specific recommendations.
   - It suggested testing caps and exclusions separately.
   - I kept those tests and added cases for multiple partners so tenant-specific rules are not accidentally shared across partners.

---


