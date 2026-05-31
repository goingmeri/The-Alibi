# =============================================================================
# screens.rpy — Investigation HUD + sub-screens for THE ALIBI
# Changes vs original:
#   • Timer display added to top bar (updates every second via timer())
#   • Accusation confirmation now warns "one strike — no second chance"
# =============================================================================

define GOLD   = "#c9a84c"
define BLOOD  = "#8b1e1e"
define PARCH  = "#f5e9c8"
define INK    = "#1a1a1a"
define PANEL  = "#0d0d0dcc"
define PANEL2 = "#1a1a1aee"
define URGENT = "#e05c5c"


# =============================================================================
# MAIN INVESTIGATION HUD
# =============================================================================
screen investigation_hud():
    modal True
    tag hud

    # ── Live timer: refresh this screen every second ─────────────────────────
    timer 1.0 repeat True action SetScreenVariable("_tick", renpy.random.randint(0, 99999))

    add "#0d0d0d99"

    # ── Top bar ──────────────────────────────────────────────────────────────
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

            null width 1 xfill True   # push remaining items to right

            # ── Timer display ────────────────────────────────────────────────
            python:
                _tlabel, _urgent = timer_display()
                _tcol = URGENT if _urgent else GOLD
            text "⏱ " size 22 color "#888" yalign 0.5
            text "[_tlabel]" size 28 color _tcol yalign 0.4 font "DejaVuSans.ttf"

            text "·" size 24 color "#555"

            # ── Actions counter ──────────────────────────────────────────────
            text "Actions:" size 20 color PARCH yalign 0.5
            text "[game_state['actions_left']] / [MAX_ACTIONS]" size 26 color (BLOOD if game_state['actions_left'] <= 3 else GOLD) yalign 0.4

    # ── Centre: last message ─────────────────────────────────────────────────
    frame:
        background PANEL2
        xalign 0.5 ypos 90
        xsize 1100
        padding (28, 20)
        text "[last_message]" size 20 color PARCH text_align 0.0

    # ── Urgent timer warning banner (appears at ≤ 2 minutes) ─────────────────
    if _urgent:
        frame:
            background "#8b1e1ecc"
            xalign 0.5 ypos 200
            xsize 700
            padding (20, 10)
            text "⏰  Less than 2 minutes remaining!" size 20 color PARCH xalign 0.5

    # ── Left column: SUSPECTS ────────────────────────────────────────────────
    frame:
        background PANEL
        xpos 20 ypos 240
        xsize 260
        padding (16, 16)
        vbox:
            spacing 10
            text "SUSPECTS" size 22 color GOLD
            for s in SUSPECTS:
                textbutton "[s]" action Show("interview_picker", suspect=s) text_size 22 text_color PARCH text_hover_color GOLD

    # ── Right column: LOCATIONS ──────────────────────────────────────────────
    frame:
        background PANEL
        xpos 1640 ypos 240
        xsize 260
        padding (16, 16)
        vbox:
            spacing 10
            text "LOCATIONS" size 22 color GOLD
            for l in LOCATIONS:
                textbutton "[l]" action Show("examine_picker", location=l) text_size 22 text_color PARCH text_hover_color GOLD

    # ── Bottom-left: NOTEBOOK ────────────────────────────────────────────────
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
                    spacing 4
                    python:
                        _kb_entries = []
                        _icons = {
                            "claims":        "[?]",
                            "seen_at":       "[*]",
                            "has_weapon":    "[W]",
                            "contradiction": "[X] LIE —",
                            "cleared":       "[+] CLEARED —",
                            "suspect":       "[!] FLAGGED —",
                        }
                        _colors = {
                            "contradiction": "#ff6b6b",
                            "cleared":       "#50c878",
                            "suspect":       "#ffd700",
                            "claims":        "#f5e9c8",
                            "seen_at":       "#b8d4f5",
                            "has_weapon":    "#f5c842",
                        }
                        for _f in sorted(store.knowledge_base, key=str):
                            _who, _when, _kind, _val = _f
                            _tag  = _icons.get(_kind, "[ ]")
                            _col  = _colors.get(_kind, "#f5e9c8")
                            _kb_entries.append(("{} {} {} {}".format(_tag, _who, _when, _val), _col))
                    if not _kb_entries:
                        text "(No clues yet.)":
                            size 16
                            color "#888888"
                            font "DejaVuSans.ttf"
                    for _entry, _entrycol in _kb_entries:
                        text "[_entry]":
                            size 16
                            color _entrycol
                            font "DejaVuSans.ttf"

    # ── Bottom-right: ACCUSE ─────────────────────────────────────────────────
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
                    textbutton "Accuse [s]" action Show("confirm_accusation", suspect=s) text_size 18 text_color PARCH text_hover_color BLOOD background PANEL xpadding 10 ypadding 8


# =============================================================================
# INTERVIEW PICKER
# =============================================================================
screen interview_picker(suspect):
    modal True
    zorder 50
    frame:
        background PANEL2
        xalign 0.5 yalign 0.5
        xsize 720
        padding (28, 24)
        vbox:
            spacing 14
            hbox:
                spacing 20
                vbox:
                    yalign 0.5
                    text "Interview [suspect]" size 28 color GOLD
                    text "\"Where were you at...?\"" size 16 color "#aaa" italic True
            null height 4
            hbox:
                spacing 10
                for t in TIME_SLOTS:
                    textbutton "[t]" action [Hide("interview_picker"), Hide("investigation_hud"), Return(("interview", suspect, t))] text_size 22 text_color PARCH text_hover_color GOLD xpadding 18 ypadding 12 background PANEL
            null height 4
            textbutton "Cancel" action Hide("interview_picker") text_size 16 text_color "#888" text_hover_color PARCH xalign 1.0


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
                for t in TIME_SLOTS:
                    textbutton "[t]" action [Hide("examine_picker"), Hide("investigation_hud"), Return(("examine", location, t))] text_size 22 text_color PARCH text_hover_color GOLD xpadding 18 ypadding 12 background PANEL
            null height 4
            textbutton "Cancel" action Hide("examine_picker") text_size 16 text_color "#888" text_hover_color PARCH xalign 1.0


# =============================================================================
# ACCUSATION CONFIRMATION — one-strike warning front-and-centre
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
            # ── One-strike warning ──────────────────────────────────────────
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
                textbutton "Yes — accuse [suspect]" action [Hide("confirm_accusation"), Hide("investigation_hud"), Return(("accuse", suspect, None))] text_size 20 text_color PARCH text_hover_color BLOOD background PANEL xpadding 20 ypadding 12
                textbutton "Cancel" action Hide("confirm_accusation") text_size 20 text_color "#888" text_hover_color PARCH xpadding 20 ypadding 12
