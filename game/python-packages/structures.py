# =============================================================================
# structures.py — SINGLE SOURCE OF TRUTH
# Do NOT change any key names without telling the whole team in the group chat.
# Everyone imports from this file. Nobody redefines these shapes elsewhere.
# =============================================================================

# =============================================================================
# SECTION 1 — SHARED CONSTANTS (used by all members)
# =============================================================================

SUSPECTS = ["Ana", "Ben", "Cara", "Dan", "Eve"]
LOCATIONS = ["Kitchen", "Library", "Study", "Hallway", "Garden"]
TIME_SLOTS = ["8PM", "9PM", "10PM", "11PM"]
WEAPONS = ["Knife", "Rope", "Candlestick", "Poison", "Wrench"]
MAX_ACTIONS = 15

# =============================================================================
# SECTION 2 — MYSTERY DICT (Member 1 outputs this via generate_mystery())
# This is the ground truth. Players never see it directly.
# =============================================================================

# --- SHAPE (what generate_mystery() must return) ---
#
# mystery = {
#     "suspects":         list[str],
#     "locations":        list[str],
#     "time_slots":       list[str],
#     "weapons":          list[str],
#     "ground_truth": {
#         suspect_name: {
#             time_slot: location_name,   # where they ACTUALLY were
#             ...
#         },
#         ...
#     },
#     "alibis": {
#         suspect_name: {
#             time_slot: location_name,   # what they CLAIM (may be a lie)
#             ...
#         },
#         ...
#     },
#     "murderer":         str,            # one of SUSPECTS
#     "murder_time":      str,            # one of TIME_SLOTS
#     "murder_location":  str,            # one of LOCATIONS
#     "weapon":           str,            # one of WEAPONS
#     "weapon_holder": {
#         time_slot: suspect_name,        # who had the weapon each hour
#         ...
#     }
# }

# --- HARDCODED TEST MYSTERY (use this while Member 1 builds the CSP) ---
TEST_MYSTERY = {
    "suspects":        SUSPECTS,
    "locations":       LOCATIONS,
    "time_slots":      TIME_SLOTS,
    "weapons":         WEAPONS,
    "ground_truth": {
        "Ana":  {"8PM": "Kitchen",  "9PM": "Library",  "10PM": "Study",   "11PM": "Hallway"},
        "Ben":  {"8PM": "Garden",   "9PM": "Library",  "10PM": "Kitchen", "11PM": "Study"},
        "Cara": {"8PM": "Study",    "9PM": "Hallway",  "10PM": "Garden",  "11PM": "Kitchen"},
        "Dan":  {"8PM": "Library",  "9PM": "Kitchen",  "10PM": "Hallway", "11PM": "Garden"},
        "Eve":  {"8PM": "Hallway",  "9PM": "Garden",   "10PM": "Library", "11PM": "Library"},
    },
    "alibis": {
        "Ana":  {"8PM": "Kitchen",  "9PM": "Library",  "10PM": "Study",   "11PM": "Hallway"},  # tells truth
        "Ben":  {"8PM": "Garden",   "9PM": "Garden",   "10PM": "Study",   "11PM": "Study"},    # LIES at 9PM and 10PM
        "Cara": {"8PM": "Study",    "9PM": "Hallway",  "10PM": "Garden",  "11PM": "Kitchen"},  # tells truth
        "Dan":  {"8PM": "Library",  "9PM": "Kitchen",  "10PM": "Hallway", "11PM": "Garden"},   # tells truth
        "Eve":  {"8PM": "Hallway",  "9PM": "Garden",   "10PM": "Library", "11PM": "Library"},  # tells truth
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
    }
}

# =============================================================================
# SECTION 3 — KNOWLEDGE BASE (Member 2 reads and writes this)
# A list of fact tuples derived from clues and interviews.
# =============================================================================

