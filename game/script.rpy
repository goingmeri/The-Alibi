# =============================================================================
# script.rpy — THE ALIBI (Ren'Py front-end)
# Wires team Python modules (structures, mystery_generator, inference,
# game_logic) into a Ren'Py visual-novel UI.
#
# The Python modules live in game/python-packages/ and are imported below.
# =============================================================================

# ---------- Make python-packages/ importable ---------------------------------
init python early:
    import sys, os
    _pkg = os.path.join(renpy.config.gamedir, "python-packages")
    if _pkg not in sys.path:
        sys.path.insert(0, _pkg)

# ---------- Pull in the team modules -----------------------------------------
init python:
    import structures
    import mystery_generator
    import inference
    import game_logic

    from structures import SUSPECTS, LOCATIONS, TIME_SLOTS, WEAPONS, MAX_ACTIONS

    # --- Asset lookup tables (keyed exactly to the shared constants) ---------
    SUSPECT_SPRITES = {
        "Ana":  "images/sprites/ana.png",
        "Ben":  "images/sprites/ben.png",
        "Cara": "images/sprites/cara.png",
        "Dan":  "images/sprites/dan.png",
        "Eve":  "images/sprites/eve.png",
    }
    LOCATION_BGS = {
        "Kitchen": "images/bg/bg_kitchen.webp",
        "Library": "images/bg/bg_library.jpg",
        "Study":   "images/bg/bg_study.webp",
        "Hallway": "images/bg/bg_hallway.webp",
        "Garden":  "images/bg/bg_garden.webp",
    }
    WEAPON_ITEMS = {
        "Knife":       "images/items/weapon_knife.png",
        "Rope":        "images/items/weapon_rope.png",
        "Candlestick": "images/items/weapon_candlestick.png",
        "Poison":      "images/items/weapon_poison.png",
        "Wrench":      "images/items/weapon_wrench.png",
    }

    # --- One-shot mystery + state holders kept on the store -----------------
    def start_new_case():
        store.mystery        = mystery_generator.generate_mystery()
        store.knowledge_base = list(structures.INITIAL_KNOWLEDGE_BASE)
        store.game_state     = game_logic.new_game_state()
        store.last_message   = "A murder has occurred. Question suspects and examine rooms to find the killer."

    def do_action(action, subject, time_slot=None):
        """Route a UI action through game_logic and refresh store vars."""
        gs, kb, msg = game_logic.handle_action(
            action, subject, time_slot,
            store.mystery, store.knowledge_base, store.game_state,
        )
        store.game_state     = gs
        store.knowledge_base = kb
        store.last_message   = msg

    # --- Pretty-printer for the notebook screen ------------------------------
    def kb_summary():
        if not store.knowledge_base:
            return "(No clues yet. Interview suspects or examine locations.)"
        icons = {
            "claims":        "[?]",
            "seen_at":       "[*]",
            "has_weapon":    "[W]",
            "contradiction": "[X]",
            "cleared":       "[+]",
            "suspect":       "[!]",
        }
        lines = []
        for fact in store.knowledge_base:
            who, when, kind, val = fact
            tag = icons.get(kind, "[ ]")
            lines.append("{0} {1:<6} {2:<14} {3}: {4}".format(tag, who, when, kind, val))
        return "\n".join(sorted(lines))


# ---------- Default vars so save/load + rollback work -----------------------
default mystery        = None
default knowledge_base = []
default game_state     = None
default last_message   = ""


# ---------- Image declarations so Ren'Py can `scene` / `show` by name -------
image bg kitchen = im.Scale("images/bg/bg_kitchen.webp", 1920, 1080)
image bg library = im.Scale("images/bg/bg_library.jpg", 1920, 1080)
image bg study   = im.Scale("images/bg/bg_study.webp", 1920, 1080)
image bg hallway = im.Scale("images/bg/bg_hallway.webp", 1920, 1080)
image bg garden  = im.Scale("images/bg/bg_garden.webp", 1920, 1080)
image bg mansion = Movie(play="gui/The_Alibi.webm", loop=True, size=(1920, 1080))


# ---------- Characters (used for intro / outro narration) -------------------
define narrator = Character(None, kind=nvl, what_color="#f5e9c8", what_xalign=0.5, window_xalign=0.5, window_yalign=0.7)
define inspector = Character("Inspector", color="#c9a84c", what_xalign=0.5, what_yalign=0.5, window_xalign=0.5, window_yalign=0.7)


# =============================================================================
# MAIN GAME LABEL
# =============================================================================

label start:
    scene black
    scene bg mansion
    with fade
    $ renpy.pause(0.1)

    inspector "A guest has been found dead in this house."
    inspector "Five suspects. Four hours. One killer."
    inspector "You have {color=#e85d3a}[structures.MAX_ACTIONS]{/color} actions before the trail goes cold."
    inspector "Question them. Search the rooms. When you're certain — make the accusation."

    hide title_logo
    with dissolve

    $ start_new_case()

    jump investigation_loop


label investigation_loop:
    $ _loc = mystery["murder_location"].lower()
    $ renpy.show("bg " + _loc)
    with dissolve

    call screen investigation_hud


    # The screen returns ("action_name", subject, time_slot) or ("accuse", who, None)
    $ _result = _return
    if _result is None:
        jump game_end

    $ action, subject, time_slot = _result
    $ do_action(action, subject, time_slot)

    if game_state["game_over"]:
        inspector "[last_message]"
        jump game_end

    jump investigation_loop


label game_end:
    hide screen investigation_hud
    scene bg mansion
    with fade

    if game_state["won"]:
        inspector "Case closed, Detective."
        inspector "The murderer was {color=#c9a84c}[mystery['murderer']]{/color}, in the {color=#c9a84c}[mystery['murder_location']]{/color} at {color=#c9a84c}[mystery['murder_time']]{/color} with the {color=#c9a84c}[mystery['weapon']]{/color}."
        inspector "Justice — for tonight."
    else:
        inspector "The wrong name. The wrong night."
        inspector "The killer was {color=#e85d3a}[mystery['murderer']]{/color} — and they've walked out the front door."
        inspector "Case unsolved."

    call screen end_menu


label end_menu_return:
    return


screen end_menu():
    modal True
    add "#000000bb"
    vbox:
        xalign 0.5
        yalign 0.6
        spacing 24
        textbutton "Investigate a New Case":
            xalign 0.5
            text_size 28
            text_color GOLD
            text_hover_color PARCH
            background PANEL2
            xpadding 40
            ypadding 18
            action [Hide("end_menu"), Jump("start")]
        textbutton "Quit":
            xalign 0.5
            text_size 28
            text_color "#888"
            text_hover_color PARCH
            background PANEL2
            xpadding 40
            ypadding 18
            action Quit()
