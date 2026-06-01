# =============================================================================
# script.rpy — THE ALIBI (Ren'Py front-end)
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

    TIMER_SECONDS = 15 * 60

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

    def start_new_case():
        store.mystery        = mystery_generator.generate_mystery()
        store.knowledge_base = list(structures.INITIAL_KNOWLEDGE_BASE)
        store.game_state     = game_logic.new_game_state()
        store.last_message   = "A murder has occurred. Question suspects and examine rooms to find the killer."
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
        return max(0, int(store.timer_end - _time.time()))

    def timer_display():
        secs     = seconds_left()
        mins     = secs // 60
        secs     = secs % 60
        time_str = "{:02d}:{:02d}".format(mins, secs)
        return time_str, (mins < 2)

    _NB_ICONS = {
        "claims":        "CLAIMS",
        "seen_at":       "SEEN",
        "has_weapon":    "WEAPON",
        "contradiction": "LIE",
        "cleared":       "CLEARED",
        "suspect":       "SUSPECT",
    }
    _NB_COLORS = {
        "contradiction": "#ff6b6b",
        "cleared":       "#50c878",
        "suspect":       "#ffd700",
        "claims":        "#f5e9c8",
        "seen_at":       "#b8d4f5",
        "has_weapon":    "#f5c842",
    }

    def nb_entries():
        """Return sorted list of (text, color) for the notebook."""
        result = []
        for fact in sorted(store.knowledge_base, key=lambda f: (f[0], f[1])):
            who, when, kind, val = fact
            lbl = _NB_ICONS.get(kind, kind.upper())
            color = _NB_COLORS.get(kind, "#f5e9c8")
            line  = "({})  {}  @{}  --  {}".format(lbl, who, when, val)
            result.append((line, color))
        return result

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


# ── Defaults ──────────────────────────────────────────────────────────────────
default mystery        = None
default knowledge_base = []
default game_state     = None
default last_message   = ""
default timer_end      = 0.0
default current_suspect = None


# ── Image declarations ────────────────────────────────────────────────────────
image bg kitchen = im.Scale("images/bg/bg_kitchen.webp", 1920, 1080)
image bg library = im.Scale("images/bg/bg_library.jpg",  1920, 1080)
image bg study   = im.Scale("images/bg/bg_study.webp",   1920, 1080)
image bg hallway = im.Scale("images/bg/bg_hallway.webp", 1920, 1080)
image bg garden  = im.Scale("images/bg/bg_garden.webp",  1920, 1080)
image bg mansion = Movie(play="gui/The_Alibi.webm", loop=True, size=(1920, 1080))

image sprite ana  = "images/sprites/ana.png"
image sprite ben  = "images/sprites/ben.png"
image sprite cara = "images/sprites/cara.png"
image sprite dan  = "images/sprites/dan.png"
image sprite eve  = "images/sprites/eve.png"

# ── Audio ─────────────────────────────────────────────────────────────────────
define audio.bgm_intro         = "audio/bgm_intro.mp3"
define audio.bgm_investigation  = "audio/bgm_investigation.mp3"
define audio.bgm_urgent         = "audio/bgm_urgent.mp3"
define audio.bgm_game_over      = "audio/bgm_game_over.mp3"
define audio.bgm_victory        = "audio/bgm_victory.mp3"
define audio.sfx_clue           = "audio/sfx_clue.mp3"

# ── Transitions ───────────────────────────────────────────────────────────────
define fast_fade = Fade(0.25, 0.0, 0.25)

# ── Characters ────────────────────────────────────────────────────────────────
define inspector = Character(
    "Inspector",
    color           = "#c9a84c",
    what_color      = "#f5e9c8",
    what_xalign     = 0.5,
    what_text_align = 0.5,
    name_xalign     = 0.5,
    window_xalign   = 0.5,
    window_yalign   = 0.85,
    window_xfill    = True,
)
define narrator = Character(
    None,
    kind         = nvl,
    what_color   = "#f5e9c8",
    what_xalign  = 0.5,
    xalign       = 0.5,
    yalign       = 0.5,
)


# =============================================================================
# MAIN GAME LABEL
# =============================================================================

label start:
    scene black
    scene bg mansion
    with fade
    play music bgm_intro fadein 1.5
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
    $ loc = mystery["murder_location"].lower()
    $ renpy.show("bg " + loc)
    with fast_fade

    # ── Timer expiry check ───────────────────────────────────────────────────
    $ secs = seconds_left()
    if secs <= 0:
        $ game_state["game_over"] = True
        $ game_state["won"]       = False
        $ last_message = "{b}{color=#e05c5c}TIME'S UP — 15 minutes have elapsed.{/color}{/b}\n{color=#9e9488}The killer used the confusion to slip away undetected.{/color}"
        jump game_end

    # ── Switch music based on urgency ────────────────────────────────────────
    python:
        _time_str, _is_urgent = timer_display()
        _target_music = "audio/bgm_urgent.mp3" if _is_urgent else "audio/bgm_investigation.mp3"
        if renpy.music.get_playing() != _target_music:
            renpy.music.play(_target_music, fadein=1.0, loop=True)

    call screen investigation_hud

    $ result = _return
    if result is None:
        jump game_end

    $ action, subject, time_slot = result

    $ kb_before = len(store.knowledge_base)
    $ do_action(action, subject, time_slot)

    if len(store.knowledge_base) > kb_before:
        play sound sfx_clue

    if game_state["game_over"]:
        jump game_end

    jump investigation_loop


label game_end:
    hide screen investigation_hud
    with fast_fade
    scene bg mansion
    with fade

    if game_state["won"]:
        play music bgm_victory fadein 1.5
        inspector "Case closed, Detective."
        inspector "The murderer was {color=#c9a84c}[mystery['murderer']]{/color}, in the {color=#c9a84c}[mystery['murder_location']]{/color} at {color=#c9a84c}[mystery['murder_time']]{/color} with the {color=#c9a84c}[mystery['weapon']]{/color}."
        inspector "Justice — for tonight."
    else:
        play music bgm_game_over fadein 1.5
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
