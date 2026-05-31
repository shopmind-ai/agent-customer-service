from agent.state import CustomerServiceState, TokenUsage

_INPUT_COST_PER_M = 3.0
_OUTPUT_COST_PER_M = 15.0


def accumulate(state: CustomerServiceState, response) -> TokenUsage:
    meta = getattr(response, "usage_metadata", None) or {}
    prev = state.get("usage") or {"input_tokens": 0, "output_tokens": 0}
    return {
        "input_tokens":  prev["input_tokens"]  + meta.get("input_tokens", 0),
        "output_tokens": prev["output_tokens"] + meta.get("output_tokens", 0),
    }


def cost_usd(usage: TokenUsage) -> float:
    return (
        usage["input_tokens"]  / 1_000_000 * _INPUT_COST_PER_M +
        usage["output_tokens"] / 1_000_000 * _OUTPUT_COST_PER_M
    )
