
from __future__ import annotations
import random
from structures import MAX_ACTIONS

try:
    from inference import forward_chain as _forward_chain
    def _run_inference(kb: list, mystery: dict) -> list:
        return _forward_chain(kb, mystery)
except ImportError:
    def _run_inference(kb: list, mystery: dict) -> list:
        return list(kb)


# ── Colour palette ────────────────────────────────────────────────────────────
_C_GOLD   = "#f5c842"
_C_WHITE  = "#f0ece4"
_C_DIM    = "#9e9488"
_C_GREEN  = "#6fcf72"
_C_RED    = "#e05c5c"
_C_ORANGE = "#f0a030"
_C_BLUE   = "#7ec8e3"
_C_PURPLE = "#c39bd3"
_C_BORDER = "#7a6a50"
_C_PINK   = "#e8a0b0"

def _c(text, colour): return f"{{color={colour}}}{text}{{/color}}"
def _b(text):         return f"{{b}}{text}{{/b}}"
def _i(text):         return f"{{i}}{text}{{/i}}"
def _divider():       return _c("─────────────────────────────────", _C_BORDER)


# ── Atmospheric examine clue variants ────────────────────────────────────────
# Each list entry is a subtle clue that someone was present.
# No names, no initials — purely atmospheric.
_FOOTPRINT_CLUES = [
    "The dust near the entrance bears the faint impression of shoes — someone passed through here.",
    "A chair sits slightly off-angle, as though someone rose from it in haste.",
    "The air carries the lingering trace of a familiar perfume — someone was here recently.",
    "A half-finished glass sits on the side table, still faintly warm to the touch.",
    "Fresh scuff marks on the floor suggest someone stood here for some time.",
    "The curtains are slightly parted — someone may have been watching from this spot.",
    "A small personal item was left behind, though its owner remains unknown.",
    "The rug shows signs of recent disturbance, as if someone paced this room.",
]

_WEAPON_NEARBY_CLUES = [
    "Something was set down here and picked back up — a faint outline marks the surface.",
    "A cloth stained with an unidentified substance lies discarded in the corner.",
    "The drawer was left slightly open, its contents disturbed by unknown hands.",
    "A carrying case of some kind was spotted here earlier — now gone.",
]

_WEAPON_CRIME_SCENE_CLUES = [
    "An object matching the description of the murder weapon was found abandoned here.",
    "Physical evidence confirms the murder weapon was present in this room at this hour.",
    "Traces left behind are consistent with the weapon used in the killing.",
]

def _pick(clue_list: list, seed_str: str) -> str:
    """Deterministically pick a clue variant based on location+time so it's
    consistent if the player re-examines the same spot."""
    idx = hash(seed_str) % len(clue_list)
    return clue_list[idx]


# ── Notebook builder ──────────────────────────────────────────────────────────

