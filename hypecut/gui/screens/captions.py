import threading
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox

import customtkinter as ctk


class CaptionsScreenMixin:
    """Legendas automáticas: escolhe um arquivo de áudio/vídeo, transcreve via
    OmniRoute (hypecut.captions.gerar_srt) numa thread separada pra não travar
    a UI, e tenta importar o .srt resultante na Media Pool do Resolve.
    """

    def _build_captions_screen(self) -> None:
        from hypecut.gui.app import BRAND_GRAPHITE, BRAND_GRAPHITE_DARK, BRAND_BLUE_LIGHT, BRAND_WHITE

        self._captions_frame = ctk.CTkFrame(self._main_area, fg_color="transparent")

        header = ctk.CTkFrame(self._captions_frame, fg_color="transparent")
        header.pack(fill="x")
        self._captions_back_button = ctk.CTkButton(
            header,
            text=self._t("nav_back"),
            fg_color="transparent",
            hover_color=BRAND_GRAPHITE,
            text_color="#8a8f98",
            width=1,
            command=self._show_home_tasks,
        )
        self._captions_back_button.pack(side="left")
        if not hasattr(self, "_step_back_buttons"):
            self._step_back_buttons = []
        self._step_back_buttons.append(self._captions_back_button)

        self._captions_title_label = ctk.CTkLabel(
            self._captions_frame,
            text=self._t("task_captions_title"),
            text_color=BRAND_WHITE,
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self._captions_title_label.pack(anchor="w", pady=(12, 0))
        self._captions_subtitle_label = ctk.CTkLabel(
            self._captions_frame,
            text=self._t("task_captions_desc"),
            text_color="#8a8f98",
            font=ctk.CTkFont(size=12),
            wraplength=520,
            justify="left",
        )
        self._captions_subtitle_label.pack(anchor="w", pady=(2, 16))

        self._captions_choose_button = ctk.CTkButton(
            self._captions_frame,
            text=self._t("captions_choose_file"),
            fg_color=BRAND_GRAPHITE_DARK,
            hover_color=BRAND_GRAPHITE,
            text_color=BRAND_BLUE_LIGHT,
            command=self._on_captions_choose_file,
        )
        self._captions_choose_button.pack(fill="x")

        self._captions_status_label = ctk.CTkLabel(
            self._captions_frame,
            text="",
            text_color="#8a8f98",
            font=ctk.CTkFont(size=12),
            wraplength=520,
            justify="left",
        )
        self._captions_status_label.pack(anchor="w", pady=(12, 0))

    def _on_captions_choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("captions_choose_file"),
            filetypes=[
                ("Áudio/Vídeo", "*.mp4 *.mov *.mkv *.mp3 *.wav *.m4a *.aac"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if not path:
            return
        self._captions_choose_button.configure(state="disabled")
        self._captions_status_label.configure(text=self._t("captions_generating"))
        threading.Thread(target=self._run_captions_job, args=(path,), daemon=True).start()

    def _run_captions_job(self, path: str) -> None:
        from hypecut import captions as captions_module
        from hypecut import resolve_connector as rc
        from hypecut import transcription as transcription_module

        try:
            srt_path = captions_module.gerar_srt(path)
        except transcription_module.TranscriptionError as e:
            self.after(0, self._on_captions_error, str(e))
            return

        imported = False
        if self._project is not None:
            try:
                itens = rc.try_import_srt_to_media_pool(self._project, str(srt_path))
                imported = bool(itens)
            except rc.ResolveConnectionError:
                imported = False

        self.after(0, self._on_captions_done, str(srt_path), imported)

    def _on_captions_done(self, srt_path: str, imported: bool) -> None:
        self._captions_choose_button.configure(state="normal")
        self._captions_status_label.configure(text="")
        imported_note = self._t("captions_imported_yes" if imported else "captions_imported_no")
        messagebox.showinfo(
            self._t("captions_done_title"),
            self._t("captions_done_msg", path=srt_path, imported=imported_note),
        )

    def _on_captions_error(self, error_message: str) -> None:
        self._captions_choose_button.configure(state="normal")
        self._captions_status_label.configure(text="")
        messagebox.showerror(self._t("captions_error_title"), error_message)
