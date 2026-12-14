import re

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import ContactMessage


class ContactPostRemovedTests(TestCase):
    """Le formulaire de contact n'existe plus : POST / ne doit rien enregistrer."""

    def test_post_home_refused_and_nothing_saved(self):
        response = self.client.post(
            "/", {"name": "Bot", "email": "bot@example.com", "message": "spam"}, secure=True
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_get_and_head_still_served(self):
        self.assertEqual(self.client.get("/", secure=True).status_code, 200)
        self.assertEqual(self.client.head("/", secure=True).status_code, 200)


class ContentSecurityPolicyTests(TestCase):
    def _nonce_and_body(self, path):
        response = self.client.get(path, secure=True)
        self.assertEqual(response.status_code, 200)
        policy = response["Content-Security-Policy"]
        self.assertNotIn("unsafe-eval", policy)
        self.assertNotIn("'unsafe-inline'", policy.split("script-src", 1)[1].split(";", 1)[0])
        nonce = re.search(r"'nonce-([^']+)'", policy).group(1)
        return nonce, response.content.decode()

    def test_every_script_carries_the_request_nonce(self):
        for path in ("/", "/curriculum_vitae"):
            nonce, body = self._nonce_and_body(path)
            scripts = re.findall(r"<script\b[^>]*>", body, re.IGNORECASE)
            self.assertTrue(scripts, path)
            for tag in scripts:
                self.assertIn(f'nonce="{nonce}"', tag, path)

    def test_nonce_changes_on_each_request(self):
        self.assertNotEqual(self._nonce_and_body("/")[0], self._nonce_and_body("/")[0])

    def test_no_inline_event_handler_and_no_third_party_script(self):
        for path in ("/", "/curriculum_vitae"):
            body = self.client.get(path, secure=True).content.decode()
            self.assertIsNone(re.search(r"\son[a-z]+\s*=", body, re.IGNORECASE), path)
            for src in re.findall(r"<script\b[^>]*\ssrc=\"([^\"]+)\"", body, re.IGNORECASE):
                self.assertTrue(src.startswith("/static/"), src)

    def test_third_party_stylesheets_have_sri(self):
        for path in ("/", "/curriculum_vitae"):
            body = self.client.get(path, secure=True).content.decode()
            for tag in re.findall(r"<link\b[^>]*cdnjs\.cloudflare\.com[^>]*>", body, re.IGNORECASE):
                self.assertIn('integrity="sha', tag)


class HardeningSettingsTests(TestCase):
    def test_admin_passwords_need_12_characters(self):
        with self.assertRaises(ValidationError):
            validate_password("Kq7#vLp2!x")  # 10 caractères
        validate_password("Kq7#vLp2!xWm9$")

    def test_hsts_covers_subdomains(self):
        self.assertTrue(settings.SECURE_HSTS_INCLUDE_SUBDOMAINS)
        self.assertTrue(settings.SECURE_HSTS_PRELOAD)
