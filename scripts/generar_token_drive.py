"""Helper de única vez para generar el JSON de OAuth personal de Google Drive (`GDRIVE_OAUTH_JSON`).

Uso:
    pip install google-auth-oauthlib
    python scripts/generar_token_drive.py client_secret.json

Se abrirá tu navegador para iniciar sesión en Google y autorizar el acceso a Drive.
Al finalizar, guarda `gdrive_oauth_token.json` cuyo contenido va al Secret `GDRIVE_OAUTH_JSON` en GitHub.
"""
from __future__ import annotations

import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/drive"]


def main() -> None:
    secret_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("client_secret.json")
    if not secret_path.exists():
        print(
            f"❌ No se encontró '{secret_path}'.\n"
            "Descargá el JSON de tu Cliente OAuth (App de escritorio) desde Google Cloud Console,\n"
            "renombralo a 'client_secret.json' en la raíz del proyecto y volvé a ejecutar este script."
        )
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    out_path = Path("gdrive_oauth_token.json")
    out_path.write_text(creds.to_json(), encoding="utf-8")

    print("\n✅ ¡Listo! Token guardado en:", out_path.resolve())
    print("👉 Abrí 'gdrive_oauth_token.json', copiá TODO su contenido y pegalo en GitHub Secrets como:")
    print("   GDRIVE_OAUTH_JSON")


if __name__ == "__main__":
    main()
