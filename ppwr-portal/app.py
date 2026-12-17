from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, jsonify, render_template, request, send_file
from werkzeug.exceptions import RequestEntityTooLarge

import i18n
from errors import PPWRProcessingError
from pipeline import MATERIALI_CSV, run


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
LANG_COOKIE = "ppwr_lang"
LANG_COOKIE_MAX_AGE = 180 * 24 * 60 * 60  # 180 giorni
ERROR_STATUS = {
    "invalid_pdf": 422,
    "pdf_not_recognized": 422,
    "material_not_found": 422,
    "material_data_error": 500,
    "processing_error": 500,
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
        MATERIALI_CSV=str(MATERIALI_CSV),
    )
    if test_config:
        app.config.update(test_config)

    def wants_json():
        return (
            request.accept_mimetypes["application/json"]
            > request.accept_mimetypes["text/html"]
        )

    def resolve_ui_lang():
        """Lingua dell'interfaccia (indipendente dalla lingua della scheda caricata).

        Priorità: parametro esplicito (query o form, usato dal selettore in
        pagina e riportato dal form come campo nascosto) sopra il cookie di
        preferenza salvato dalla visita precedente, sopra il default italiano.
        """
        candidate = request.args.get("lang")
        if not candidate:
            try:
                candidate = request.form.get("lang")
            except RequestEntityTooLarge:
                # Il corpo supera il limite: request.form non è leggibile, non serve
                # comunque (siamo nel percorso di errore "file troppo grande").
                candidate = None
        candidate = candidate or request.cookies.get(LANG_COOKIE)
        return i18n.normalize_lang(candidate)

    def set_lang_cookie(response, lang):
        response.set_cookie(
            LANG_COOKIE, lang, max_age=LANG_COOKIE_MAX_AGE, samesite="Lax"
        )
        return response

    def error_response(code, message, status, details=None, *, ui_lang):
        error = {
            "code": code,
            "message": message,
            "details": details or {},
        }
        if wants_json():
            return jsonify({"ok": False, "error": error}), status
        return render_template(
            "index.html",
            error=error,
            lang=ui_lang,
            strings=i18n.UI[ui_lang],
        ), status

    ALLOWED_ORIGINS = {
        "https://ultrapixel.it", "https://www.ultrapixel.it",
        "https://ultrapixel.fr", "https://www.ultrapixel.fr",
    }

    @app.before_request
    def cors_preflight():
        # Le pagine PPWR di ultrapixel.it / .fr inviano la scheda a /genera da un altro dominio.
        if request.method == "OPTIONS" and request.path == "/genera":
            return app.make_response(("", 204))

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin")
        if origin in ALLOWED_ORIGINS and request.path == "/genera":
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Accept"
            response.headers["Access-Control-Expose-Headers"] = "Content-Disposition"
            response.headers["Access-Control-Max-Age"] = "600"
            response.headers["Vary"] = "Origin"
        return response

    @app.after_request
    def add_security_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        return response

    @app.get("/")
    def index():
        ui_lang = resolve_ui_lang()
        response = render_template(
            "index.html", error=None, lang=ui_lang, strings=i18n.UI[ui_lang]
        )
        return set_lang_cookie(app.make_response(response), ui_lang)

    @app.post("/genera")
    def genera():
        ui_lang = resolve_ui_lang()

        uploaded = request.files.get("scheda")
        if uploaded is None or not uploaded.filename:
            return error_response(
                "missing_file",
                i18n.err(ui_lang, "missing_file"),
                400,
                ui_lang=ui_lang,
            )

        if Path(uploaded.filename).suffix.lower() != ".pdf":
            return error_response(
                "invalid_extension",
                i18n.err(ui_lang, "invalid_extension"),
                400,
                ui_lang=ui_lang,
            )

        with TemporaryDirectory(prefix="ultrapixel-ppwr-") as temp_dir:
            temp_root = Path(temp_dir)
            source_path = temp_root / "scheda.pdf"
            output_path = temp_root / "scheda_ppwr.pdf"
            uploaded.save(source_path)

            try:
                data = run(
                    source_path,
                    output_path,
                    materiali_path=app.config["MATERIALI_CSV"],
                    ui_lang=ui_lang,
                )
            except PPWRProcessingError as exc:
                return error_response(
                    exc.code,
                    exc.user_message,
                    ERROR_STATUS.get(exc.code, 500),
                    exc.details,
                    ui_lang=ui_lang,
                )

            pdf_bytes = output_path.read_bytes()

        doc_lang = data.get("lang", "it")
        download_prefix = i18n.doc_text(doc_lang, "download_prefix")
        download_name = f"{download_prefix}_{data['id_prodotto']}.pdf"
        response = send_file(
            BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=download_name,
            max_age=0,
        )
        return set_lang_cookie(response, ui_lang)

    @app.errorhandler(RequestEntityTooLarge)
    def upload_too_large(_error):
        ui_lang = resolve_ui_lang()
        max_mb = app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024)
        return error_response(
            "file_too_large",
            i18n.err(ui_lang, "file_too_large", max_mb=max_mb),
            413,
            ui_lang=ui_lang,
        )

    @app.errorhandler(500)
    def internal_error(_error):
        ui_lang = resolve_ui_lang()
        return error_response(
            "internal_error",
            i18n.err(ui_lang, "internal_error"),
            500,
            ui_lang=ui_lang,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
