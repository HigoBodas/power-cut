import os
import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("HYPECUT_SKIP_GUI_TESTS") == "1",
    reason="Requer um display gráfico local; defina HYPECUT_SKIP_GUI_TESTS=1 em ambientes sem display.",
)


def test_app_window_uses_hypecut_title_and_portuguese_controls():
    from hypecut.gui.app import HypeCutApp, ENGINE_CLASSES, DURATION_RANGES, STRINGS

    app = HypeCutApp()
    try:
        assert app.title() == "HypeCut"
        assert app.lang == "pt"
        app.update_idletasks()
        assert app._home_tasks_frame.winfo_ismapped()

        app._show_wizard_scope()

        assert "Timeline atual" in app.source_menu.cget("values")
        assert set(ENGINE_CLASSES.keys()) == {"A", "B", "C"}
        assert set(DURATION_RANGES.keys()) == {"short", "medium", "ready"}
        assert list(app.engine_menu.cget("values")) == [
            "Motor A — Leve",
            "Motor B — Preciso",
            "Motor C — Avançado",
        ]
        assert list(app.duration_menu.cget("values")) == [
            "Curto (15–30s)",
            "Médio (30–45s)",
            "Pronto pra postar (45s–1min30)",
        ]
        # Every declared language has a translation for every PT string key.
        pt_keys = set(STRINGS["pt"].keys())
        assert set(STRINGS["en"].keys()) == pt_keys
        assert set(STRINGS["es"].keys()) == pt_keys
    finally:
        app.destroy()


def test_switching_language_updates_visible_labels_and_keeps_selection():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._engine_key = "B"
        app._duration_key = "medium"

        app._on_language_selected("🇺🇸 EN")

        assert app.lang == "en"
        assert list(app.engine_menu.cget("values")) == [
            "Engine A — Light",
            "Engine B — Precise",
            "Engine C — Advanced",
        ]
        assert app.engine_var.get() == "Engine B — Precise"
        assert app.duration_var.get() == "Medium (30–45s)"
        assert app.source_var.get() == "Current timeline"
    finally:
        app.destroy()


def test_switching_language_updates_home_and_wizard_screens_too():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._on_language_selected("🇺🇸 EN")

        assert app._home_title_label.cget("text") == "Choose your next task"
        title_label, desc_label = app._task_row_labels["generate_reels"]
        assert title_label.cget("text") == "Generate viral Reels"
        assert desc_label.cget("text").startswith("Cuts the best moments")

        app._show_wizard_scope()
        assert app._scope_title_label.cget("text") == "Set the scope"
        assert app._scope_validate_button.cget("text") == "Validate scope"
        assert app._scope_step_header_labels[0].cget("text") == "1 Scope"

        app._show_controls_screen()
        assert app._preset_label_widget.cget("text") == "Fine-tune preset"
        assert app._review_step_header_labels[1].cget("text") == "2 Review"
        assert app._fine_tune_not_yet_applied_label.cget("text").startswith(
            "This text doesn't affect the selection yet"
        )
    finally:
        app.destroy()


def test_scope_screen_navigation_and_track_listing():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app.update_idletasks()
        assert app._wizard_scope_frame.winfo_ismapped()
        assert app._scope_key == "timeline"

        app._select_scope("in_out")
        app.update_idletasks()
        assert app._scope_key == "in_out"
        assert app._scope_in_out_note.winfo_ismapped()

        app._select_scope("timeline")
        app.update_idletasks()
        assert not app._scope_in_out_note.winfo_ismapped()
    finally:
        app.destroy()


def test_duration_and_engine_cards_update_state_on_click():
    from hypecut.gui.app import HypeCutApp, BRAND_BLUE

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        app._on_duration_card_selected("medium")
        assert app._duration_key == "medium"
        assert app.duration_var.get() == "Médio (30–45s)"
        assert app._duration_card_widgets["medium"].cget("border_color") == BRAND_BLUE

        app._on_engine_card_selected("C")
        assert app._engine_key == "C"
        assert app.engine_var.get() == "Motor C — Avançado"
    finally:
        app.destroy()


