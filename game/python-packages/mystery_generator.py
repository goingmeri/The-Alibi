# =============================================================================
# mystery_generator.py — MEMBER 1 IMPLEMENTATION
# Implements: generate_mystery(), backtrack(), is_consistent(), has_contradiction()
#
# RenPy note: This is a pure-Python module with no external dependencies.
# Import it from your RenPy game via:
#   python early:
#       import sys, os
#       sys.path.insert(0, os.path.join(renpy.config.gamedir, "python-packages"))
#   Then in a python block: from mystery_generator import generate_mystery
# =============================================================================

import random
from structures import (
    SUSPECTS, LOCATIONS, TIME_SLOTS, WEAPONS,
    TEST_MYSTERY
)

# ---------------------------------------------------------------------------
# INTERNAL HELPERS
# ---------------------------------------------------------------------------

def _make_ground_truth(assignment: dict) -> dict:
    """
    Converts the flat CSP assignment dict
        {(suspect, time_slot): location, ...}
    into the nested ground_truth shape
        {suspect: {time_slot: location, ...}, ...}
    """
    ground_truth = {s: {} for s in SUSPECTS}
    for (suspect, time_slot), location in assignment.items():
        ground_truth[suspect][time_slot] = location
    return ground_truth


def _make_alibis(ground_truth: dict, murderer: str,
                 murder_time: str, rng: random.Random) -> dict:
    """
    Build the alibis dict.  Everyone tells the truth EXCEPT the murderer,
    who lies about their location during murder_time and optionally one
    other random time slot.  This guarantees at least one detectable lie.
    """
    alibis = {}
    for suspect, schedule in ground_truth.items():
        alibis[suspect] = dict(schedule)           # start with truth

    # Murderer must lie at murder_time
    true_loc = ground_truth[murderer][murder_time]
    lie_choices = [l for l in LOCATIONS if l != true_loc]
    alibis[murderer][murder_time] = rng.choice(lie_choices)

    # 50 % chance to add a second lie at a different time (makes it harder)
    other_slots = [t for t in TIME_SLOTS if t != murder_time]
    if other_slots and rng.random() < 0.5:
        extra_time = rng.choice(other_slots)
        true_loc2  = ground_truth[murderer][extra_time]
        lie2       = [l for l in LOCATIONS if l != true_loc2]
        if lie2:
            alibis[murderer][extra_time] = rng.choice(lie2)

    return alibis


def _make_weapon_holder(murderer: str, murder_time: str,
                        rng: random.Random) -> dict:
    """
    Assigns the weapon to suspects across time slots.
    The murderer MUST hold the weapon at murder_time.
    Other slots are assigned randomly.
    """
    weapon_holder = {}
    for t in TIME_SLOTS:
        if t == murder_time:
            weapon_holder[t] = murderer
        else:
            weapon_holder[t] = rng.choice(SUSPECTS)
    return weapon_holder


# ---------------------------------------------------------------------------
# CSP CORE
# ---------------------------------------------------------------------------

def is_consistent(assignment: dict, suspect: str,
                  time_slot: str, location: str) -> bool:
    """
    Returns True if placing *suspect* at *location* during *time_slot*
    does NOT violate any CSP hard constraint.

    Hard constraints
    ----------------
    C1 — No two suspects share the same location at the same time.
    C2 — A suspect cannot be in the same location for ALL time slots
         (they must move at least once over the full 4-hour window).
         Checked only when the suspect's schedule is complete.
    C3 — The assigned location must be a valid entry in LOCATIONS.
    """
    # C3 — valid location
    if location not in LOCATIONS:
        return False

    # C1 — no collision with already-assigned (other_suspect, time_slot) pairs
    for (other_suspect, other_time), other_loc in assignment.items():
        if other_suspect != suspect and other_time == time_slot:
            if other_loc == location:
                return False

    # C2 — suspect must not be in an identical location for every time slot
    #       (only enforce once all slots for this suspect are assigned)
    suspect_slots = {t: l for (s, t), l in assignment.items() if s == suspect}
    suspect_slots[time_slot] = location          # include the candidate
    if len(suspect_slots) == len(TIME_SLOTS):    # full schedule
        if len(set(suspect_slots.values())) == 1:
            return False

    return True


