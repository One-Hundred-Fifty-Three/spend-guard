"""Gate for a script that spends money: stop before the monthly cap is reached.

The guard reads daily spend amounts, one per line, oldest first. It compares the spend so
far with a hard cap and returns a status and an exit code. A script calls it before each
paid action and halts when the status is "stop".

What it can and cannot do:
- It can halt work that runs through it. It cannot stop a cloud provider's own billing,
  and it cannot see spend that is not written to the amounts file.
- It uses the projection from products/spend-projector for the warning, and the actual
  spend so far for the hard stop.

Exit codes: 0 ok, 3 warn (at or above the warning share of the cap), 1 stop (cap reached).
Standard library only.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "spend-projector"))
import spend_projector  # noqa: E402

OK, WARN, STOP = "ok", "warn", "stop"
EXIT = {OK: 0, WARN: 3, STOP: 1}


def status(spent_so_far, cap, warn_share=0.8):
    """Return (status, message) for spend so far against a hard cap.

    The hard stop uses actual spend. A warning also fires when the projection for the
    month would exceed the cap, so a script can slow down before it is too late.
    """
    if cap < 0:
        raise ValueError("cap cannot be negative")
    if not 0 < warn_share < 1:
        raise ValueError("warn share must be between 0 and 1")
    if spent_so_far >= cap:
        return STOP, f"stop: spent ${spent_so_far:.2f} has reached the cap of ${cap:.2f}"
    if spent_so_far >= cap * warn_share:
        return WARN, f"warn: spent ${spent_so_far:.2f} is at or above {warn_share:.0%} of the cap of ${cap:.2f}"
    return OK, f"ok: spent ${spent_so_far:.2f} of the cap of ${cap:.2f}"


def check(daily_spend, days_in_month, cap, warn_share=0.8):
    """Return (status, message) using the amounts so far, and the projection for the month."""
    spent = sum(daily_spend)
    state, message = status(spent, cap, warn_share)
    if state == OK:
        projection = spend_projector.project(daily_spend, days_in_month, cap)
        if projection["over_cap_at_month_end"]:
            state = WARN
            message = (f"warn: at this rate the month ends at ${projection['projected_month_end']:.2f}, "
                       f"above the cap of ${cap:.2f}")
    return state, message


def main(argv):
    parser = argparse.ArgumentParser(description="Gate a spending script on a monthly cap.")
    parser.add_argument("file", help="text file with one daily amount per line, oldest first")
    parser.add_argument("--days-in-month", type=int, required=True)
    parser.add_argument("--cap", type=float, required=True, help="hard monthly cap in dollars")
    parser.add_argument("--warn-share", type=float, default=0.8)
    args = parser.parse_args(argv[1:])
    try:
        with open(args.file, encoding="utf-8") as fh:
            amounts = spend_projector.read_amounts(fh.read())
        state, message = check(amounts, args.days_in_month, args.cap, args.warn_share)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(message)
    return EXIT[state]


if __name__ == "__main__":
    sys.exit(main(sys.argv))
