import customtkinter as ctk


class TasksScreenMixin:
    """Provides the "Escolha a sua próxima tarefa" home screen.

    Expects the host class (HypeCutApp) to provide: self._main_area (a
    CTkFrame), self._t(key), and brand color constants imported at module
    scope in app.py (BRAND_GRAPHITE, BRAND_GRAPHITE_DARK, BRAND_BLUE_LIGHT,
    BRAND_WHITE) — imported here directly from hypecut.gui.app to avoid
    duplicating the palette.
    """

    def _build_home_tasks_screen(self) -> None:
        from hypecut.gui.app import BRAND_GRAPHITE, BRAND_GRAPHITE_DARK, BRAND_BLUE_LIGHT, BRAND_WHITE

        from hypecut.gui.app import BRAND_BLUE

        # O wrapper de fora é um CTkFrame comum (nunca escondido/mostrado
        # diretamente ele mesmo é um CTkScrollableFrame) — o canvas interno
        # do CTkScrollableFrame não repinta de forma confiável quando ELE
        # PRÓPRIO recebe grid_remove()/grid() em sucessão (bug real,
        # confirmado ao vivo: depois do "Voltar" a lista sumia por completo,
        # e só reaparecia se a janela fosse movida/redimensionada, forçando
        # o macOS a repintar). Mesmo padrão usado em _review_screen_frame:
        # frame simples por fora, scrollable como filho fixo por dentro.
        self._home_tasks_frame = ctk.CTkFrame(self._main_area, fg_color="transparent")
        self._home_tasks_scroll = ctk.CTkScrollableFrame(
            self._home_tasks_frame, fg_color="transparent", scrollbar_button_color=BRAND_BLUE
        )
        self._home_tasks_scroll.pack(fill="both", expand=True)

        self._task_row_labels: dict[str, tuple[ctk.CTkLabel, ctk.CTkLabel]] = {}

        self._home_title_label = ctk.CTkLabel(
            self._home_tasks_scroll,
            text=self._t("home_tasks_title"),
            text_color=BRAND_WHITE,
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self._home_title_label.pack(anchor="w", pady=(12, 0))
        self._home_subtitle_label = ctk.CTkLabel(
            self._home_tasks_scroll,
            text=self._t("home_tasks_subtitle"),
            text_color="#8a8f98",
            font=ctk.CTkFont(size=12),
        )
        self._home_subtitle_label.pack(anchor="w", pady=(2, 12))

        self._add_task_row(
            key="generate_reels",
            title=self._t("task_generate_reels_title"),
            description=self._t("task_generate_reels_desc"),
            badge_text=self._t("task_badge_new"),
            badge_color=BRAND_BLUE_LIGHT,
            enabled=True,
            command=self._show_wizard_scope,
        )
        self._add_task_row(
            key="captions",
            title=self._t("task_captions_title"),
            description=self._t("task_captions_desc"),
            badge_text=self._t("task_badge_new"),
            badge_color=BRAND_BLUE_LIGHT,
            enabled=True,
            command=self._show_captions_screen,
        )
        self._add_task_row(
            key="best_takes",
            title=self._t("task_best_takes_title"),
            description=self._t("task_best_takes_desc"),
            badge_text=self._t("task_badge_soon"),
            badge_color=BRAND_GRAPHITE_DARK,
            enabled=False,
            command=None,
        )
        self._add_task_row(
            key="drone_highlights",
            title=self._t("task_drone_highlights_title"),
            description=self._t("task_drone_highlights_desc"),
            badge_text=self._t("task_badge_soon"),
            badge_color=BRAND_GRAPHITE_DARK,
            enabled=False,
            command=None,
        )

    def _add_task_row(self, key, title, description, badge_text, badge_color, enabled, command):
        from hypecut.gui.app import BRAND_GRAPHITE, BRAND_WHITE, BRAND_GRAPHITE_DARK

        row = ctk.CTkFrame(self._home_tasks_scroll, fg_color=BRAND_GRAPHITE, corner_radius=14)
        row.pack(fill="x", pady=5)

        text_box = ctk.CTkFrame(row, fg_color="transparent")
        text_box.pack(side="left", fill="x", expand=True, padx=16, pady=12)
        title_color = BRAND_WHITE if enabled else "#6a6f76"
        title_label = ctk.CTkLabel(
            text_box, text=title, text_color=title_color, font=ctk.CTkFont(size=14, weight="bold")
        )
        title_label.pack(anchor="w")
        desc_label = ctk.CTkLabel(
            text_box, text=description, text_color="#8a8f98", font=ctk.CTkFont(size=11), wraplength=380,
            justify="left",
        )
        desc_label.pack(anchor="w", pady=(2, 0))
        self._task_row_labels[key] = (title_label, desc_label)

        badge = ctk.CTkLabel(
            row,
            text=badge_text,
            text_color=BRAND_WHITE if enabled else "#8a8f98",
            fg_color=badge_color,
            corner_radius=10,
            font=ctk.CTkFont(size=10, weight="bold"),
            padx=10,
            pady=3,
        )
        badge.pack(side="right", padx=16)

        if enabled and command is not None:
            for widget in (row, text_box, title_label, desc_label, badge):
                widget.bind("<Button-1>", lambda _e: command())
                widget.configure(cursor="pointinghand")
                widget.bind("<Enter>", lambda _e: row.configure(fg_color=BRAND_GRAPHITE_DARK))
                widget.bind("<Leave>", lambda _e: row.configure(fg_color=BRAND_GRAPHITE))
