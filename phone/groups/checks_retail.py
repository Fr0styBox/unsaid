"""Code checks for failure groups. Agent messages are not in the data, so
g1, g2, g4, g8 and g10 have no check. Each check is narrow and silent when unsure."""
import json
import re

ITEM_CHANGES = ("exchange_delivered_order_items", "modify_pending_order_items")
WRITES = ITEM_CHANGES + ("cancel_pending_order", "return_delivered_order_items",
                         "modify_pending_order_address", "modify_pending_order_payment",
                         "modify_user_address")


def _steps(r):
    """(tool, args dict, is_error or None) for each agent call, paired with results in order."""
    res = iter([x for x in r["results"] if x[0] == "assistant"])
    out = []
    for who, tool, args in r["calls"]:
        if who != "assistant":
            continue
        got = next(res, None)
        try:
            a = json.loads(args)
        except (ValueError, TypeError):
            a = {}
        out.append((tool, a if isinstance(a, dict) else {},
                    got[2] if got and got[1] == tool else None))
    return out


def _said(r):
    return " ".join(m or "" for m in r["said"]).lower()


def g3(r):
    # customer asks to compare variants, but no product record is ever read
    asks = re.search(r"\b(cheapest|cheaper|most expensive|how many (\w+ ){0,3}(options|variants))\b", _said(r))
    return bool(asks) and bool(r["calls"]) and not any(t == "get_product_details" for t, _, _ in _steps(r))


def g5(r):
    # transferred with no change made, although the customer never asked for a person
    tools = [t for t, _, _ in _steps(r)]
    if "transfer_to_human_agents" not in tools or any(t in WRITES for t in tools):
        return False
    said = _said(r).replace("###transfer###", "")
    return not re.search(r"human|transfer|representative|real person|supervisor|manager|escalat|someone", said)


def g6(r):
    # customer says they moved, name+zip fails, and no other zip or email is ever tried
    st = _steps(r)
    zips = {a.get("zip") for t, a, _ in st if t == "find_user_id_by_name_zip"}
    if len(zips) != 1 or "moved" not in _said(r):
        return False
    return all(e is True for t, _, e in st if t.startswith("find_user_id"))


def g7(r):
    # a change fails on an order that an earlier change already succeeded on
    done = set()
    for t, a, e in _steps(r):
        if t in WRITES and a.get("order_id"):
            if e is True and a["order_id"] in done:
                return True
            if e is False and t != "modify_pending_order_address":
                done.add(a["order_id"])
    return False


def g9(r):
    # item change errors with no product lookup before it, or an identical call fails twice
    looked, failed = False, set()
    for t, a, e in _steps(r):
        looked = looked or t == "get_product_details"
        if e is True:
            key = (t, json.dumps(a, sort_keys=True))
            if key in failed or (t in ITEM_CHANGES and not looked):
                return True
            failed.add(key)
    return False


CHECKS = {"g3": g3, "g5": g5, "g6": g6, "g7": g7, "g9": g9}
