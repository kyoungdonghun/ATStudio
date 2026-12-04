"""Local arithmetic for a single live-service capture, without filesystem or provider access."""
import argparse
import json
from math import ceil


def estimate(source, dump, metadata, source_cap, retrieval_cap, up, down, other_seconds, window):
    values = (source, dump, metadata, source_cap, retrieval_cap, up, down, other_seconds, window)
    if any(type(v) is not int or v <= 0 for v in values) or window > 1800:
        raise ValueError("Positive limits and an attachment window of at most 1800 seconds are required")
    selected = source + dump + metadata
    # Stress scenario: incompressible new input, no cache hit. Actual transfer and elapsed
    # time must be measured; leftover seconds also cover hashing, object requests and SQL.
    transfer_seconds = ceil(selected / (up * 1024)) + ceil(selected / (down * 1024))
    return {
        "logical_bytes_budgeted": selected,
        "two_application_source_hash_passes_bytes": 2 * source,
        "full_verification_logical_bytes_budgeted": selected,
        "source_fits": source <= source_cap,
        "retrieval_fits": selected <= retrieval_cap,
        "transfer_model_seconds": transfer_seconds,
        "window_reserve_after_transfer_model_seconds": window - transfer_seconds,
        "modeled_time_with_reserve_fits": transfer_seconds + other_seconds <= window,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "dump", "metadata", "source-cap", "retrieval-cap", "up-kib", "down-kib",
                 "other-seconds", "window"):
        parser.add_argument("--" + name, type=int, required=True)
    a = parser.parse_args()
    result = estimate(a.source, a.dump, a.metadata, a.source_cap, a.retrieval_cap, a.up_kib,
                      a.down_kib, a.other_seconds, a.window)
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if all(result[key] for key in
                             ("source_fits", "retrieval_fits", "modeled_time_with_reserve_fits")) else 2)
