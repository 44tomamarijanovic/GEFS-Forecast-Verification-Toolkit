"""Verify extracted ensemble temperature forecasts against observations."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import math
from statistics import fmean


def utc(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp needs Z or a UTC offset")
    return dt.astimezone(timezone.utc)


def load(path, fields):
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(fields.split()):
            raise ValueError(f"{path}: expected columns {fields}")
        for row in reader:
            try:
                if None in row or not all(v and v.strip() for v in row.values()):
                    raise ValueError("missing or extra field")
                row = {key: value.strip() for key, value in row.items()}
                temp = float(row["temp_c"])
                if not math.isfinite(temp):
                    raise ValueError("nonfinite temperature")
                if "init" in row:
                    lead = int(row["lead_h"])
                    if lead < 0:
                        raise ValueError("negative lead time")
                    key = (row["site"], utc(row["init"]), lead)
                else:
                    key = (row["site"], utc(row["valid"]))
            except (ValueError, OverflowError) as error:
                raise ValueError(f"{path}:{reader.line_num}: {error}") from error
            yield key, row.get("member"), temp


def crps(values, observed):
    """Empirical CRPS for equally weighted members, O(m log m)."""
    ordered = sorted(values)
    m = len(ordered)
    distance = fmean(abs(x - observed) for x in ordered)
    pair_sum = math.fsum((2 * i + 1 - m) * x for i, x in enumerate(ordered))
    return distance - pair_sum / (m * m)


def verify(forecasts, observations, members=None):
    truth = {}
    for key, _, temp in load(observations, "site valid temp_c"):
        if key in truth:
            raise ValueError(f"duplicate observation {key}")
        truth[key] = temp

    groups = defaultdict(dict)
    for key, member, temp in load(forecasts, "site init lead_h member temp_c"):
        if member in groups[key]:
            raise ValueError(f"duplicate member {member} for {key}")
        groups[key][member] = temp
    if not groups:
        raise ValueError("no forecasts")

    scores = defaultdict(list)
    missing = defaultdict(int)
    for (site, init, lead), ensemble in groups.items():
        valid = init + timedelta(hours=lead)
        if members is not None and len(ensemble) != members:
            raise ValueError(f"{site} {init} +{lead}h: expected {members} members")
        if (site, valid) not in truth:
            missing[lead] += 1
            continue
        obs = truth[site, valid]
        values = ensemble.values()
        scores[lead].append((fmean(values) - obs, crps(values, obs)))
    if not scores:
        raise ValueError("no matching observations")

    report = []
    for lead in sorted(scores.keys() | missing.keys()):
        pairs = scores[lead]
        errors = [error for error, _ in pairs]
        report.append(dict(
            lead_h=lead, matched=len(pairs), missing_obs=missing[lead],
            bias_c=fmean(errors) if pairs else None,
            mae_c=fmean(map(abs, errors)) if pairs else None,
            rmse_c=math.sqrt(fmean(e * e for e in errors)) if pairs else None,
            crps_c=fmean(score for _, score in pairs) if pairs else None,
        ))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forecasts")
    parser.add_argument("observations")
    parser.add_argument("--members", type=int, help="require this many members per case")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.forecasts, args.observations, args.members),
                         indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))
