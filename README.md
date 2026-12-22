# Spend guard

A small, local gate for a script that spends money. Before each paid action, the script runs the guard. The guard reads the spend so far, compares it with a monthly cap, and returns an exit code. A script halts when the code is 1.

## Read this first: what it cannot do

The guard cannot stop a cloud provider's own billing. It cannot see spend that is not written to the amounts file, and it cannot stop anything that does not call it. It is a gate for work you run through it, not a switch on your account. Any hard stop on a provider's side needs that provider's own billing controls.

## Exit codes

- 0: ok, spend is below the warning share of the cap.
- 3: warn, spend is at or above the warning share (default 80%), or the month's projection would exceed the cap.
- 1: stop, spend has reached the cap. The script should not make the next paid call.
- 2: bad input, such as a missing file or a bad number. Treat this as a stop too.

## Use in a script

Keep one daily amount per line in `spend.txt`, oldest first, and add to it after each day's spend. Then gate each paid action:

    python3 spend_guard.py spend.txt --days-in-month 30 --cap 200 || exit 1

The `||` stops the script on any non-zero code. Use the exit code 3 check instead if you want to keep going and only log a warning.

## How it decides

The hard stop uses the actual spend so far. The warning uses the spend so far against the warning share, and also the straight-line projection for the month from `products/spend-projector`. The projection is an estimate, not a forecast.

## Tests

    python3 -m unittest -v test_spend_guard.py

Sixteen tests cover the status thresholds, the projection-based warning, the hard stop, custom warning shares, bad input, the exit codes, and that the cap is required. The projector's own tests must also pass, since this tool depends on it.

## Demand test

See `DEMAND_TEST.md`. It is a plan only. It has not been run, and it needs the owner's approval before anything is posted.

## Licence

No licence has been chosen. Until one is added, the code is not licensed for reuse by others.
