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

# Video Walkthrough Script

## 1. Summary — about 60 seconds

This project is a proof-of-concept Agentic Travel Recommendations Service for arrivia's AI Concierge. The goal is to let an AI agent ask for a member profile and personalized travel recommendations while still enforcing partner-specific business rules. My approach is a small Python service with mocked upstream member data and partner configuration services. The core design decision is that the AI agent never owns rule enforcement. The service reads the member's partner ID, loads that partner's configuration, filters excluded categories such as cruises, applies the recommendation cap, and returns the final safe list.

## 2. Code walkthrough — 2 to 4 minutes

Start with `app/mock_services.py`. This file mocks two upstream dependencies: member data and partner configuration. Each member belongs to a partner, and each partner has rules like `recommendation_cap` and `excluded_categories`.

Next, show `app/recommendation_engine.py`. This is the most important file because it centralizes business-rule enforcement. The function `build_recommendations` gets the member, gets the partner config, normalizes excluded categories, removes blocked categories, ranks the remaining recommendations, and only then applies the cap. I am most proud of this ordering because it avoids trusting the AI layer and prevents blocked travel products from leaking into the response.

Then show `app/server.py`. The REST endpoints are `/health`, `/api/member`, and `/api/recommendations`. The MCP-style endpoint is `/mcp`; it supports `tools/list` for discovery and `tools/call` for invocation. The tools are `get_member_profile` and `get_recommendations`.

Finally, show `app/cli.py`. The CLI demonstrates the end-to-end flow by calling the recommendations API and printing the member, partner rules, and final recommendations.

## 3. What I would do differently — 1 to 2 minutes

If I had another hour, I would add more tests around config edge cases: unknown partners, malformed caps, mixed-case categories, and stale config. Before shipping to production, I would validate authentication, timeouts, retry behavior, structured metrics, request IDs, and alerts. I would also add OpenAPI docs and contract tests against the real member and partner configuration services.

## 4. Mandatory AI question — about 1 minute

One specific moment where I disagreed with AI was during architecture planning. The AI suggested a bigger design with a queue and extra orchestration. I pushed back because the prompt asks for a four-week first step by one engineer and says not to add a new infrastructure layer. I chose a synchronous containerized service instead. That is easier to operate on call at 2am, easier to test, and enough to prove MCP discovery, invocation, and partner-rule enforcement.