def build_notebook(kb: list, mystery: dict) -> str:
    """
    Build a clean, structured Detective's Notebook summary from the
    current knowledge base.  Called by the UI layer to populate the
    notebook panel.  Returns a single formatted string.
    """
    if not kb:
        return (
            _i(_c("Your notebook is empty.\nStart interviewing suspects and examining locations.", _C_DIM))
        )

    lines = []

    # ── Section: Suspect statements ──────────────────────────────────────
    claims = [(s, t, v) for (s, t, ft, v) in kb if ft == "claims"]
    if claims:
        lines.append(_b(_c("📋  SUSPECT STATEMENTS", _C_GOLD)))
        for s, t, loc in sorted(claims, key=lambda x: (x[0], x[1])):
            lines.append(
                _c(f"  {s}", _C_WHITE) +
                _c(f" @ {t}", _C_DIM) +
                _c(f"  →  claimed ", _C_DIM) +
                _c(loc, _C_BLUE)
            )

    # ── Section: Physical evidence ────────────────────────────────────────
    seen = [(s, t, v) for (s, t, ft, v) in kb if ft == "seen_at"]
    if seen:
        if lines: lines.append("")
        lines.append(_b(_c("🔎  PHYSICAL EVIDENCE", _C_GOLD)))
        for s, t, loc in sorted(seen, key=lambda x: (x[1], x[0])):
            lines.append(
                _c(f"  Evidence @ {t}", _C_DIM) +
                _c(f"  →  presence confirmed in ", _C_DIM) +
                _c(loc, _C_BLUE)
            )

    # ── Section: Weapon trail ─────────────────────────────────────────────
    weapons = [(s, t, v) for (s, t, ft, v) in kb if ft == "has_weapon"]
    if weapons:
        if lines: lines.append("")
        lines.append(_b(_c("🔪  WEAPON TRAIL", _C_GOLD)))
        for s, t, wname in sorted(weapons, key=lambda x: x[1]):
            lines.append(
                _c(f"  {wname}", _C_PURPLE) +
                _c(f" spotted @ {t}", _C_DIM) +
                _c(f"  —  bearer unconfirmed", _C_DIM)
            )

    # ── Section: Deductions (from inference engine) ───────────────────────
    contradictions = [(s, t) for (s, t, ft, v) in kb if ft == "contradiction" and v == "lying"]
    cleared        = [(s, t) for (s, t, ft, v) in kb if ft == "cleared"]
    flagged        = [(s, t, v) for (s, t, ft, v) in kb if ft == "suspect"]

    if contradictions or cleared or flagged:
        if lines: lines.append("")
        lines.append(_b(_c("🧠  DEDUCTIONS", _C_GOLD)))

        for s, t in sorted(contradictions):
            lines.append(
                _c(f"  ⚠  ", _C_RED) +
                _b(_c(s, _C_RED)) +
                _c(f"'s account of {t} ", _C_DIM) +
                _b(_c("contradicts the evidence.", _C_RED))
            )

        for s, t in sorted(cleared):
            lines.append(
                _c(f"  ✓  ", _C_GREEN) +
                _c(s, _C_WHITE) +
                _c(f" was not at the murder scene during {t}. ", _C_DIM) +
                _c("Cleared.", _C_GREEN)
            )

        for s, t, v in sorted(flagged):
            if v == "high_priority":
                lines.append(
                    _c(f"  🔴  ", _C_ORANGE) +
                    _b(_c(s, _C_ORANGE)) +
                    _c(" has been caught in ", _C_DIM) +
                    _b(_c("multiple lies.", _C_ORANGE)) +
                    _c(" High priority suspect.", _C_DIM)
                )
            elif v == "near_weapon_at_scene":
                lines.append(
                    _c(f"  🟡  ", _C_ORANGE) +
                    _b(_c(s, _C_ORANGE)) +
                    _c(" was near the weapon at the crime scene.", _C_DIM)
                )

    return "\n".join(lines)


# ── State initialiser ─────────────────────────────────────────────────────────

def new_game_state() -> dict:
    """Return an initialised game-state dict for a new session."""
    return {
        "actions_left": MAX_ACTIONS,
        "player_notes": [],   # raw message log (shown in message panel)
        "notebook":     [],   # structured KB entries (shown in notebook panel)
        "accused":      None,
        "game_over":    False,
        "won":          False,
    }


# ── Private action handlers ───────────────────────────────────────────────────

def _do_interview(suspect, time_slot, mystery, kb):
    """
    Record what a suspect claims their location was at the given time slot.
    Reads from mystery["alibis"] — may be a lie for the murderer.
    """
    if suspect not in mystery["suspects"]:
        valid = ", ".join(mystery["suspects"])
        return kb, (
            _c("⚠  Invalid suspect ", _C_RED) +
            _c(f'"{suspect}". ', _C_WHITE) +
            _c(f"Valid suspects: {valid}", _C_DIM)
        )

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (
            _c("⚠  Invalid time slot ", _C_RED) +
            _c(f'"{time_slot}". ', _C_WHITE) +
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
            _i(_c(f'They repeated: "I was in the {claimed_location}."', _C_DIM))
        )

    new_kb.append(fact)
    new_kb = _run_inference(new_kb, mystery)

    # Check if inference flagged this statement as a contradiction already
    is_contradiction = any(
        s == suspect and t == time_slot and ft == "contradiction"
        for (s, t, ft, v) in new_kb
    )

    body = _i(_c(f'"{suspect} says: I was in the {claimed_location} at {time_slot}."', _C_WHITE))
    if is_contradiction:
        body += "\n" + _c("  ⚠  ", _C_RED) + _i(_c("This statement conflicts with existing evidence.", _C_RED))

    return new_kb, (
        _divider() + "\n" +
        _b(_c("🎙  INTERVIEW", _C_GOLD)) + "  " +
        _c(suspect, _C_WHITE) + "  " +
        _c(f"@ {time_slot}", _C_DIM) + "\n" +
        _divider() + "\n" +
        body
    )


