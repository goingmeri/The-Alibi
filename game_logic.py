from __future__ import annotations
from structures import MAX_ACTIONS

# Falls back to a no-op if inference.py is not yet available.
try:
    from inference import forward_chain as _forward_chain
    def _run_inference(kb: list, mystery: dict) -> list:
        return _forward_chain(kb, mystery)
except ImportError:
    def _run_inference(kb: list, mystery: dict) -> list:
        return list(kb)


def new_game_state() -> dict:
    """Return an initialised game-state dict for a new session."""
    return {
        "actions_left": MAX_ACTIONS,
        "player_notes": [],
        "accused":      None,
        "game_over":    False,
        "won":          False,
    }


def _do_interview(
    suspect:   str,
    time_slot: str,
    mystery:   dict,
    kb:        list,
) -> tuple[list, str]:
    """
    Record what a suspect claims their location was at the given time slot.
    Reads from mystery["alibis"], which may be a lie for the murderer.
    """
    if suspect not in mystery["suspects"]:
        valid = ", ".join(mystery["suspects"])
        return kb, f'[Interview] Unknown suspect "{suspect}". Valid suspects: {valid}.'

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, f'[Interview] Unknown time slot "{time_slot}". Valid slots: {valid}.'

    claimed_location = mystery["alibis"][suspect][time_slot]
    new_kb = list(kb)
    fact = (suspect, time_slot, "claims", claimed_location)

    if fact in new_kb:
        return new_kb, (
            f'[Interview] You already spoke to {suspect} about {time_slot}.\n'
            f'  They said: "I was in the {claimed_location}."'
        )

    new_kb.append(fact)
    new_kb = _run_inference(new_kb, mystery)

    return new_kb, (
        f'[Interview] {suspect} says:\n'
        f'  "I was in the {claimed_location} at {time_slot}."'
    )


def _do_examine(
    location:  str,
    time_slot: str,
    mystery:   dict,
    kb:        list,
) -> tuple[list, str]:
    """
    Reveal subtle physical clues at a location for a given time slot.
    Reads from mystery["ground_truth"], which is always factual.
    Adds seen_at and has_weapon facts to the KB, but the message shown
    to the player uses indirect language so suspects are not named outright
    and the weapon is not directly revealed.
    """
    if location not in mystery["locations"]:
        valid = ", ".join(mystery["locations"])
        return kb, f'[Examine] Unknown location "{location}". Valid locations: {valid}.'

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, f'[Examine] Unknown time slot "{time_slot}". Valid slots: {valid}.'

    new_kb = list(kb)
    findings = []
    weapon_holder = mystery["weapon_holder"].get(time_slot)
    murder_location = mystery["murder_location"]
    murder_time     = mystery["murder_time"]
    weapon_name     = mystery["weapon"]

    for suspect in mystery["suspects"]:
        if mystery["ground_truth"][suspect][time_slot] != location:
            continue

        # Add the objective fact to the KB silently.
        seen_fact = (suspect, time_slot, "seen_at", location)
        if seen_fact not in new_kb:
            new_kb.append(seen_fact)

        # Build a subtle clue line — no name, no direct weapon reveal.
        initials = suspect[0] + "."
        findings.append(f"  • Footprints matching someone with initials {initials} were found here.")

        # Weapon clue: only add KB fact + vague hint, never name the weapon.
        if weapon_holder == suspect:
            weapon_fact = (suspect, time_slot, "has_weapon", weapon_name)
            if weapon_fact not in new_kb:
                new_kb.append(weapon_fact)

            # Hint strength depends on proximity to the crime.
            if location == murder_location and time_slot == murder_time:
                findings.append(
                    f"  • A distinctive object was left behind — "
                    f"it matches the description of the murder weapon."
                )
            else:
                findings.append(
                    f"  • An unusual object was spotted nearby. "
                    f"Its connection to the case is unclear."
                )

    new_kb = _run_inference(new_kb, mystery)

    if findings:
        return new_kb, (
            f"[Examine] Evidence from the {location} at {time_slot}:\n"
            + "\n".join(findings)
        )

    return new_kb, (
        f"[Examine] {location} at {time_slot}: "
        f"You search carefully but find nothing of note."
    )