# --- SHAPE ---
#
# knowledge_base = [
#     (suspect, time_slot, fact_type, value),
#     ...
# ]
#
# fact_type options:
#   "claims"        — what the suspect said their location was
#   "seen_at"       — a clue/witness places them here (objective)
#   "has_weapon"    — suspect was seen with the weapon
#   "contradiction" — ForwardChain() derived a lie (value = "lying")
#   "cleared"       — suspect provably not the murderer
#   "suspect"       — suspect flagged as likely murderer

# --- STARTING KNOWLEDGE BASE (empty, grows during gameplay) ---
INITIAL_KNOWLEDGE_BASE = []

# --- EXAMPLE of what it looks like mid-game (DO NOT USE IN CODE, just for reference) ---
# EXAMPLE_KB = [
#     ("Ben", "9PM",  "claims",       "Garden"),
#     ("Ben", "9PM",  "seen_at",      "Library"),
#     ("Ben", "9PM",  "contradiction","lying"),
#     ("Ben", "10PM", "has_weapon",   "Knife"),
#     ("Ana", "8PM",  "seen_at",      "Kitchen"),
# ]

# =============================================================================
# SECTION 4 — GAME STATE (Member 3 owns this)
# =============================================================================

# --- SHAPE ---
#
# game_state = {
#     "actions_left":  int,            # starts at MAX_ACTIONS, counts down
#     "player_notes":  list[str],      # human-readable strings shown in log
#     "accused":       str or None,    # suspect name if player has accused
#     "game_over":     bool,
#     "won":           bool,
# }

def new_game_state() -> dict:
    """Member 3 calls this to initialize game state."""
    return {
        "actions_left": MAX_ACTIONS,
        "player_notes": [],
        "accused":      None,
        "game_over":    False,
        "won":          False,
    }

# =============================================================================
# SECTION 5 — FUNCTION STUBS (everyone implements their own section)
# Import and call these across modules. Signatures must NOT change.
# =============================================================================

# ---------------- MEMBER 1: Mystery Generator ----------------

def generate_mystery() -> dict:
    """
    Runs backtracking CSP to produce a valid mystery.
    Returns a mystery dict matching the shape in SECTION 2.
    Until implemented, callers should use TEST_MYSTERY.
    """
    raise NotImplementedError("Member 1: implement generate_mystery()")

def backtrack(assignment: dict, suspects: list, locations: list, time_slots: list) -> dict or None:
    """
    Core backtracking function.
    Returns a complete valid assignment or None if impossible.
    """
    raise NotImplementedError("Member 1: implement backtrack()")

def is_consistent(assignment: dict, suspect: str, time_slot: str, location: str) -> bool:
    """
    Returns True if placing suspect at location during time_slot
    does not violate any CSP constraint.
    """
    raise NotImplementedError("Member 1: implement is_consistent()")

def has_contradiction(assignment: dict) -> bool:
    """
    Returns True if the current (possibly partial) assignment
    already contains an unsolvable conflict.
    """
    raise NotImplementedError("Member 1: implement has_contradiction()")


# ---------------- MEMBER 2: Inference Engine ----------------

def forward_chain(knowledge_base: list) -> list:
    """
    Runs all 4 inference rules on the knowledge base.
    Returns updated knowledge_base with newly derived facts appended.
    Does NOT mutate the original list.
    """
    raise NotImplementedError("Member 2: implement forward_chain()")

# The 4 rules forward_chain() must implement internally:
#   Rule 1 — Contradiction Detection:
#             IF claims(X, T, L1) AND seen_at(X, T, L2) AND L1 != L2
#             THEN contradiction(X, T, lying)
#
#   Rule 2 — Weapon Proximity Suspicion:
#             IF has_weapon(X, T) AND seen_at(X, T, murder_location)
#             THEN suspect(X, T, near_weapon_at_scene)
#
#   Rule 3 — Alibi Clearing:
#             IF seen_at(X, T, L) AND murder_location != L AND murder_time == T
#             THEN cleared(X, T, not_at_scene)
#
#   Rule 4 — Repeat Lie Escalation:
#             IF contradiction(X, T1, lying) AND contradiction(X, T2, lying) AND T1 != T2
#             THEN suspect(X, multiple_lies, high_priority)


