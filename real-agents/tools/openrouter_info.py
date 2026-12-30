"""Print the model facts Harbor's Terminus agent needs for an OpenRouter model.

Harbor's model library (litellm) does not know the newest OpenRouter models, so the agent
cannot tell their context size or price. OpenRouter publishes both in a public list.

    python tools/openrouter_info.py openrouter/deepseek/deepseek-v4.1-flash-1214
    -> {"max_input_tokens": 1048576, "max_output_tokens": 65536, "input_cost_per_token": ...}

Add --prices to print a short price line instead of JSON. No key is needed or sent.
"""
import json
import sys
import urllib.request

URL = "https://openrouter.ai/api/v1/models"


def lookup(model):
    wanted = model.removeprefix("openrouter/")
    req = urllib.request.Request(URL, headers={"User-Agent": "model-list-client"})
    with urllib.request.urlopen(req, timeout=40) as r:
        models = json.load(r)["data"]
    for m in models:
        if m["id"] == wanted:
            return m
    close = sorted(m["id"] for m in models if m["id"].split("/")[0] == wanted.split("/")[0])
    sys.exit(f"OpenRouter has no model '{wanted}'. Same provider: {', '.join(close[-12:]) or 'none'}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    m = lookup(args[0])
    top = m.get("top_provider") or {}
    price_in, price_out = float(m["pricing"]["prompt"]), float(m["pricing"]["completion"])
    if "--prices" in sys.argv:
        print(f"{m['id']}: ${price_in * 1e6:.3f} in / ${price_out * 1e6:.3f} out per million tokens, "
              f"context {m['context_length']:,}")
        return
    print(json.dumps({
        "max_input_tokens": m["context_length"],
        "max_output_tokens": min(top.get("max_completion_tokens") or 16384, 65536),
        "input_cost_per_token": price_in,
        "output_cost_per_token": price_out,
        "litellm_provider": "openrouter",
        "mode": "chat",
    }))


if __name__ == "__main__":
    main()