def has_contradiction(assignment: dict) -> bool:
    """
    Returns True if the current (possibly partial) assignment already
    contains an unavoidable conflict that will never lead to a solution.

    Early-exit checks
    -----------------
    D1 — Two different suspects are placed at the same location at the
         same time (should normally be caught by is_consistent, but
         this acts as a safety net when the assignment is built externally).
    D2 — A suspect has the same location for every slot assigned so far
         AND there are no remaining slots that could introduce variety.
         (i.e. all TIME_SLOTS are already assigned and all are identical.)
    """
    # Build a quick index: time_slot → list of locations assigned
    time_index: dict = {}
    suspect_schedules: dict = {}

    for (suspect, time_slot), location in assignment.items():
        # D1
        if time_slot not in time_index:
            time_index[time_slot] = []
        if location in time_index[time_slot]:
            return True                          # collision detected
        time_index[time_slot].append(location)

        # Accumulate per-suspect schedule for D2
        if suspect not in suspect_schedules:
            suspect_schedules[suspect] = {}
        suspect_schedules[suspect][time_slot] = location

    # D2
    for suspect, schedule in suspect_schedules.items():
        if len(schedule) == len(TIME_SLOTS):     # all slots filled
            if len(set(schedule.values())) == 1:
                return True                      # stuck in one room

    return False


def backtrack(assignment: dict, suspects: list,
              locations: list, time_slots: list,
              rng: random.Random) -> dict | None:
    """
    Recursive backtracking CSP solver.

    Variables  : every (suspect, time_slot) pair
    Domain     : LOCATIONS
    Constraints: enforced via is_consistent() at each step

    Returns a complete valid assignment dict {(suspect, time_slot): location}
    or None if no solution exists from the current partial assignment.
    """
    # Base case — all (suspect, time_slot) pairs are assigned
    total_vars = len(suspects) * len(time_slots)
    if len(assignment) == total_vars:
        return assignment

    # Select the next unassigned variable (simple left-to-right order)
    for suspect in suspects:
        for time_slot in time_slots:
            if (suspect, time_slot) not in assignment:
                # Shuffle domain for variety between calls
                domain = list(locations)
                rng.shuffle(domain)

                for location in domain:
                    if is_consistent(assignment, suspect, time_slot, location):
                        assignment[(suspect, time_slot)] = location

                        if not has_contradiction(assignment):
                            result = backtrack(
                                assignment, suspects, locations,
                                time_slots, rng
                            )
                            if result is not None:
                                return result

                        # Undo — backtrack
                        del assignment[(suspect, time_slot)]

                # No value worked → signal failure upward
                return None

    return assignment   # shouldn't reach here, but satisfies linter


# ---------------------------------------------------------------------------
# PUBLIC API — generate_mystery()
# ---------------------------------------------------------------------------