# ---------------- MEMBER 3: Game Logic + State ----------------

def handle_action(action: str, subject: str, time_slot: str,
                  mystery: dict, knowledge_base: list,
                  game_state: dict) -> tuple:
    """
    Processes one player action.
    action    : "interview" | "examine" | "accuse" | "quit"
    subject   : suspect name or clue name
    time_slot : one of TIME_SLOTS, or None for non-time actions
    Returns   : (updated_game_state, updated_knowledge_base, message_to_display)
    """
    raise NotImplementedError("Member 3: implement handle_action()")

def handle_accusation(accused: str, mystery: dict, game_state: dict) -> tuple:
    """
    Resolves the player's accusation.
    Returns (updated_game_state, result_message)
    """
    raise NotImplementedError("Member 3: implement handle_accusation()")


# ---------------- MEMBER 4: I/O + Integration ----------------

def get_player_input() -> tuple:
    """
    Prompts the player and parses their command.
    Returns (action, subject, time_slot)
    e.g. ("interview", "Ben", "9PM")
         ("accuse", "Ben", None)
         ("examine", "Library", None)
    Returns ("quit", None, None) if player wants to exit.
    """
    raise NotImplementedError("Member 4: implement get_player_input()")

def display_output(message: str, game_state: dict) -> None:
    """
    Prints a message to the player plus current actions_left.
    Member 4 can style this however they want.
    """
    raise NotImplementedError("Member 4: implement display_output()")

def display_knowledge_base(knowledge_base: list) -> None:
    """
    Prints a formatted summary of what the player knows so far.
    Called after each action.
    """
    raise NotImplementedError("Member 4: implement display_knowledge_base()")

# =============================================================================
# SECTION 6 — MAIN GAME LOOP SKELETON (Member 4 owns this)
# =============================================================================

def main():
    # Step 1: Generate or load mystery
    try:
        mystery = generate_mystery()
    except NotImplementedError:
        print("[DEV] CSP not ready — using TEST_MYSTERY")
        mystery = TEST_MYSTERY

    # Step 2: Init state
    game_state    = new_game_state()
    knowledge_base = list(INITIAL_KNOWLEDGE_BASE)

    print("=== MURDER MYSTERY ===")
    print(f"A murder has occurred. You have {MAX_ACTIONS} actions to find the killer.")
    print("Commands: interview <suspect> <time> | examine <location> | accuse <suspect> | quit\n")

    # Step 3: Game loop
    while not game_state["game_over"]:
        action, subject, time_slot = get_player_input()

        game_state, knowledge_base, message = handle_action(
            action, subject, time_slot, mystery, knowledge_base, game_state
        )

        display_output(message, game_state)
        display_knowledge_base(knowledge_base)

        if game_state["actions_left"] <= 0 and not game_state["game_over"]:
            game_state["game_over"] = True
            game_state["won"]       = False
            display_output("Out of actions. The killer escapes.", game_state)

    print("Game over.")


if __name__ == "__main__":
    main()

# =============================================================================
# SECTION 7 — QUICK REFERENCE CHEAT SHEET
# =============================================================================
#
# WHO OWNS WHAT:
#   Member 1 → generate_mystery, backtrack, is_consistent, has_contradiction
#   Member 2 → forward_chain (+ 4 rules inside it)
#   Member 3 → handle_action, handle_accusation, new_game_state
#   Member 4 → get_player_input, display_output, display_knowledge_base, main()
#
# DATA FLOW PER TURN:
#   get_player_input()
#       → handle_action()        [uses mystery + knowledge_base]
#           → forward_chain()    [updates knowledge_base]
#           → handle_accusation() [if action == "accuse"]
#       → display_output()
#       → display_knowledge_base()
#
# KEY RULE:
#   If you need to rename a key or change a function signature,
#   MESSAGE THE GROUP FIRST. Takes 10 seconds, saves hours of broken imports.
#
# =============================================================================