def _do_accuse(
    accused:    str,
    mystery:    dict,
    game_state: dict,
) -> tuple[dict, str]:
    """
    Resolve a formal accusation. Always sets game_over to True.
    Accusation does not cost an action point.
    """
    new_gs = dict(game_state)
    new_gs["accused"]   = accused
    new_gs["game_over"] = True

    if accused == mystery["murderer"]:
        new_gs["won"] = True
        message = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  CASE CLOSED — Correct!\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  Murderer : {mystery['murderer']}\n"
            f"  Location : {mystery['murder_location']}\n"
            f"  Time     : {mystery['murder_time']}\n"
            f"  Weapon   : {mystery['weapon']}\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "  Well done, Detective."
        )
    else:
        new_gs["won"] = False
        message = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  WRONG — {accused} is innocent.\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  The real murderer was {mystery['murderer']}.\n"
            "  The case is closed. You failed."
        )

    return new_gs, message


def handle_action(
    action:         str,
    subject:        str,
    time_slot:      str | None,
    mystery:        dict,
    knowledge_base: list,
    game_state:     dict,
) -> tuple[dict, list, str]:
    """
    Route a player action to the correct handler and update game state.

    Parameters
    ----------
    action         : "interview" | "examine" | "accuse" | "quit"
    subject        : suspect name (interview/accuse) or location name (examine)
    time_slot      : one of TIME_SLOTS, or None for accuse/quit
    mystery        : active mystery dict (treated as read-only)
    knowledge_base : current list of fact tuples
    game_state     : current game-state dict

    Returns
    -------
    (updated_game_state, updated_knowledge_base, message_to_display)
    """
    gs = dict(game_state)
    gs["player_notes"] = list(game_state["player_notes"])
    kb = list(knowledge_base)

    if gs["game_over"]:
        return gs, kb, "[!] The investigation is already closed."

    action = action.strip().lower()

    if action == "quit":
        gs["game_over"] = True
        gs["won"]       = False
        message = "[Quit] You have abandoned the investigation. Case unsolved."
        gs["player_notes"].append(message)
        return gs, kb, message

    if action == "accuse":
        if not subject or not subject.strip():
            return gs, kb, "[Accuse] You must name a suspect to accuse."
        accused = subject.strip()
        if accused not in mystery["suspects"]:
            valid = ", ".join(mystery["suspects"])
            return gs, kb, f'[Accuse] "{accused}" is not a valid suspect. Valid suspects: {valid}.'
        gs, message = _do_accuse(accused, mystery, gs)
        gs["player_notes"].append(message)
        return gs, kb, message

    # Actions beyond this point consume an action point.
    if gs["actions_left"] <= 0:
        gs["game_over"] = True
        gs["won"]       = False
        message = "[!] No investigation actions remaining. The killer escapes."
        gs["player_notes"].append(message)
        return gs, kb, message

    if action == "interview":
        if not subject or not subject.strip():
            return gs, kb, "[Interview] Usage: interview <suspect> <time_slot>"
        if not time_slot or not str(time_slot).strip():
            return gs, kb, "[Interview] Usage: interview <suspect> <time_slot>"

        kb, message = _do_interview(subject.strip(), str(time_slot).strip(), mystery, kb)

        if not message.startswith("[Interview] Unknown"):
            gs["actions_left"] -= 1
            gs["player_notes"].append(message)

        if gs["actions_left"] <= 0:
            gs["game_over"] = True
            gs["won"]       = False
            message += "\n[!] You've used your last investigation action!"

        return gs, kb, message

    if action == "examine":
        if not subject or not subject.strip():
            return gs, kb, "[Examine] Usage: examine <location> <time_slot>"
        if not time_slot or not str(time_slot).strip():
            return gs, kb, "[Examine] Usage: examine <location> <time_slot>"

        kb, message = _do_examine(subject.strip(), str(time_slot).strip(), mystery, kb)

        if not message.startswith("[Examine] Unknown"):
            gs["actions_left"] -= 1
            gs["player_notes"].append(message)

        if gs["actions_left"] <= 0:
            gs["game_over"] = True
            gs["won"]       = False
            message += "\n[!] You've used your last investigation action!"

        return gs, kb, message

    return gs, kb, f'[!] Unknown action "{action}". Valid actions: interview, examine, accuse, quit.'


def handle_accusation(
    accused:    str,
    mystery:    dict,
    game_state: dict,
) -> tuple[dict, str]:
    """Public wrapper for handle_action compatibility with structures.py."""
    return _do_accuse(accused, mystery, dict(game_state))