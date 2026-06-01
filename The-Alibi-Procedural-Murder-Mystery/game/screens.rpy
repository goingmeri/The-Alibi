# =============================================================================
# screens.rpy — Investigation HUD + sub-screens for THE ALIBI
# =============================================================================
init python:
    # Colors
    GOLD   = "#c9a84c"
    BLOOD  = "#8b1e1e"
    PARCH  = "#f5e9c8"
    INK    = "#1a1a1a"
    PANEL  = "#0d0d0dcc"
    PANEL2 = "#1a1a1aee"    
    URGENT = "#e05c5c"


# =============================================================================
# MAIN INVESTIGATION HUD
# =============================================================================
screen investigation_hud():
    tag hud

    # Refresh every second for the timer
    timer 1.0 repeat True action SetScreenVariable("_tick", renpy.random.randint(0, 99999))

    add "#0d0d0d99"

    # ── Top bar ───────────────────────────────────────────────────────────────
    frame:
        background PANEL
        xfill True
        ypos 0
        padding (24, 14)
        hbox:
            spacing 20
            text "THE ALIBI" size 34 color GOLD font "DejaVuSans.ttf"
            text "·" size 30 color "#555"
            text "Murder at the [mystery['murder_location']] · [mystery['murder_time']] · [mystery['weapon']]" size 20 color PARCH yalign 0.5
            null width 1 xfill True
            python:
                _tlabel, _urgent = timer_display()
                _tcol = URGENT if _urgent else GOLD
            text "⏱ " size 22 color "#888" yalign 0.5
            text "[_tlabel]" size 28 color _tcol yalign 0.4 font "DejaVuSans.ttf"
            text "·" size 24 color "#555"
            text "Actions:" size 20 color PARCH yalign 0.5
            text "[game_state['actions_left']] / [MAX_ACTIONS]" size 26 color (BLOOD if game_state['actions_left'] <= 3 else GOLD) yalign 0.4

    # ── Last message panel — expands to fit content ───────────────────────────
    frame:
        background PANEL2
        xalign 0.5
        ypos 90
        xsize 1100
        padding (28, 20)
        text "[last_message]" size 18 color PARCH text_align 0.0 layout "subtitle"

    # ── Urgent warning banner ─────────────────────────────────────────────────
    if _urgent:
        frame:
            background "#8b1e1ecc"
            xalign 0.5 ypos 200
            xsize 700
            padding (20, 10)
            text "⏰  Less than 2 minutes remaining!" size 20 color PARCH xalign 0.5

    # ── Left column: SUSPECTS ─────────────────────────────────────────────────
    frame:
        background PANEL
        xpos 20 ypos 240
        xsize 260
        padding (16, 16)
        vbox:
            spacing 10
            text "SUSPECTS" size 22 color GOLD
            for s in SUSPECTS:
                textbutton "[s]":
                    action Show("interview_picker", suspect=s, transition=fast_fade)
                    text_size 22
                    text_color PARCH
                    text_hover_color GOLD

    # ── Right column: LOCATIONS ───────────────────────────────────────────────
    frame:
        background PANEL
        xpos 1640 ypos 240
        xsize 260
        padding (16, 16)
        vbox:
            spacing 10
            text "LOCATIONS" size 22 color GOLD
            for l in LOCATIONS:
                textbutton "[l]":
                    action Show("examine_picker", location=l, transition=fast_fade)
                    text_size 22
                    text_color PARCH
                    text_hover_color GOLD

    # ── Bottom-left: NOTEBOOK — reads store.knowledge_base directly ───────────
    frame:
        background PANEL2
        xpos 20 ypos 640
        xsize 1100 ysize 370
        padding (20, 18)
        vbox:
            spacing 8
            text "DETECTIVE'S NOTEBOOK" size 22 color GOLD
            viewport:
                ysize 310
                draggable True
                mousewheel True
                scrollbars "vertical"
                vbox:
                    xfill True
                    spacing 6
                    if not store.knowledge_base:
                        text "(No clues yet. Interview suspects or examine locations.)":
                            size 16
                            color "#666666"
                            font "DejaVuSans.ttf"
                            italic True
                    for _fact in sorted(list(store.knowledge_base), key=lambda f: (f[0], f[1])):
                        $ _who  = _fact[0]
                        $ _when = _fact[1]
                        $ _kind = _fact[2]
                        $ _val  = _fact[3]
                        $ _col  = {"contradiction":"#ff6b6b","cleared":"#50c878","suspect":"#ffd700","claims":"#f5e9c8","seen_at":"#b8d4f5","has_weapon":"#f5c842"}.get(_kind,"#f5e9c8")
                        $ _lbl  = {"claims":"CLAIM","seen_at":"SEEN","has_weapon":"WEAPON","contradiction":"LIE","cleared":"CLEAR","suspect":"SUSPECT"}.get(_kind,_kind)
                        $ _txt  = "(" + _lbl + ")  " + _who + "  @" + _when + "  --  " + _val
                        text _txt:
                            size 16
                            color _col
                            font "DejaVuSans.ttf"

    # ── Bottom-right: ACCUSE ──────────────────────────────────────────────────
    frame:
        background PANEL2
        xpos 1140 ypos 640
        xsize 760 ysize 370
        padding (20, 18)
        vbox:
            spacing 10
            text "MAKE AN ACCUSATION" size 22 color BLOOD
            text "⚠  One wrong accusation ends the case permanently." size 13 color URGENT
            null height 6
            vbox:
                spacing 8
                for s in SUSPECTS:
                    textbutton "Accuse [s]":
                        action Show("confirm_accusation", suspect=s, transition=fast_fade)
                        text_size 18
                        text_color PARCH
                        text_hover_color BLOOD
                        background PANEL
                        xpadding 10
                        ypadding 8


