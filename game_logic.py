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


_C_GOLD    = "#f5c842"
_C_WHITE   = "#f0ece4"
_C_DIM     = "#9e9488"
_C_GREEN   = "#6fcf72"
_C_RED     = "#e05c5c"
_C_ORANGE  = "#f0a030"
_C_BLUE    = "#7ec8e3"
_C_PURPLE  = "#c39bd3"
_C_BORDER  = "#7a6a50"

def _c(text, colour): return f"{{color={colour}}}{text}{{/color}}"
def _b(text):         return f"{{b}}{text}{{/b}}"
def _i(text):         return f"{{i}}{text}{{/i}}"
def _divider():       return _c("─────────────────────────────────", _C_BORDER)


def new_game_state() -> dict:
    return {
        "actions_left": MAX_ACTIONS,
        "player_notes": [],
        "accused":      None,
        "game_over":    False,
        "won":          False,
    }


def _do_interview(suspect, time_slot, mystery, kb):
    if suspect not in mystery["suspects"]:
        valid = ", ".join(mystery["suspects"])
        return kb, (_c("⚠  Invalid suspect ", _C_RED) + _c(f'"{suspect}".', _C_WHITE) + "\n" + _c(f"Valid suspects: {valid}", _C_DIM))

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (_c("⚠  Invalid time slot ", _C_RED) + _c(f'"{time_slot}".', _C_WHITE) + "\n" + _c(f"Valid slots: {valid}", _C_DIM))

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


def _do_examine(location, time_slot, mystery, kb):
    if location not in mystery["locations"]:
        valid = ", ".join(mystery["locations"])
        return kb, (_c("⚠  Invalid location ", _C_RED) + _c(f'"{location}".', _C_WHITE) + "\n" + _c(f"Valid locations: {valid}", _C_DIM))

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (_c("⚠  Invalid time slot ", _C_RED) + _c(f'"{time_slot}".', _C_WHITE) + "\n" + _c(f"Valid slots: {valid}", _C_DIM))

    new_kb        = list(kb)
    findings      = []
    weapon_holder = mystery["weapon_holder"].get(time_slot)
    murder_loc    = mystery["murder_location"]
    murder_time   = mystery["murder_time"]
    weapon_name   = mystery["weapon"]

    for suspect in mystery["suspects"]:
        if mystery["ground_truth"][suspect][time_slot] != location:
            continue
        seen_fact = (suspect, time_slot, "seen_at", location)
        if seen_fact not in new_kb:
            new_kb.append(seen_fact)
        initials = suspect[0] + "."
        findings.append(_c("  👣  ", _C_BLUE) + _c("Footprints found — initials suggest ", _C_WHITE) + _b(_c(initials, _C_BLUE)))
        if weapon_holder == suspect:
            weapon_fact = (suspect, time_slot, "has_weapon", weapon_name)
            if weapon_fact not in new_kb:
                new_kb.append(weapon_fact)
            if location == murder_loc and time_slot == murder_time:
                findings.append(_c("  🔪  ", _C_PURPLE) + _c("A distinctive object was left behind — ", _C_WHITE) + _b(_c("it matches the murder weapon.", _C_PURPLE)))
            else:
                findings.append(_c("  🔍  ", _C_DIM) + _i(_c("An unusual object was spotted nearby. Its significance is unclear.", _C_DIM)))

    new_kb = _run_inference(new_kb, mystery)

    header = (_divider() + "\n" + _b(_c("🔎  EVIDENCE", _C_GOLD)) + "  " + _c(location, _C_WHITE) + "  " + _c(f"@ {time_slot}", _C_DIM) + "\n" + _divider())
    if findings:
        return new_kb, header + "\n" + "\n".join(findings)
    return new_kb, header + "\n" + _i(_c("You search carefully but find nothing of note.", _C_DIM))


def _game_over_reveal(mystery, reason="OUT OF ACTIONS") -> str:
    return (
        _divider() + "\n" +
        _b(_c(f"💀  CASE COLD — {reason}", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c("  The killer was  :  ", _C_DIM) + _b(_c(mystery["murderer"],       _C_RED))    + "\n" +
        _c("  Location        :  ", _C_DIM) + _c(mystery["murder_location"],   _C_WHITE)   + "\n" +
        _c("  Time            :  ", _C_DIM) + _c(mystery["murder_time"],       _C_WHITE)   + "\n" +
        _c("  Weapon          :  ", _C_DIM) + _c(mystery["weapon"],            _C_PURPLE)  + "\n" +
        _divider() + "\n" +
        _i(_c("  The killer walks free.", _C_DIM))
    )


def _do_accuse(accused, mystery, game_state):
    """
    One-strike accusation rule:
      Correct  → win immediately, no action cost.
      Wrong    → INSTANT GAME OVER, full reveal, no second chance.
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

    # ── WRONG GUESS → INSTANT GAME OVER ──────────────────────────────────────
    new_gs["won"]       = False
    new_gs["game_over"] = True
    message = (
        _divider() + "\n" +
        _b(_c("✘  WRONG ACCUSATION — GAME OVER", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c(f"  {accused} is innocent.", _C_WHITE) + "\n" +
        _c("  One wrong accusation ends the investigation.\n", _C_DIM) +
        _c("  You had one shot. You missed.\n\n", _C_DIM) +
        _game_over_reveal(mystery, "WRONG ACCUSATION")
    )
    return new_gs, message


def handle_action(action, subject, time_slot, mystery, knowledge_base, game_state):
    gs = dict(game_state)
    gs["player_notes"] = list(game_state["player_notes"])
    kb = list(knowledge_base)

    if gs["game_over"]:
        return gs, kb, _c("⚠  The investigation is already closed.", _C_DIM)

    action = action.strip().lower()

    if action == "quit":
        gs["game_over"] = True
        gs["won"]       = False
        message = (_divider() + "\n" + _b(_c("🚪  INVESTIGATION ABANDONED", _C_DIM)) + "\n" + _i(_c("  You walk away. The case remains unsolved.", _C_DIM)))
        gs["player_notes"].append(message)
        return gs, kb, message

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
            return gs, kb, (_c(f'⚠  "{accused}" is not a valid suspect.\n', _C_RED) + _c(f"   Valid suspects: {valid}", _C_DIM))
        gs, message = _do_accuse(accused, mystery, gs)
        gs["player_notes"].append(message)
        return gs, kb, message

    if action == "interview":
        if not subject or not time_slot:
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
        if not subject or not time_slot:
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

    return gs, kb, (_c(f'⚠  Unknown action "{action}".\n', _C_RED) + _c("   Valid actions: interview, examine, accuse, quit.", _C_DIM))


def handle_accusation(accused, mystery, game_state):
    gs, message = _do_accuse(accused, mystery, dict(game_state))
    return gs, message
