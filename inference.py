from __future__ import annotations
from collections import defaultdict


def rule_contradiction_check(kb: set, murder_location: str, murder_time: str) -> set:
    """
    IF claims(X, T, L1) AND seen_at(X, T, L2) AND L1 != L2
    THEN contradiction(X, T, lying)
    """
    new_facts: set = set()
    claims   = {f for f in kb if f[2] == "claims"}
    seen_ats = {f for f in kb if f[2] == "seen_at"}

    for suspect, time_slot, _, loc_claimed in claims:
        for s_suspect, s_time, _, loc_confirmed in seen_ats:
            if (suspect == s_suspect
                    and time_slot == s_time
                    and loc_claimed != loc_confirmed):
                new_facts.add((suspect, time_slot, "contradiction", "lying"))

    return new_facts



def rule_weapon_proximity(kb: set, murder_location: str, murder_time: str) -> set:
    """
    IF has_weapon(X, T) AND seen_at(X, T, murder_location)
    THEN suspect(X, T, near_weapon_at_scene)
    """
    new_facts: set = set()
    has_weapons = {f for f in kb if f[2] == "has_weapon"}
    seen_ats    = {f for f in kb if f[2] == "seen_at"}

    for suspect, time_slot, _, _ in has_weapons:
        for s_suspect, s_time, _, location in seen_ats:
            if (suspect == s_suspect
                    and time_slot == s_time
                    and location == murder_location):
                new_facts.add((suspect, time_slot, "suspect", "near_weapon_at_scene"))

    return new_facts



def rule_alibi_break(kb: set, murder_location: str, murder_time: str) -> set:
    """
    IF seen_at(X, murder_time, L) AND L != murder_location
    THEN cleared(X, murder_time, not_at_scene)
    """
    new_facts: set = set()
    seen_ats = {f for f in kb if f[2] == "seen_at"}

    for suspect, time_slot, _, location in seen_ats:
        if time_slot == murder_time and location != murder_location:
            new_facts.add((suspect, time_slot, "cleared", "not_at_scene"))

    return new_facts



def rule_suspicious_movement(kb: set, murder_location: str, murder_time: str) -> set:
    """
    IF contradiction(X, T1, lying) AND contradiction(X, T2, lying) AND T1 != T2
    THEN suspect(X, multiple_lies, high_priority)
    """
    new_facts: set = set()
    contradictions = {f for f in kb if f[2] == "contradiction" and f[3] == "lying"}

    lie_slots: dict[str, list] = defaultdict(list)
    for suspect, time_slot, _, _ in contradictions:
        lie_slots[suspect].append(time_slot)

    for suspect, slots in lie_slots.items():
        if len(set(slots)) >= 2:
            new_facts.add((suspect, "multiple_lies", "suspect", "high_priority"))

    return new_facts



def forward_chain(knowledge_base: list, mystery: dict) -> list:
    """
    Saturates the knowledge base by firing all 4 rules until no new facts
    can be derived (fixed-point / data-driven forward chaining).

    Parameters
    ----------
    knowledge_base : list of tuples  — NOT mutated
    mystery        : active mystery dict — reads murder_location & murder_time only

    Returns
    -------
    list of tuples — original facts + all newly derived facts
    """
    murder_location: str = mystery.get("murder_location", "")
    murder_time:     str = mystery.get("murder_time", "")

    kb: set = set(map(tuple, knowledge_base))

    rules = [
        rule_contradiction_check,
        rule_weapon_proximity,
        rule_alibi_break,
        rule_suspicious_movement,
    ]

    changed = True
    while changed:
        changed = False
        for rule in rules:
            for fact in rule(kb, murder_location, murder_time):
                if fact not in kb:
                    kb.add(fact)
                    changed = True

    return list(kb)



def print_inferences(kb: list, label: str = "") -> None:
    derived_types = {"contradiction", "cleared", "suspect"}
    icons = {
        "contradiction": "🔴 LIE DETECTED",
        "cleared":       "🟢 CLEARED",
        "suspect":       "🟡 FLAGGED",
    }
    derived = [f for f in kb if f[2] in derived_types]
    header = f"  [ {label} ]" if label else "  [ Inferences ]"
    print(header)
    if not derived:
        print("    (none yet)")
        return
    for f in sorted(derived, key=str):
        print(f"    {icons.get(f[2], f[2])}: {f}")


