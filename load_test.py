import argparse
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from math import ceil


def request_once(url):
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            response.read()
            status = response.status
    except urllib.error.URLError as error:
        return time.perf_counter() - started, None, str(error)
    return time.perf_counter() - started, status, None


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[max(0, ceil(fraction * len(ordered)) - 1)]


def main():
    parser = argparse.ArgumentParser(description="Measure API request latency.")
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:8000/api/v1/products/",
    )
    parser.add_argument("--requests", type=int, default=500)
    parser.add_argument("--concurrency", type=int, default=25)
    args = parser.parse_args()

    if args.requests < 1 or args.concurrency < 1:
        parser.error("--requests and --concurrency must be positive")

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        results = list(executor.map(request_once, [args.url] * args.requests))

    durations = [duration for duration, _, _ in results]
    failures = [
        (status, error)
        for _, status, error in results
        if status != 200 or error is not None
    ]
    if not durations:
        raise SystemExit("No requests completed.")

    print(f"Requests: {len(results)}; concurrency: {args.concurrency}")
    print(f"HTTP failures: {len(failures)}")
    print(f"p50: {statistics.median(durations) * 1000:.1f} ms")
    print(f"p95: {percentile(durations, 0.95) * 1000:.1f} ms")
    print(f"max: {max(durations) * 1000:.1f} ms")
    if failures:
        print(f"First failure: {failures[0]}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
