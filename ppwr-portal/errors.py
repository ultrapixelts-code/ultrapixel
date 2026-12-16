from i18n import err as i18n_err


class PPWRProcessingError(Exception):
    """Errore previsto della pipeline, presentabile in modo sicuro all'utente."""

    code = "processing_error"
    default_message = "Non è stato possibile elaborare la Scheda Tecnica."

    def __init__(self, message=None, **details):
        self.user_message = message or self.default_message
        self.details = details
        super().__init__(self.user_message)

    def to_dict(self):
        return {
            "code": self.code,
            "message": self.user_message,
            "details": self.details,
        }


class InvalidPDFError(PPWRProcessingError):
    code = "invalid_pdf"
    default_message = "Il file caricato non è un PDF valido o leggibile."


class PDFNotRecognizedError(PPWRProcessingError):
    code = "pdf_not_recognized"
    default_message = "Il PDF non sembra una Scheda Tecnica Madiwor riconosciuta."


class MaterialNotFoundError(PPWRProcessingError):
    code = "material_not_found"

    def __init__(self, material_id, ui_lang="it"):
        super().__init__(
            i18n_err(ui_lang, "material_not_found", material_id=material_id),
            material_id=material_id,
        )


class MaterialDataError(PPWRProcessingError):
    code = "material_data_error"
    default_message = "La riga della Tabella Materiali contiene dati non validi."
