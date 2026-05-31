# =============================================================================
# script.rpy — THE ALIBI (Ren'Py front-end)
# Changes vs original:
#   • 15-minute countdown timer (timer_end stores deadline as epoch time)
#   • One-strike accusation: wrong guess = instant game over (in game_logic.py)
# =============================================================================

init python early:
    import sys, os
    _pkg = os.path.join(renpy.config.gamedir, "python-packages")
    if _pkg not in sys.path:
        sys.path.insert(0, _pkg)

init python:
    import time as _time
    import structures
    import mystery_generator
    import inference
    import game_logic

    from structures import SUSPECTS, LOCATIONS, TIME_SLOTS, WEAPONS, MAX_ACTIONS

    # ── Timer constant ───────────────────────────────────────────────────────
    TIMER_SECONDS = 15 * 60   # 15 minutes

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

    def start_new_case():
        store.mystery        = mystery_generator.generate_mystery()
        store.knowledge_base = list(structures.INITIAL_KNOWLEDGE_BASE)
        store.game_state     = game_logic.new_game_state()
        store.last_message   = "A murder has occurred. Question suspects and examine rooms to find the killer."
        # Start the 15-minute countdown
        store.timer_end      = _time.time() + TIMER_SECONDS

    def do_action(action, subject, time_slot=None):
        gs, kb, msg = game_logic.handle_action(
            action, subject, time_slot,
            store.mystery, store.knowledge_base, store.game_state,
        )
        store.game_state     = gs
        store.knowledge_base = kb
        store.last_message   = msg

    def seconds_left():
        """Return remaining seconds (clamped to 0)."""
        return max(0, int(store.timer_end - _time.time()))

    def timer_display():
        """
        Returns (mm:ss string, is_urgent).
        is_urgent is True when ≤ 2 minutes remain.
        """
        secs  = seconds_left()
        mins  = secs // 60
        secs  = secs % 60
        label = "{:02d}:{:02d}".format(mins, secs)
        return label, (mins < 2)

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


# ── Defaults so save/load + rollback work ────────────────────────────────────
default mystery        = None
default knowledge_base = []
default game_state     = None
default last_message   = ""
default timer_end      = 0.0


# ── Image declarations ───────────────────────────────────────────────────────
image bg kitchen = im.Scale("images/bg/bg_kitchen.webp", 1920, 1080)
image bg library = im.Scale("images/bg/bg_library.jpg",  1920, 1080)
image bg study   = im.Scale("images/bg/bg_study.webp",   1920, 1080)
image bg hallway = im.Scale("images/bg/bg_hallway.webp", 1920, 1080)
image bg garden  = im.Scale("images/bg/bg_garden.webp",  1920, 1080)
image bg mansion = Movie(play="gui/The_Alibi.webm", loop=True, size=(1920, 1080))


# ── Characters ───────────────────────────────────────────────────────────────
define narrator   = Character(None, kind=nvl, what_color="#f5e9c8", what_xalign=0.5, window_xalign=0.5, window_yalign=0.7)
define inspector  = Character("Inspector", color="#c9a84c", what_xalign=0.5, what_yalign=0.5, window_xalign=0.5, window_yalign=0.7)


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
    inspector "You have {color=#e85d3a}[structures.MAX_ACTIONS]{/color} actions and {color=#e85d3a}15 minutes{/color} before the trail goes cold."
    inspector "Question them. Search the rooms. When you're certain — make the accusation."
    inspector "{color=#e85d3a}Warning:{/color} one wrong accusation closes the case permanently."

    hide title_logo
    with dissolve

    $ start_new_case()

    jump investigation_loop


label investigation_loop:
    $ _loc = mystery["murder_location"].lower()
    $ renpy.show("bg " + _loc)
    with dissolve

    # ── Timer expiry check before every player action ────────────────────────
    $ _secs = seconds_left()
    if _secs <= 0:
        $ game_state["game_over"] = True
        $ game_state["won"]       = False
        $ last_message = "{b}{color=#e05c5c}⏰  TIME'S UP — 15 minutes have elapsed.{/color}{/b}\n{color=#9e9488}The killer used the confusion to slip away undetected.{/color}"
        inspector "[last_message]"
        jump game_end

    call screen investigation_hud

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
        inspector "The wrong call. The wrong night."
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