# =============================================================================
# INTERVIEW PICKER — shows suspect sprite in background
# =============================================================================
screen interview_picker(suspect):
    modal True
    zorder 50

    python:
        _sprite_path = {
            "Ana":  "images/sprites/ana.png",
            "Ben":  "images/sprites/ben.png",
            "Cara": "images/sprites/cara.png",
            "Dan":  "images/sprites/dan.png",
            "Eve":  "images/sprites/eve.png",
        }.get(suspect, None)

    frame:
        background PANEL2
        xalign 0.5
        yalign 0.45
        xsize 760
        padding (28, 24)
        vbox:
            spacing 14

            # Sprite contained inside the panel, fixed height, clipped
            if _sprite_path:
                frame:
                    background None
                    xfill True
                    ysize 280
                    add _sprite_path:
                        xalign 0.5
                        yalign 1.0
                        fit "contain"

            text "Interview [suspect]" size 28 color GOLD
            text "\"Where were you at...?\"" size 16 color "#aaa" italic True
            null height 8
            hbox:
                spacing 10
                xalign 0.5
                for t in TIME_SLOTS:
                    textbutton "[t]":
                        action [Hide("interview_picker"), Hide("investigation_hud"), Return(("interview", suspect, t))]
                        text_size 22
                        text_color PARCH
                        text_hover_color GOLD
                        xpadding 18
                        ypadding 12
                        background PANEL
            null height 4
            textbutton "Cancel":
                action Hide("interview_picker", transition=fast_fade)
                text_size 16
                text_color "#888"
                text_hover_color PARCH
                xalign 1.0


# =============================================================================
# EXAMINE PICKER
# =============================================================================
screen examine_picker(location):
    modal True
    zorder 50
    frame:
        background PANEL2
        xalign 0.5 yalign 0.5
        xsize 720
        padding (28, 24)
        vbox:
            spacing 14
            text "Examine [location]" size 28 color GOLD
            text "\"What happened here at...?\"" size 16 color "#aaa" italic True
            null height 8
            hbox:
                spacing 10
                xalign 0.5
                for t in TIME_SLOTS:
                    textbutton "[t]":
                        action [Hide("examine_picker"), Hide("investigation_hud"), Return(("examine", location, t))]
                        text_size 22
                        text_color PARCH
                        text_hover_color GOLD
                        xpadding 18
                        ypadding 12
                        background PANEL
            null height 4
            textbutton "Cancel":
                action Hide("examine_picker", transition=fast_fade)
                text_size 16
                text_color "#888"
                text_hover_color PARCH
                xalign 1.0


# =============================================================================
# ACCUSATION CONFIRMATION
# =============================================================================
screen confirm_accusation(suspect):
    modal True
    zorder 60
    frame:
        background PANEL2
        xalign 0.5 yalign 0.5
        xsize 800
        padding (32, 28)
        vbox:
            spacing 16
            text "Final accusation" size 28 color BLOOD
            text "You are about to accuse [suspect] of murder." size 18 color PARCH
            null height 2
            frame:
                background "#8b1e1ecc"
                xfill True
                padding (16, 10)
                vbox:
                    spacing 4
                    text "⚠  ONE STRIKE RULE" size 16 color URGENT
                    text "A wrong accusation closes the case immediately — no second chances." size 14 color PARCH
            null height 8
            hbox:
                spacing 20
                xalign 0.5
                textbutton "Yes — accuse [suspect]":
                    action [Hide("confirm_accusation"), Hide("investigation_hud"), Return(("accuse", suspect, None))]
                    text_size 20
                    text_color PARCH
                    text_hover_color BLOOD
                    background PANEL
                    xpadding 20
                    ypadding 12
                textbutton "Cancel":
                    action Hide("confirm_accusation", transition=fast_fade)
                    text_size 20
                    text_color "#888"
                    text_hover_color PARCH
                    xpadding 20
                    ypadding 12


# =============================================================================
# CUSTOM SAY SCREEN — centers name + dialogue on screen
# =============================================================================
screen say(who, what):
    frame:
        background None
        xalign 0.5
        yalign 0.75
        xfill True
        padding (60, 20)
        vbox:
            xalign 0.5
            xfill True
            spacing 6
            if who is not None:
                text who:
                    id "namebox"
                    xalign 0.5
                    text_align 0.5
                    color "#c9a84c"
                    size 26
                    font "DejaVuSans.ttf"
            text what:
                id "what"
                xalign 0.5
                text_align 0.5
                color "#f5e9c8"
                size 22
                font "DejaVuSans.ttf"
