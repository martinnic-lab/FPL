"""Select a public squad baseline without treating Free Hit picks as permanent."""

CHIPS = (None, "wildcard", "freehit", "bboost", "3xc")


def pick_chip(payload):
    if isinstance(payload, dict) and "active_chip" in payload:
        chip = payload["active_chip"]
        if chip in CHIPS:
            return chip
    return "unknown"


def select(latest_gw, latest_picks, previous_picks=None):
    """Return (picks, source GW, scope), never an authenticated editable team."""
    chip = pick_chip(latest_picks)
    if chip == "freehit":
        # Transfers in the Free Hit GW, even before activation, do not persist.
        if latest_gw and latest_gw > 1 and pick_chip(previous_picks) not in ("freehit", "unknown"):
            return previous_picks.get("picks", []), latest_gw - 1, "pre_free_hit_public_baseline"
        return [], None, "free_hit_baseline_unavailable"
    if chip == "unknown" or latest_gw is None:
        return [], None, "public_chip_status_unverified"
    return latest_picks.get("picks", []), latest_gw, "post_deadline_public_only"