def test_preset_selection_reweights_engine_a_only():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        app._on_engine_card_selected("A")
        app._on_preset_selected("funny")
        engine = app._build_engine_instance("A")
        assert engine._weights == {"sharpness": 0.2, "motion": 0.2, "face": 0.6}
        assert not app._preset_unsupported_label.winfo_ismapped()

        app._on_engine_card_selected("B")
        assert app._preset_unsupported_label.winfo_ismapped()
    finally:
        app.destroy()


def test_fine_tune_description_reflects_current_duration_and_engine():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        app._on_duration_card_selected("ready")
        app._on_engine_card_selected("C")

        text = app._fine_tune_description_label.cget("text")
        assert "Motor C" in text
        assert "Pronto pra postar" in text
    finally:
        app.destroy()


def test_progress_view_starts_and_can_stop_sparkle_animation():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._build_progress_view()
        app.update()
        assert app._sparkle_animation_job is not None

        app._stop_progress_sparkle_animation()
        assert app._sparkle_animation_job is None
    finally:
        app.destroy()


def test_engine_card_info_button_toggles_detail_text():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        card = app._engine_card_widgets["B"]
        header_row = card.winfo_children()[0]
        info_button = header_row.winfo_children()[1]
        detail_label = card.winfo_children()[1]

        assert not detail_label.winfo_ismapped()
        app._toggle_card_detail(detail_label, info_button)
        assert detail_label.winfo_ismapped()
        assert "MediaPipe" in detail_label.cget("text")
        app._toggle_card_detail(detail_label, info_button)
        assert not detail_label.winfo_ismapped()
    finally:
        app.destroy()


def test_preset_info_button_toggles_and_tracks_selected_preset():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        assert not app._preset_detail_label.winfo_ismapped()
        app._toggle_preset_detail()
        assert app._preset_detail_label.winfo_ismapped()
        assert "pesos originais" in app._preset_detail_label.cget("text")

        app._on_preset_selected("funny")
        assert "60%" in app._preset_detail_label.cget("text")
    finally:
        app.destroy()


def test_music_sync_toggle_is_off_by_default_and_enables_the_choose_button():
    from hypecut.gui.app import HypeCutApp

    app = HypeCutApp()
    try:
        app._show_wizard_scope()
        app._show_controls_screen()

        assert app._music_sync_var.get() is False
        assert app.music_choose_button.cget("state") == "disabled"
        assert app._music_path is None

        app._music_sync_var.set(True)
        app._on_music_sync_toggled()
        assert app.music_choose_button.cget("state") == "normal"

        # Simula uma deteccao ja concluida, depois desliga o toggle — tem
        # que limpar o estado e voltar o rotulo pro "nenhuma musica".
        app._music_path = "/tmp/musica.mp3"
        from hypecut.beat_detection import BeatInfo

        app._detected_beat_info = BeatInfo(tempo_bpm=120.0, beats=[0.5, 1.0])
        app._music_sync_var.set(False)
        app._on_music_sync_toggled()

        assert app._music_path is None
        assert app._detected_beat_info is None
        assert app.music_status_label.cget("text") == app._t("music_sync_none")
        assert app.music_choose_button.cget("state") == "disabled"
    finally:
        app.destroy()


def test_show_alert_builds_a_branded_dialog_for_each_kind():
    import customtkinter as ctk
    from hypecut.gui.app import HypeCutApp, BRAND_BLUE_LIGHT, BRAND_ATTENTION, BRAND_RED

    app = HypeCutApp()
    try:
        for kind, accent in [("info", BRAND_BLUE_LIGHT), ("warning", BRAND_ATTENTION), ("error", BRAND_RED)]:
            app._show_alert(kind, f"mensagem de teste ({kind})")
            app.update_idletasks()
            dialogs = [w for w in app.winfo_children() if isinstance(w, ctk.CTkToplevel)]
            assert len(dialogs) == 1
            dialog = dialogs[0]
            badge_frame = dialog.winfo_children()[0]
            assert badge_frame.cget("border_color") == accent
            dialog.destroy()
            app.update_idletasks()
    finally:
        app.destroy()
