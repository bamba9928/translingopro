"""Content-Security-Policy avec nonce par requête.

Chaque réponse HTML reçoit un nonce aléatoire : seuls les <script> qui le portent
(attribut nonce="{{ csp_nonce }}" dans les templates) et les scripts servis par le
site lui-même s'exécutent. Un script injecté ou chargé depuis un autre domaine est
bloqué par le navigateur.

Les styles restent permis en ligne ('unsafe-inline') : html2canvas recopie la page
dans un cadre pour fabriquer le PDF du CV, et les copies perdent leur nonce. Un style
injecté ne peut pas exécuter de script.

Interrupteur d'urgence : CSP_ENABLED=False dans .env ; essai sans blocage :
CSP_REPORT_ONLY=True.
"""
import secrets

from django.conf import settings

ENFORCE_HEADER = "Content-Security-Policy"
REPORT_ONLY_HEADER = "Content-Security-Policy-Report-Only"


def build_policy(directives, nonce):
    return "; ".join(
        f"{name} {' '.join(sources)}".replace("{nonce}", nonce)
        for name, sources in directives.items()
    )


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        active = settings.CSP_ENABLED
        request.csp_nonce = secrets.token_urlsafe(16) if active else ""
        response = self.get_response(request)
        if active and response.get("Content-Type", "").startswith("text/html"):
            header = REPORT_ONLY_HEADER if settings.CSP_REPORT_ONLY else ENFORCE_HEADER
            if header not in response:
                response[header] = build_policy(settings.CSP_DIRECTIVES, request.csp_nonce)
        return response


def csp_nonce(request):
    """Contexte des templates : {{ csp_nonce }}."""
    return {"csp_nonce": getattr(request, "csp_nonce", "")}
