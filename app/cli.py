from __future__ import annotations

import argparse
import json
import urllib.request


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo CLI for Agentic Travel Recommendations")
    parser.add_argument("--member-id", default="m-1001")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    args = parser.parse_args()

    url = f"{args.base_url}/api/recommendations?member_id={args.member_id}"
    with urllib.request.urlopen(url, timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))

    print(f"Member: {payload['member']['member_id']} ({payload['member']['loyalty_tier']})")
    print(f"Partner: {payload['partner_config_applied']['brand_name']}")
    print(f"Rules applied: cap={payload['partner_config_applied']['recommendation_cap']}, "
          f"excluded={payload['partner_config_applied']['excluded_categories']}")
    print("Recommendations:")
    for rec in payload["recommendations"]:
        print(f"- [{rec['category']}] {rec['title']} — {rec['reason']} score={rec['score']}")


if __name__ == "__main__":
    main()
