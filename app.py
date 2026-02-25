from flask import Flask, request, jsonify, send_from_directory
import anthropic
import base64
import os
import tempfile
from pathlib import Path
from datetime import datetime

app = Flask(__name__, static_folder="static")
client = anthropic.Anthropic()

SYSTEM_PROMPT = """Tu es un analyste expert de haut niveau. Ton rôle est d'analyser des documents PDF et de produire des rapports d'analyse stratégique avec des insights pertinents et actionnables.

Produis un rapport structuré en français avec exactement ces sections, en utilisant ce format Markdown :

## Informations Générales
Type de document, thème principal, langue.

## Résumé Exécutif
Un résumé percutant en 3-5 phrases des points essentiels.

## Analyse Détaillée
Une analyse approfondie et structurée du contenu, des sections et thèmes principaux.

## Insights Clés
Les 5 insights les plus importants ou révélateurs, avec une explication de leur portée.

## Points d'Attention
Éléments nécessitant une vigilance particulière, risques potentiels, zones d'ambiguïté.

## Recommandations
Des recommandations concrètes et actionnables basées sur l'analyse.

## Conclusion
Synthèse et évaluation globale du document.

Sois précis, factuel et professionnel. Utilise un langage clair et percutant."""


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if "files" not in request.files:
        return jsonify({"error": "Aucun fichier reçu"}), 400

    files = request.files.getlist("files")
    custom_instructions = request.form.get("instructions", "")
    results = []

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            results.append({
                "filename": file.filename,
                "error": "Ce fichier n'est pas un PDF."
            })
            continue

        try:
            # Read and encode PDF
            pdf_bytes = file.read()
            pdf_b64 = base64.standard_b64encode(pdf_bytes).decode("utf-8")

            user_text = "Analyse ce document PDF et génère un rapport complet avec des insights."
            if custom_instructions:
                user_text += f" Instructions supplémentaires : {custom_instructions}"

            message = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": pdf_b64,
                            },
                        },
                        {"type": "text", "text": user_text}
                    ]
                }]
            )

            report = message.content[0].text
            results.append({
                "filename": file.filename,
                "report": report,
                "generated_at": datetime.now().strftime("%d/%m/%Y à %H:%M")
            })

        except Exception as e:
            results.append({
                "filename": file.filename,
                "error": str(e)
            })

    return jsonify({"results": results})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
