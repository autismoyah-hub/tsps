"""Exercise discovery and every authoring card over a clean stdio connection."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


# Check the catalog explicitly. A client can show every tool before the first call.
PRIOR = re.compile(
    r"\b(?:Strong|Mid|Weak)\b|[Gg]oal v6\b.{0,15}\d{4}|"
    r"(?i:owner found|winner lost|verdict ground truth|owner[- ](?:rated|rejected)|graded weak|"
    r"\d+(?:\.\d+)?\s*%\s*(?:vs\.?|versus)\s*\d+(?:\.\d+)?\s*%)"
)


def check_language(surface, response):
    if PRIOR.search(json.dumps(response, ensure_ascii=False)):
        raise RuntimeError(f"Review historical grade exposure in {surface}")


def main():
    path = Path(__file__).resolve().parent / "mcp" / "server.py"
    with TemporaryDirectory(prefix="forge test ") as cwd:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("OSRS_", "PYTHON"))}
        env["OSRS_FORGE_STRICT_ISOLATION"] = "1"

        def query(requests):
            batch = "".join(json.dumps(dict(jsonrpc="2.0", id=i, method=name, params=args)) + "\n"
                            for i, (name, args) in enumerate(requests))
            run = subprocess.run([sys.executable, "-I", "-B", str(path)], env=env, input=batch,
                                 capture_output=True, cwd=cwd, text=True, timeout=60, check=True)
            replies = [json.loads(s) for s in run.stdout.splitlines()]
            if [r["id"] for r in replies] != list(range(len(requests))):
                raise RuntimeError("Incomplete MCP response")
            for r in replies:
                result = r["result"]
                if result.get("isError"):
                    raise RuntimeError(result["content"][0]["text"])
                yield json.loads(result["content"][0]["text"]) if "content" in result else result

        def call(name, **kwargs):
            return "tools/call", {"name": name, "arguments": kwargs}

        listing, choice = query([("tools/list", {}), call("get_agent_bootstrap")])
        for tool in listing["tools"]:
            check_language("tools/list "+tool["name"], tool)
        check_language("tools/list", listing)
        check_language("compact discovery", choice)
        names = {t["name"] for t in listing["tools"]}
        ids = choice["domains"]
        if len(names) != len(listing["tools"]) or len(set(ids)) != 10 or len(ids) != 10:
            raise RuntimeError("Check tools and domains")
        checks = [call("get_agent_bootstrap", domain_id=d) for d in ids]
        words = {}
        for domain, obj in zip(ids, query(checks), strict=True):
            check_language(domain+" compact", obj)
            card = obj["card"]
            missing = {s["tool"] for s in card["steps"]} - names
            if missing or obj["domain_id"] != domain or not card["repairs"] or not card["proof"]:
                raise RuntimeError(f"Check {domain}, unregistered {missing}")
            words[domain] = len(json.dumps(card).split())
        # A clean heading does not cover nested helper descriptions or contracts.
        requests = [call("forge_doctor"), call("get_agent_bootstrap", compact=False), call("list_domains"),
                    call("list_profiles"), call("forge_fable_craft_info")]
        for d in ids:
            requests.extend([call(tool, domain_id=d, compact=False) if tool == "get_agent_bootstrap"
                             else call(tool, domain_id=d) for tool in
                             ("inspect_domain", "get_agent_bootstrap", "read_guide", "forge_get_playbook", "resolve_profile")])
        for (_, params), response in zip(requests, query(requests), strict=True):
            domain = params["arguments"].get("domain_id", "general")
            if params["name"] == "read_guide" and not response.get("portable_playbook"):
                raise RuntimeError(f"Missing guide in {domain}")
            check_language(domain+" "+params["name"], response)
        print(json.dumps({"tools": len(names), "compact_card_words": words,
                          "guides_checked": len(ids), "onboarding_responses": len(requests)+len(checks)+2,
                          "tool_descriptions_checked": len(names), "native_tested": False}))


if __name__ == "__main__":
    main()