def _do_examine(location, time_slot, mystery, kb):
    """
    Reveal subtle atmospheric clues at a location for a given time slot.
    Reads from mystery["ground_truth"] — always factual.
    Adds seen_at and has_weapon facts to the KB silently.
    Messages are indirect — no names, no initials.
    """
    if location not in mystery["locations"]:
        valid = ", ".join(mystery["locations"])
        return kb, (
            _c("⚠  Invalid location ", _C_RED) +
            _c(f'"{location}". ', _C_WHITE) +
            _c(f"Valid locations: {valid}", _C_DIM)
        )

    if time_slot not in mystery["time_slots"]:
        valid = ", ".join(mystery["time_slots"])
        return kb, (
            _c("⚠  Invalid time slot ", _C_RED) +
            _c(f'"{time_slot}". ', _C_WHITE) +
            _c(f"Valid slots: {valid}", _C_DIM)
        )

    new_kb        = list(kb)
    findings      = []
    weapon_holder = mystery["weapon_holder"].get(time_slot)
    murder_loc    = mystery["murder_location"]
    murder_time   = mystery["murder_time"]
    weapon_name   = mystery["weapon"]
    seed_key      = f"{location}{time_slot}"

    # Track how many people were here to vary the clue slightly
    people_here = [
        s for s in mystery["suspects"]
        if mystery["ground_truth"][s][time_slot] == location
    ]

    for suspect in mystery["suspects"]:
        if mystery["ground_truth"][suspect][time_slot] != location:
            continue

        seen_fact = (suspect, time_slot, "seen_at", location)
        if seen_fact not in new_kb:
            new_kb.append(seen_fact)

        # Pick an atmospheric footprint clue — no names, no initials
        clue_text = _pick(_FOOTPRINT_CLUES, seed_key + suspect)
        findings.append(
            _c("  👣  ", _C_BLUE) +
            _i(_c(clue_text, _C_WHITE))
        )

        # If multiple people were here, add a subtle "more than one" note
        if len(people_here) > 1 and suspect == people_here[-1]:
            findings.append(
                _c("  👁  ", _C_DIM) +
                _i(_c("The evidence suggests more than one person passed through here.", _C_DIM))
            )

        # Weapon clue
        if weapon_holder == suspect:
            weapon_fact = (suspect, time_slot, "has_weapon", weapon_name)
            if weapon_fact not in new_kb:
                new_kb.append(weapon_fact)

            if location == murder_loc and time_slot == murder_time:
                clue = _pick(_WEAPON_CRIME_SCENE_CLUES, seed_key)
                findings.append(
                    _c("  🔪  ", _C_PURPLE) +
                    _b(_c(clue, _C_PURPLE))
                )
            else:
                clue = _pick(_WEAPON_NEARBY_CLUES, seed_key)
                findings.append(
                    _c("  🔍  ", _C_DIM) +
                    _i(_c(clue, _C_DIM))
                )

    new_kb = _run_inference(new_kb, mystery)

    # Check if new inference produced any contradictions for people here
    new_contradictions = [
        s for s in people_here
        if any(fs == s and ft == "contradiction" for (fs, t, ft, v) in new_kb
               if t == time_slot)
    ]
    if new_contradictions:
        findings.append(
            _c("  ⚠  ", _C_RED) +
            _i(_c("This evidence contradicts a statement you recorded earlier.", _C_RED))
        )

    header = (
        _divider() + "\n" +
        _b(_c("🔎  EVIDENCE", _C_GOLD)) + "  " +
        _c(location, _C_WHITE) + "  " +
        _c(f"@ {time_slot}", _C_DIM) + "\n" +
        _divider()
    )

    if findings:
        return new_kb, header + "\n" + "\n".join(findings)

    return new_kb, (
        header + "\n" +
        _i(_c("  You search every corner carefully. Nothing seems out of place here.", _C_DIM))
    )


