from __future__ import annotations

import json
import logging
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from app.mock_services import get_member_profile, get_partner_config
from app.recommendation_engine import build_recommendations

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("agentic-travel-recs")

TOOLS = [
    {
        "name": "get_member_profile",
        "description": "Return mocked member profile, loyalty tier, travel history, and partner ID.",
        "inputSchema": {
            "type": "object",
            "properties": {"member_id": {"type": "string"}},
            "required": ["member_id"],
        },
    },
    {
        "name": "get_recommendations",
        "description": "Generate travel recommendations after enforcing partner-specific caps and category exclusions.",
        "inputSchema": {
            "type": "object",
            "properties": {"member_id": {"type": "string"}},
            "required": ["member_id"],
        },
    },
]


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    body = json.dumps(payload, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/health":
                return json_response(self, HTTPStatus.OK, {"status": "ok"})
            if parsed.path == "/api/member":
                member_id = query.get("member_id", [None])[0]
                if not member_id:
                    return json_response(self, HTTPStatus.BAD_REQUEST, {"error": "member_id is required"})
                member = get_member_profile(member_id)
                return json_response(self, HTTPStatus.OK, member.__dict__)
            if parsed.path == "/api/recommendations":
                member_id = query.get("member_id", [None])[0]
                if not member_id:
                    return json_response(self, HTTPStatus.BAD_REQUEST, {"error": "member_id is required"})
                return json_response(self, HTTPStatus.OK, build_recommendations(member_id))
            if parsed.path == "/mcp/tools":
                return json_response(self, HTTPStatus.OK, {"tools": TOOLS})
            return json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})
        except KeyError as exc:
            LOGGER.warning("not_found path=%s error=%s", parsed.path, exc)
            return json_response(self, HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except Exception as exc:  # defensive for on-call safety
            LOGGER.exception("unexpected_error path=%s", parsed.path)
            return json_response(self, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal server error"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/mcp":
            return json_response(self, HTTPStatus.NOT_FOUND, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            request = json.loads(self.rfile.read(length) or b"{}")
            method = request.get("method")
            params = request.get("params", {})
            request_id = request.get("id")

            if method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                tool_name = params.get("name")
                args = params.get("arguments", {})
                member_id = args.get("member_id")
                if tool_name == "get_member_profile":
                    result = get_member_profile(member_id).__dict__
                elif tool_name == "get_recommendations":
                    result = build_recommendations(member_id)
                else:
                    return json_response(self, HTTPStatus.BAD_REQUEST, {"jsonrpc": "2.0", "id": request_id, "error": {"message": "unknown tool"}})
            else:
                return json_response(self, HTTPStatus.BAD_REQUEST, {"jsonrpc": "2.0", "id": request_id, "error": {"message": "unknown method"}})
            return json_response(self, HTTPStatus.OK, {"jsonrpc": "2.0", "id": request_id, "result": result})
        except KeyError as exc:
            return json_response(self, HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except Exception:
            LOGGER.exception("mcp_unexpected_error")
            return json_response(self, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "internal server error"})


def run(host: str = "127.0.0.1", port: int = 8080) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    LOGGER.info("server_started host=%s port=%s", host, port)
    server.serve_forever()


if __name__ == "__main__":
    run()
