import customtkinter as ctk


class WizardScopeMixin:
    """Wizard step 1: pick whole-timeline vs. in/out scope, and show a
    read-only list of the current timeline's tracks for context (purely
    informational — HypeCut only ever processes the whole timeline this
    phase; see scope_in_out_soon_note).
    """

    def _build_wizard_scope_screen(self) -> None:
        from hypecut.gui.app import (
            BRAND_GRAPHITE, BRAND_GRAPHITE_DARK, BRAND_BLUE, BRAND_BLUE_LIGHT, BRAND_WHITE, BRAND_ATTENTION,
        )

        self._wizard_scope_frame = ctk.CTkFrame(self._main_area, fg_color="transparent")

        self._scope_step_header_labels = self._build_step_header(
            self._wizard_scope_frame, active_step=1, on_back=self._show_home_tasks
        )

        self._scope_title_label = ctk.CTkLabel(
            self._wizard_scope_frame,
            text=self._t("scope_title"),
            text_color=BRAND_WHITE,
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self._scope_title_label.pack(anchor="w", pady=(12, 0))
        self._scope_subtitle_label = ctk.CTkLabel(
            self._wizard_scope_frame,
            text=self._t("scope_subtitle"),
            text_color="#8a8f98",
            font=ctk.CTkFont(size=12),
        )
        self._scope_subtitle_label.pack(anchor="w", pady=(2, 12))

        toggle_row = ctk.CTkFrame(self._wizard_scope_frame, fg_color="transparent")
        toggle_row.pack(fill="x")
        toggle_row.grid_columnconfigure(0, weight=1)
        toggle_row.grid_columnconfigure(1, weight=1)

        self._scope_whole_button = ctk.CTkButton(
            toggle_row,
            text=self._t("scope_whole_timeline"),
            command=lambda: self._select_scope("timeline"),
            hover_color=BRAND_GRAPHITE,
            corner_radius=10,
        )
        self._scope_whole_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._scope_in_out_button = ctk.CTkButton(
            toggle_row,
            text=self._t("scope_in_out"),
            command=lambda: self._select_scope("in_out"),
            hover_color=BRAND_GRAPHITE,
            corner_radius=10,
        )
        self._scope_in_out_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self._scope_in_out_note = ctk.CTkLabel(
            self._wizard_scope_frame,
            text=self._t("scope_in_out_soon_note"),
            text_color=BRAND_ATTENTION,
            font=ctk.CTkFont(size=11),
        )

        self._scope_tracks_title_label = ctk.CTkLabel(
            self._wizard_scope_frame,
            text=self._t("scope_tracks_title"),
            text_color=BRAND_WHITE,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self._scope_tracks_title_label.pack(anchor="w", pady=(18, 4))

        self._scope_tracks_frame = ctk.CTkFrame(self._wizard_scope_frame, fg_color=BRAND_GRAPHITE, corner_radius=14)
        self._scope_tracks_frame.pack(fill="x")
        self._scope_tracks_label = ctk.CTkLabel(
            self._scope_tracks_frame,
            text=self._t("scope_tracks_placeholder"),
            text_color="#8a8f98",
            font=ctk.CTkFont(size=12),
            justify="left",
        )
        self._scope_tracks_label.pack(anchor="w", padx=14, pady=12)

        self._scope_validate_button = ctk.CTkButton(
            self._wizard_scope_frame,
            text=self._t("scope_validate_button"),
            fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_GRAPHITE,
            text_color=BRAND_BLUE_LIGHT,
            command=self._show_wizard_review,
            corner_radius=12,
        )
        self._scope_validate_button.pack(fill="x", pady=(18, 0))

        self._scope_key = "timeline"
        self._refresh_scope_buttons()

    def _select_scope(self, scope_key: str) -> None:
        self._scope_key = scope_key
        self._refresh_scope_buttons()

    def _refresh_scope_buttons(self) -> None:
        from hypecut.gui.app import BRAND_BLUE, BRAND_GRAPHITE_DARK, BRAND_WHITE

        whole_active = self._scope_key == "timeline"
        self._scope_whole_button.configure(
            fg_color=BRAND_BLUE if whole_active else BRAND_GRAPHITE_DARK,
            text_color=BRAND_WHITE,
        )
        self._scope_in_out_button.configure(
            fg_color=BRAND_BLUE if not whole_active else BRAND_GRAPHITE_DARK,
            text_color=BRAND_WHITE,
        )
        if whole_active:
            self._scope_in_out_note.pack_forget()
        else:
            self._scope_in_out_note.pack(anchor="w", pady=(6, 0))

    def _refresh_scope_tracks(self) -> None:
        if self._project is None:
            self._scope_tracks_label.configure(text=self._t("scope_tracks_placeholder"))
            return
        timeline = self._project.GetCurrentTimeline()
        if timeline is None:
            self._scope_tracks_label.configure(text=self._t("scope_tracks_placeholder"))
            return
        lines = []
        video_count = timeline.GetTrackCount("video")
        for i in range(1, video_count + 1):
            lines.append(f"V{i}")
        audio_count = timeline.GetTrackCount("audio")
        for i in range(1, audio_count + 1):
            lines.append(f"A{i}")
        self._scope_tracks_label.configure(text=" · ".join(lines) if lines else self._t("scope_tracks_placeholder"))