# ---------------------------------------------------------------------------
# Smoke test using the real TEST_MYSTERY ground truth
# Run with:  python inference.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    # ── Paste of TEST_MYSTERY from structures.py ──────────────────────────
    SUSPECTS  = ["Ana", "Ben", "Cara", "Dan", "Eve"]
    LOCATIONS = ["Kitchen", "Library", "Study", "Hallway", "Garden"]
    TIME_SLOTS = ["8PM", "9PM", "10PM", "11PM"]
    WEAPONS   = ["Knife"]

    TEST_MYSTERY = {
        "suspects":   SUSPECTS,
        "locations":  LOCATIONS,
        "time_slots": TIME_SLOTS,
        "weapons":    WEAPONS,
        "ground_truth": {
            "Ana":  {"8PM": "Kitchen",  "9PM": "Library",  "10PM": "Study",   "11PM": "Hallway"},
            "Ben":  {"8PM": "Garden",   "9PM": "Library",  "10PM": "Kitchen", "11PM": "Study"},
            "Cara": {"8PM": "Study",    "9PM": "Hallway",  "10PM": "Garden",  "11PM": "Kitchen"},
            "Dan":  {"8PM": "Library",  "9PM": "Kitchen",  "10PM": "Hallway", "11PM": "Garden"},
            "Eve":  {"8PM": "Hallway",  "9PM": "Garden",   "10PM": "Library", "11PM": "Library"},
        },
        "alibis": {
            "Ana":  {"8PM": "Kitchen",  "9PM": "Library",  "10PM": "Study",   "11PM": "Hallway"},
            "Ben":  {"8PM": "Garden",   "9PM": "Garden",   "10PM": "Study",   "11PM": "Study"},   # LIES @ 9PM & 10PM
            "Cara": {"8PM": "Study",    "9PM": "Hallway",  "10PM": "Garden",  "11PM": "Kitchen"},
            "Dan":  {"8PM": "Library",  "9PM": "Kitchen",  "10PM": "Hallway", "11PM": "Garden"},
            "Eve":  {"8PM": "Hallway",  "9PM": "Garden",   "10PM": "Library", "11PM": "Library"},
        },
        "murderer":        "Ben",
        "murder_time":     "10PM",
        "murder_location": "Kitchen",
        "weapon":          "Knife",
        "weapon_holder": {
            "8PM":  "Ana",
            "9PM":  "Ben",
            "10PM": "Ben",
            "11PM": "Ben",
        },
    }

    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║   THE ALIBI — Inference Engine Test (Real Mystery Data)  ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"\n  Murderer   : {TEST_MYSTERY['murderer']}")
    print(f"  Murder at  : {TEST_MYSTERY['murder_location']} @ {TEST_MYSTERY['murder_time']}")
    print(f"  Weapon     : {TEST_MYSTERY['weapon']}")
    print("\n  Goal: engine must flag Ben via all 4 rules.\n")

    kb: list = []

    # ── Step 1 ─────────────────────────────────────────────────────────────
    # Player interviews Ben. He claims Study @ 10PM (LIE — he was in Kitchen).
    print("─" * 60)
    print("STEP 1 | Interview Ben → claims Study @ 10PM")
    kb.append(("Ben", "10PM", "claims", "Study"))
    kb = forward_chain(kb, TEST_MYSTERY)
    print_inferences(kb, "After interview")
    # No inference yet — we only have a claim, no physical evidence to contradict it.

    # ── Step 2 ─────────────────────────────────────────────────────────────
    # Player examines the Kitchen at 10PM.
    # game_logic._do_examine would add seen_at + has_weapon for Ben.
    print("\n─" * 60)
    print("STEP 2 | Examine Kitchen @ 10PM  (ground truth: Ben is here with Knife)")
    kb.append(("Ben", "10PM", "seen_at",   "Kitchen"))
    kb.append(("Ben", "10PM", "has_weapon", "Knife"))
    kb = forward_chain(kb, TEST_MYSTERY)
    print_inferences(kb, "After examine Kitchen @ 10PM")
    # Expect Rule 1: 🔴 Ben contradiction @ 10PM (claims Study, seen Kitchen)
    # Expect Rule 2: 🟡 Ben flagged near_weapon_at_scene

    # ── Step 3 ─────────────────────────────────────────────────────────────
    # Player also interviewed Ben about 9PM. He claims Garden (LIE — he was in Library).
    print("\n─" * 60)
    print("STEP 3 | Interview Ben → claims Garden @ 9PM  +  Examine Library @ 9PM")
    kb.append(("Ben", "9PM", "claims",  "Garden"))
    kb.append(("Ben", "9PM", "seen_at", "Library"))   # physical clue
    kb = forward_chain(kb, TEST_MYSTERY)
    print_inferences(kb, "After second lie caught")
    # Expect Rule 4: 🟡 Ben flagged high_priority (lied at 9PM AND 10PM)

    # ── Step 4 ─────────────────────────────────────────────────────────────
    # Player examines Garden @ 10PM — Ana is there (confirmed elsewhere).
    print("\n─" * 60)
    print("STEP 4 | Examine Garden @ 10PM  (Cara confirmed here — not the murder room)")
    kb.append(("Cara", "10PM", "seen_at", "Garden"))
    kb = forward_chain(kb, TEST_MYSTERY)
    print_inferences(kb, "After Cara cleared")
    # Expect Rule 3: 🟢 Cara cleared (seen in Garden ≠ Kitchen during murder time)

    # ── Step 5 ─────────────────────────────────────────────────────────────
    # Innocent suspects confirmed elsewhere at 10PM clear them too.
    print("\n─" * 60)
    print("STEP 5 | Add remaining innocent locations @ 10PM")
    kb.append(("Ana",  "10PM", "seen_at", "Study"))
    kb.append(("Dan",  "10PM", "seen_at", "Hallway"))
    kb.append(("Eve",  "10PM", "seen_at", "Library"))
    kb = forward_chain(kb, TEST_MYSTERY)
    print_inferences(kb, "Final state — all inferences")

    # ── Verdict summary ────────────────────────────────────────────────────
    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║                     VERDICT SUMMARY                     ║")
    print("╠══════════════════════════════════════════════════════════╣")

    derived_types = {"contradiction", "cleared", "suspect"}
    icons = {"contradiction": "🔴", "cleared": "🟢", "suspect": "🟡"}

    per_suspect: dict[str, list] = defaultdict(list)
    for f in kb:
        if f[2] in derived_types:
            per_suspect[f[0]].append(f)

    for s in SUSPECTS:
        facts = per_suspect.get(s, [])
        flags = " ".join(icons.get(f[2], "?") for f in facts) or "  (no flags)"
        print(f"  {s:<6} {flags}")

    print("╚══════════════════════════════════════════════════════════╝")

    # ── Assert correctness ────────────────────────────────────────────────
    print("\n[ Assertions ]")
    assert ("Ben",  "10PM", "contradiction", "lying")          in kb, "FAIL Rule 1 @ 10PM"
    assert ("Ben",  "9PM",  "contradiction", "lying")          in kb, "FAIL Rule 1 @ 9PM"
    assert ("Ben",  "10PM", "suspect", "near_weapon_at_scene") in kb, "FAIL Rule 2"
    assert ("Cara", "10PM", "cleared", "not_at_scene")         in kb, "FAIL Rule 3 Cara"
    assert ("Ana",  "10PM", "cleared", "not_at_scene")         in kb, "FAIL Rule 3 Ana"
    assert ("Dan",  "10PM", "cleared", "not_at_scene")         in kb, "FAIL Rule 3 Dan"
    assert ("Eve",  "10PM", "cleared", "not_at_scene")         in kb, "FAIL Rule 3 Eve"
    assert ("Ben",  "multiple_lies", "suspect", "high_priority") in kb, "FAIL Rule 4"
    print("  All 8 assertions passed ✓")