def _game_over_reveal(mystery, reason="OUT OF ACTIONS") -> str:
    """Full case reveal — shown only on game over or correct accusation."""
    return (
        _divider() + "\n" +
        _b(_c(f"💀  CASE COLD — {reason}", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c("  The killer was  :  ", _C_DIM) + _b(_c(mystery["murderer"],      _C_RED))   + "\n" +
        _c("  Location        :  ", _C_DIM) + _c(mystery["murder_location"],  _C_WHITE)  + "\n" +
        _c("  Time            :  ", _C_DIM) + _c(mystery["murder_time"],      _C_WHITE)  + "\n" +
        _c("  Weapon          :  ", _C_DIM) + _c(mystery["weapon"],           _C_PURPLE) + "\n" +
        _divider() + "\n" +
        _i(_c("  The killer walks free.", _C_DIM))
    )


def _do_accuse(accused, mystery, game_state):
    """
    One-strike accusation:
      Correct → win immediately, no action cost.
      Wrong   → instant game over, full reveal.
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
            _c("  Murderer  :  ", _C_DIM) + _b(_c(mystery["murderer"],      _C_GREEN))  + "\n" +
            _c("  Location  :  ", _C_DIM) + _c(mystery["murder_location"],  _C_WHITE)   + "\n" +
            _c("  Time      :  ", _C_DIM) + _c(mystery["murder_time"],      _C_WHITE)   + "\n" +
            _c("  Weapon    :  ", _C_DIM) + _c(mystery["weapon"],           _C_PURPLE)  + "\n" +
            _divider() + "\n" +
            _b(_c("  Well done, Detective.", _C_GOLD))
        )
        return new_gs, message

    new_gs["won"]       = False
    new_gs["game_over"] = True
    message = (
        _divider() + "\n" +
        _b(_c("✘  WRONG ACCUSATION — GAME OVER", _C_RED)) + "\n" +
        _divider() + "\n" +
        _c(f"  {accused} is innocent.", _C_WHITE) + "\n" +
        _i(_c("  One wrong accusation ends the investigation.\n  You had one shot. You missed.\n\n", _C_DIM)) +
        _game_over_reveal(mystery, "WRONG ACCUSATION")
    )
    return new_gs, message


# ── Public API ────────────────────────────────────────────────────────────────

def handle_action(action, subject, time_slot, mystery, knowledge_base, game_state):
    """
    Route a player action and return (game_state, knowledge_base, message).
    Never mutates the caller's objects.
    """
    gs = dict(game_state)
    gs["player_notes"] = list(game_state["player_notes"])
    gs["notebook"]     = list(game_state.get("notebook", []))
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
        if not subject or not time_slot:
            return gs, kb, _c("⚠  Usage: interview <suspect> <time_slot>", _C_RED)
        kb, message = _do_interview(subject.strip(), str(time_slot).strip(), mystery, kb)
        if not message.startswith("{color=#e05c5c}"):
            gs["actions_left"] -= 1
            gs["player_notes"].append(message)
            gs["notebook"] = [build_notebook(kb, mystery)]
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
            gs["notebook"] = [build_notebook(kb, mystery)]
        if gs["actions_left"] <= 0:
            gs["game_over"] = True
            gs["won"]       = False
            message += "\n\n" + _game_over_reveal(mystery)
        return gs, kb, message

    return gs, kb, (
        _c(f'⚠  Unknown action "{action}".\n', _C_RED) +
        _c("   Valid actions: interview, examine, accuse, quit.", _C_DIM)
    )


def handle_accusation(accused, mystery, game_state):
    """Public wrapper for structures.py API compatibility."""
    gs, message = _do_accuse(accused, mystery, dict(game_state))
    return gs, message