def generate_mystery(seed: int | None = None,
                     max_attempts: int = 20) -> dict:
    """
    Runs the backtracking CSP to produce a valid, randomised mystery dict.

    Parameters
    ----------
    seed         : optional int to make generation deterministic (useful for
                   RenPy save/load replay).
    max_attempts : how many fresh restarts to allow before falling back to
                   TEST_MYSTERY.  Default 20 is more than enough in practice.

    Returns
    -------
    A mystery dict matching the shape defined in structures.py SECTION 2.
    Falls back to TEST_MYSTERY if generation fails (safety net for the team).
    """
    rng = random.Random(seed)

    for attempt in range(max_attempts):
        try:
            # --- Solve the location CSP ---
            assignment = backtrack(
                assignment={},
                suspects=list(SUSPECTS),
                locations=list(LOCATIONS),
                time_slots=list(TIME_SLOTS),
                rng=rng
            )

            if assignment is None:
                # Solver found no solution with this seed — try next attempt
                rng = random.Random(rng.randint(0, 10_000))
                continue

            ground_truth = _make_ground_truth(assignment)

            # --- Pick murder facts ---
            murderer        = rng.choice(SUSPECTS)
            murder_time     = rng.choice(TIME_SLOTS)
            murder_location = ground_truth[murderer][murder_time]
            weapon          = rng.choice(WEAPONS)

            # --- Build alibis and weapon trail ---
            alibis         = _make_alibis(ground_truth, murderer,
                                          murder_time, rng)
            weapon_holder  = _make_weapon_holder(murderer, murder_time, rng)

            mystery = {
                "suspects":        list(SUSPECTS),
                "locations":       list(LOCATIONS),
                "time_slots":      list(TIME_SLOTS),
                "weapons":         list(WEAPONS),
                "ground_truth":    ground_truth,
                "alibis":          alibis,
                "murderer":        murderer,
                "murder_time":     murder_time,
                "murder_location": murder_location,
                "weapon":          weapon,
                "weapon_holder":   weapon_holder,
            }

            # Quick sanity check before returning
            _validate_mystery(mystery)
            return mystery

        except Exception as exc:
            # Log the error without crashing the game (RenPy-safe print)
            print(f"[mystery_generator] Attempt {attempt + 1} failed: {exc}")
            rng = random.Random(rng.randint(0, 10_000))

    # ------------------------------------------------------------------ #
    # SAFETY NET — if all attempts fail, return the hardcoded TEST_MYSTERY #
    # so the rest of the team is never blocked.                            #
    # ------------------------------------------------------------------ #
    print("[mystery_generator] WARNING: CSP failed after "
          f"{max_attempts} attempts — falling back to TEST_MYSTERY.")
    return dict(TEST_MYSTERY)


# ---------------------------------------------------------------------------
# INTERNAL VALIDATOR
# ---------------------------------------------------------------------------

def _validate_mystery(mystery: dict) -> None:
    """
    Raises ValueError if the generated mystery breaks any hard rule.
    Called before returning from generate_mystery() so bad outputs never
    reach the rest of the team's code.
    """
    gt  = mystery["ground_truth"]
    wh  = mystery["weapon_holder"]
    mur = mystery["murderer"]
    mt  = mystery["murder_time"]
    ml  = mystery["murder_location"]

    # Every suspect has exactly one location per time slot
    for suspect in SUSPECTS:
        if set(gt[suspect].keys()) != set(TIME_SLOTS):
            raise ValueError(f"{suspect} is missing time slots in ground_truth")

    # No two suspects share a location at the same time
    for t in TIME_SLOTS:
        locs = [gt[s][t] for s in SUSPECTS]
        if len(locs) != len(set(locs)):
            raise ValueError(f"Collision in ground_truth at {t}: {locs}")

    # Murder location matches the murderer's ground truth at murder_time
    if gt[mur][mt] != ml:
        raise ValueError(
            f"murder_location {ml!r} doesn't match "
            f"ground_truth[{mur!r}][{mt!r}] = {gt[mur][mt]!r}"
        )

    # Murderer holds weapon at murder_time
    if wh[mt] != mur:
        raise ValueError(
            f"weapon_holder at {mt} is {wh[mt]!r}, expected murderer {mur!r}"
        )

    # Murderer lies about their location at murder_time in the alibis
    alibis = mystery["alibis"]
    if alibis[mur][mt] == ml:
        raise ValueError(
            f"Murderer {mur!r} tells the truth at murder_time {mt!r} — "
            "alibi must differ from ground_truth at that slot"
        )


# ---------------------------------------------------------------------------
# QUICK SELF-TEST (run with: python mystery_generator.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    print("=== Generating mystery (random seed) ===")
    m = generate_mystery()
    print(json.dumps(m, indent=2))

    print("\n=== Generating mystery (fixed seed=42) ===")
    m2 = generate_mystery(seed=42)
    print(f"Murderer : {m2['murderer']}")
    print(f"Time     : {m2['murder_time']}")
    print(f"Location : {m2['murder_location']}")
    print(f"Weapon   : {m2['weapon']}")

    print("\n=== Generating mystery (fixed seed=42 again — should match) ===")
    m3 = generate_mystery(seed=42)
    assert m2["murderer"]        == m3["murderer"],        "Seed not deterministic!"
    assert m2["murder_time"]     == m3["murder_time"],     "Seed not deterministic!"
    assert m2["murder_location"] == m3["murder_location"], "Seed not deterministic!"
    print("Determinism check passed ✓")

    print("\n=== All self-tests passed ===")
