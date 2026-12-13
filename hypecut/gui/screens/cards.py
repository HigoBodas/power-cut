import customtkinter as ctk
from PIL import Image as PILImage


class CardsMixin:
    """Shared "option card" widget: an optional preview image, a title, a
    short description, and a selected/unselected border — used for both
    duration presets and engine choices so they share one visual language.
    """

    def _build_option_card(self, parent, title, description, selected, on_click, image_path=None, detail_text=None):
        from hypecut.gui.app import BRAND_GRAPHITE_DARK, BRAND_BLUE, BRAND_WHITE, BRAND_SEPARATOR

        border_color = BRAND_BLUE if selected else BRAND_SEPARATOR
        card = ctk.CTkFrame(parent, fg_color=BRAND_GRAPHITE_DARK, corner_radius=14, border_width=2, border_color=border_color)

        if image_path is not None:
            image = ctk.CTkImage(light_image=PILImage.open(image_path), dark_image=PILImage.open(image_path), size=(64, 64))
            image_label = ctk.CTkLabel(card, image=image, text="")
            image_label.image_ref = image  # keep a reference alive on the widget itself
            image_label.pack(pady=(12, 4))

        header_row = ctk.CTkFrame(card, fg_color="transparent")
        header_row.pack(padx=10, pady=(4 if image_path is None else 0, 0))
        title_label = ctk.CTkLabel(header_row, text=title, text_color=BRAND_WHITE, font=ctk.CTkFont(size=13, weight="bold"))
        title_label.pack(side="left")

        detail_label = None
        if detail_text is not None:
            info_button = ctk.CTkButton(
                header_row, text="ⓘ", width=18, height=18, corner_radius=9, fg_color=BRAND_GRAPHITE_DARK,
                hover_color=BRAND_BLUE, font=ctk.CTkFont(size=10),
            )
            info_button.pack(side="left", padx=(4, 0))
            detail_label = ctk.CTkLabel(
                card, text=detail_text, text_color="#8a8f98", font=ctk.CTkFont(size=10), wraplength=150,
                justify="left",
            )
            info_button.configure(command=lambda: self._toggle_card_detail(detail_label, info_button))
            info_button.bind("<Button-1>", lambda e: "break")  # stop the click from bubbling to on_click

        desc_label = ctk.CTkLabel(
            card, text=description, text_color="#8a8f98", font=ctk.CTkFont(size=10), wraplength=140, justify="center"
        )
        desc_label.pack(padx=10, pady=(2, 12))

        if image_path is not None:
            image_label.bind("<Button-1>", lambda _e: on_click())
            image_label.configure(cursor="pointinghand")
        header_row.bind("<Button-1>", lambda _e: on_click())
        header_row.configure(cursor="pointinghand")

        for widget in (card, title_label, desc_label):
            widget.bind("<Button-1>", lambda _e: on_click())
            widget.configure(cursor="pointinghand")

        return card

    def _toggle_card_detail(self, detail_label, info_button) -> None:
        if detail_label.winfo_ismapped():
            detail_label.pack_forget()
        else:
            detail_label.pack(padx=10, pady=(0, 8), before=info_button.master.master.winfo_children()[-1])
        # Force the geometry manager to resolve mapping synchronously — see
        # the matching note in HypeCutApp._refresh_preset_buttons.
        self.update_idletasks()
