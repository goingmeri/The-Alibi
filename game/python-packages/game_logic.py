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


_C_GOLD    = "#f5c842"   # headings, labels
_C_WHITE   = "#f0ece4"   # body text
_C_DIM     = "#9e9488"   # secondary / already-known info
_C_GREEN   = "#6fcf72"   # win / correct
_C_RED     = "#e05c5c"   # wrong / danger
_C_ORANGE  = "#f0a030"   # warning / hint
_C_BLUE    = "#7ec8e3"   # examine clues
_C_PURPLE  = "#c39bd3"   # weapon clues
_C_BORDER  = "#7a6a50"   # divider lines

def _c(text: str, colour: str) -> str:
    return f"{{color={colour}}}{text}{{/color}}"

def _b(text: str) -> str:
    return f"{{b}}{text}{{/b}}"

def _i(text: str) -> str:
    return f"{{i}}{text}{{/i}}"

def _divider() -> str:
    return _c("─────────────────────────────────", _C_BORDER)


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
        return kb, (
            _c("⚠  Invalid suspect ", _C_RED) +
            _c(f'"{suspect}".', _C_WHITE) + "\n" +
            _c(f"Valid suspects: {valid}", _C_DIM)
        )

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (
            _c("⚠  Invalid time slot ", _C_RED) +
            _c(f'"{time_slot}".', _C_WHITE) + "\n" +
            _c(f"Valid slots: {valid}", _C_DIM)
        )

    claimed_location = mystery["alibis"][suspect][time_slot]
    new_kb = list(kb)
    fact   = (suspect, time_slot, "claims", claimed_location)

    if fact in new_kb:
        return new_kb, (
            _divider() + "\n" +
            _b(_c("🗒  INTERVIEW RECORD", _C_DIM)) + "\n" +
            _c(f"You already spoke to {suspect} about {time_slot}.", _C_DIM) + "\n" +
            _i(_c(f'They said: "I was in the {claimed_location}."', _C_DIM))
        )

    new_kb.append(fact)
    new_kb = _run_inference(new_kb, mystery)

    return new_kb, (
        _divider() + "\n" +
        _b(_c("🎙  INTERVIEW", _C_GOLD)) + "  " +
        _c(suspect, _C_WHITE) + "  " +
        _c(f"@ {time_slot}", _C_DIM) + "\n" +
        _divider() + "\n" +
        _i(_c(f'"{suspect} says: I was in the {claimed_location} at {time_slot}."', _C_WHITE))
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
    Adds seen_at and has_weapon facts to the KB silently; the message
    uses indirect language so suspects are not named and the weapon
    is not directly revealed.
    """
    if location not in mystery["locations"]:
        valid = ", ".join(mystery["locations"])
        return kb, (
            _c("⚠  Invalid location ", _C_RED) +
            _c(f'"{location}".', _C_WHITE) + "\n" +
            _c(f"Valid locations: {valid}", _C_DIM)
        )

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (
            _c("⚠  Invalid time slot ", _C_RED) +
            _c(f'"{time_slot}".', _C_WHITE) + "\n" +
            _c(f"Valid slots: {valid}", _C_DIM)
        )

    new_kb          = list(kb)
    findings        = []
    weapon_holder   = mystery["weapon_holder"].get(time_slot)
    murder_location = mystery["murder_location"]
    murder_time     = mystery["murder_time"]
    weapon_name     = mystery["weapon"]

    for suspect in mystery["suspects"]:
        if mystery["ground_truth"][suspect][time_slot] != location:
            continue

        seen_fact = (suspect, time_slot, "seen_at", location)
        if seen_fact not in new_kb:
            new_kb.append(seen_fact)

        initials = suspect[0] + "."
        findings.append(
            _c("  👣  ", _C_BLUE) +
            _c(f"Footprints found — initials suggest ", _C_WHITE) +
            _b(_c(initials, _C_BLUE))
        )

        if weapon_holder == suspect:
            weapon_fact = (suspect, time_slot, "has_weapon", weapon_name)
            if weapon_fact not in new_kb:
                new_kb.append(weapon_fact)

            if location == murder_location and time_slot == murder_time:
                findings.append(
                    _c("  🔪  ", _C_PURPLE) +
                    _c("A distinctive object was left behind — ", _C_WHITE) +
                    _b(_c("it matches the murder weapon.", _C_PURPLE))
                )
            else:
                findings.append(
                    _c("  🔍  ", _C_DIM) +
                    _i(_c("An unusual object was spotted nearby. Its significance is unclear.", _C_DIM))
                )

    new_kb = _run_inference(new_kb, mystery)

    if findings:
        header = (
            _divider() + "\n" +
            _b(_c("🔎  EVIDENCE", _C_GOLD)) + "  " +
            _c(location, _C_WHITE) + "  " +
            _c(f"@ {time_slot}", _C_DIM) + "\n" +
            _divider()
        )
        return new_kb, header + "\n" + "\n".join(findings)

    return new_kb, (
        _divider() + "\n" +
        _b(_c("🔎  EVIDENCE", _C_GOLD)) + "  " +
        _c(location, _C_WHITE) + "  " +
        _c(f"@ {time_slot}", _C_DIM) + "\n" +
        _divider() + "\n" +
        _i(_c("You search carefully but find nothing of note.", _C_DIM))
    )


def _hint_for_wrong_accusation(accused: str, mystery: dict, actions_left: int) -> str:
    """
    Return a styled hint that nudges the player without revealing the answer.
    Hint escalates based on how far off the accused is from the murderer.
    """
    murder_time     = mystery["murder_time"]
    murder_location = mystery["murder_location"]
    accused_location = mystery["ground_truth"][accused][murder_time]

    header = (
        _divider() + "\n" +
        _b(_c("⚖  WRONG ACCUSATION", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c(f"  {accused} is innocent.", _C_WHITE) + "\n"
    )

    if accused_location != murder_location:
        hint_body = (
            _c("  💡  ", _C_ORANGE) +
            _c("Think carefully — was this person even near the scene\n", _C_WHITE) +
            _c("      at the time of the murder?\n", _C_WHITE) +
            _c("      Cross-reference your interviews with physical evidence.", _C_DIM)
        )
    else:
        hint_body = (
            _c("  💡  ", _C_ORANGE) +
            _c("Someone at the scene that night gave a statement\n", _C_WHITE) +
            _c("      that doesn't add up.\n", _C_WHITE) +
            _c("      Look for a suspect whose alibi contradicts the evidence.", _C_DIM)
        )

    footer = (
        "\n" + _divider() + "\n" +
        _c("  Actions remaining: ", _C_DIM) +
        _b(_c(str(actions_left), _C_ORANGE))
    )

    return header + hint_body + footer


def _game_over_reveal(mystery: dict) -> str:
    """Return the styled full case reveal shown only when actions are exhausted."""
    return (
        _divider() + "\n" +
        _b(_c("💀  CASE COLD — OUT OF ACTIONS", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c("  The killer was  :  ", _C_DIM) + _b(_c(mystery["murderer"],        _C_RED))    + "\n" +
        _c("  Location        :  ", _C_DIM) + _c(mystery["murder_location"],    _C_WHITE)   + "\n" +
        _c("  Time            :  ", _C_DIM) + _c(mystery["murder_time"],        _C_WHITE)   + "\n" +
        _c("  Weapon          :  ", _C_DIM) + _c(mystery["weapon"],             _C_PURPLE)  + "\n" +
        _divider() + "\n" +
        _i(_c("  The killer walks free.", _C_DIM))
    )


def _do_accuse(
    accused:    str,
    mystery:    dict,
    game_state: dict,
) -> tuple[dict, str]:
    """
    Resolve a formal accusation.

    Correct guess : win immediately, 0 action cost, full reveal.
    Wrong guess   : costs 1 action, gives a hint, game continues.
                    If that action brings actions_left to 0,
                    trigger game over with full reveal.
    """
    new_gs = dict(game_state)
    new_gs["accused"] = accused

    if accused == mystery["murderer"]:
        new_gs["won"]       = True
        new_gs["game_over"] = True
        message = (
            _divider() + "\n" +
            _b(_c("✔  CASE CLOSED — CORRECT!", _C_GREEN)) + "\n" +
            _divider() + "\n" +
            _c("  Murderer  :  ", _C_DIM) + _b(_c(mystery["murderer"],       _C_GREEN))  + "\n" +
            _c("  Location  :  ", _C_DIM) + _c(mystery["murder_location"],   _C_WHITE)   + "\n" +
            _c("  Time      :  ", _C_DIM) + _c(mystery["murder_time"],       _C_WHITE)   + "\n" +
            _c("  Weapon    :  ", _C_DIM) + _c(mystery["weapon"],            _C_PURPLE)  + "\n" +
            _divider() + "\n" +
            _b(_c("  Well done, Detective.", _C_GOLD))
        )
        return new_gs, message

    # Wrong guess — costs 1 action.
    new_gs["actions_left"] -= 1
    hint = _hint_for_wrong_accusation(accused, mystery, new_gs["actions_left"])

    if new_gs["actions_left"] <= 0:
        new_gs["game_over"] = True
        new_gs["won"]       = False
        message = hint + "\n\n" + _game_over_reveal(mystery)
    else:
        message = hint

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
        return gs, kb, _c("⚠  The investigation is already closed.", _C_DIM)

    action = action.strip().lower()

    if action == "quit":
        gs["game_over"] = True
        gs["won"]       = False
        message = (
            _divider() + "\n" +
            _b(_c("🚪  INVESTIGATION ABANDONED", _C_DIM)) + "\n" +
            _i(_c("  You walk away. The case remains unsolved.", _C_DIM))
        )
        gs["player_notes"].append(message)
        return gs, kb, message

    # Guard: no actions left — trigger game over with reveal.
    if gs["actions_left"] <= 0:
        gs["game_over"] = True
        gs["won"]       = False
        message = _game_over_reveal(mystery)
        gs["player_notes"].append(message)
        return gs, kb, message

    if action == "accuse":
        if not subject or not subject.strip():
            return gs, kb, _c("⚠  You must name a suspect to accuse.", _C_RED)
        accused = subject.strip()
        if accused not in mystery["suspects"]:
            valid = ", ".join(mystery["suspects"])
            return gs, kb, (
                _c(f'⚠  "{accused}" is not a valid suspect.\n', _C_RED) +
                _c(f"   Valid suspects: {valid}", _C_DIM)
            )
        gs, message = _do_accuse(accused, mystery, gs)
        gs["player_notes"].append(message)
        return gs, kb, message

    if action == "interview":
        if not subject or not subject.strip():
            return gs, kb, _c("⚠  Usage: interview <suspect> <time_slot>", _C_RED)
        if not time_slot or not str(time_slot).strip():
            return gs, kb, _c("⚠  Usage: interview <suspect> <time_slot>", _C_RED)

        kb, message = _do_interview(subject.strip(), str(time_slot).strip(), mystery, kb)

        if not message.startswith("{color=#e05c5c}"):
            gs["actions_left"] -= 1
            gs["player_notes"].append(message)

        if gs["actions_left"] <= 0:
            gs["game_over"] = True
            gs["won"]       = False
            message += "\n\n" + _game_over_reveal(mystery)

        return gs, kb, message

    if action == "examine":
        if not subject or not subject.strip():
            return gs, kb, _c("⚠  Usage: examine <location> <time_slot>", _C_RED)
        if not time_slot or not str(time_slot).strip():
            return gs, kb, _c("⚠  Usage: examine <location> <time_slot>", _C_RED)

        kb, message = _do_examine(subject.strip(), str(time_slot).strip(), mystery, kb)

        if not message.startswith("{color=#e05c5c}"):
            gs["actions_left"] -= 1
            gs["player_notes"].append(message)

        if gs["actions_left"] <= 0:
            gs["game_over"] = True
            gs["won"]       = False
            message += "\n\n" + _game_over_reveal(mystery)

        return gs, kb, message

    return gs, kb, (
        _c(f'⚠  Unknown action "{action}".\n', _C_RED) +
        _c("   Valid actions: interview, examine, accuse, quit.", _C_DIM)
    )


def handle_accusation(
    accused:    str,
    mystery:    dict,
    game_state: dict,
) -> tuple[dict, str]:
    """Public wrapper for handle_action compatibility with structures.py."""
    gs, message = _do_accuse(accused, mystery, dict(game_state))
    return gs, message