"""Bounded shared-resource execution; process metadata never vetoes work."""
import copy
import math
import os
import subprocess
import time


def validate_budget(budget, now_ms, max_duration_ms=600000):
    keys = {"id", "mode", "authorizationRef", "startUtcMs", "endUtcMs"}
    if not isinstance(budget, dict) or set(budget) != keys or budget["mode"] != "shared":
        raise ValueError("Explicit shared-resource operator budget required")
    if any(not isinstance(budget[k], str) or not 0 < len(budget[k]) <= limit for k, limit in [("id",128),("authorizationRef",300)]):
        raise ValueError("Bounded budget identity and user-direction reference required")
    values = [now_ms, budget["startUtcMs"], budget["endUtcMs"]]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
        raise ValueError("Finite budget clocks required")
    if type(max_duration_ms) is not int or not 0 < max_duration_ms <= 4500000:
        raise ValueError("Declared bounded phase limit required")
    if not 0 <= budget["startUtcMs"] <= now_ms < budget["endUtcMs"] or not 0 < budget["endUtcMs"] - budget["startUtcMs"] <= max_duration_ms:
        raise ValueError("Current bounded operator budget required; not an exclusive reservation")
    return budget["endUtcMs"] - now_ms


def run_guarded(command, budget, sealed, verify_sources, stop_owned, processes,
                clock=time.time, monotonic=time.monotonic, starter=subprocess.Popen,
                sleep=time.sleep, observe=None, budget_limit_ms=600000):
    budget = copy.deepcopy(budget)
    start = clock() * 1000
    remaining = validate_budget(budget, start, budget_limit_ms)
    verify_sources(sealed)
    deadline = monotonic() + remaining / 1000
    child = starter(command, start_new_session=True)
    last_wall, last_source_check = start, start
    stats = {"resourceMode":"shared", "exclusiveResourceClaim":False,
             "observationErrors":0, "maxOtherCandidates":0, "qualified":False,
             "workerStarted":True, "cleanupSucceeded":True}
    reason = None; code = None; source_after = False; previous = None
    def emit(event):
        if observe is not None:
            try:observe(event)
            except Exception:stats["observationErrors"] += 1
    try:
        while True:
            now = clock() * 1000
            if now < last_wall:reason = "clock-reversed";break
            if now >= budget["endUtcMs"] or monotonic() >= deadline:reason = "run-budget-ended";break
            last_wall = now
            if now - last_source_check >= 1000:
                verify_sources(sealed);last_source_check = now
            try:
                rows = processes()
                candidates = [row for pid,row in rows.items() if row.get("candidate") and pid not in {os.getpid(),child.pid}]
                stats["maxOtherCandidates"] = max(stats["maxOtherCandidates"],len(candidates))
                safe = [{k:r[k] for k in ["pid","ppid","comm","commDigest"] if k in r} for r in candidates[:128]]
                key = repr(safe)
                if key != previous:
                    emit({"atUtcMs":now,"mode":"shared","gpuActivity":"unmeasured","otherCandidates":safe,"otherCandidateCount":len(candidates)})
                    previous = key
            except Exception as error:
                stats["observationErrors"] += 1
                emit({"atUtcMs":now,"mode":"shared","observation":"unavailable","errorType":type(error).__name__})
            code = child.poll()
            if code is not None:
                verify_sources(sealed);source_after = True
                break
            sleep(.2)
    except KeyboardInterrupt:
        reason = "operator-interrupted"
    except Exception as error:
        reason = "source-or-guard-failure:" + type(error).__name__
    finally:
        if child.poll() is None:
            try:stop_owned(child)
            except Exception as error:
                reason = "owned-cleanup-failure:" + type(error).__name__
                stats["cleanupSucceeded"] = False
    stats.update(status=("stopped" if reason in {"run-budget-ended","clock-reversed","operator-interrupted"} else "failed") if reason else ("finished" if code==0 else "failed"),
                 exitCode=child.poll(), sourceIntegrityAfter=source_after)
    if reason:stats["reason"] = reason
    return stats
