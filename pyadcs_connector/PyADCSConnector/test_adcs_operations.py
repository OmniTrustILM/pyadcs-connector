from base64 import b64encode
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase

from PyADCSConnector.exceptions.winrm_execution_exception import WinRMExecutionException
from PyADCSConnector.models.authority_instance import AuthorityInstance
from PyADCSConnector.objects.certificate_request_format import CertificateRequestFormat
from PyADCSConnector.remoting.winrm.scripts import dump_certificates_script, get_revoke_script, \
    submit_certificate_request_script
from PyADCSConnector.remoting.winrm_remoting import WinRmRemoting
from PyADCSConnector.services.attributes.authority_attributes import get_authority_attributes_list, \
    get_use_https_attribute
from PyADCSConnector.services.authority_instance import create_authority_instance
from PyADCSConnector.services.certificate_management import issue_new_certificate, revoke
from PyADCSConnector.utils.dump_parser import AuthorityData, TemplateData

CA = AuthorityData("Test CA", "Test CA", "ca.example.local", "ca.example.local\\Test CA", "", None, None, None, None)
TEMPLATE = TemplateData("WebServer", "Web Server", "2", "100.1", "1.2.3.4")


class UseHttpsAttributeTests(TestCase):
    def test_preselected_value_is_boolean(self):
        self.assertIs(get_use_https_attribute()["content"][0]["data"], True)

    @patch("PyADCSConnector.services.authority_instance.create_session_from_authority_instance")
    def test_authority_with_preselected_values_uses_https_and_its_port(self, create_session):
        entered = {
            "authority_server_address": "ca.example.local",
            "authority_winrm_transport": "credssp",
            "authority_credential": {"attributes": []},
        }
        attributes = [
            {"name": a["name"], "content": [{"data": entered[a["name"]]}] if a["name"] in entered else a["content"]}
            for a in get_authority_attributes_list("PyADCS-WinRM")
        ]

        authority = create_authority_instance(
            {"name": "preselected-https", "kind": "PyADCS-WinRM", "attributes": attributes})

        self.addCleanup(authority.delete)
        saved = AuthorityInstance.objects.get(uuid=authority.uuid)
        self.assertIs(saved.https, True)
        self.assertEqual(saved.port, 5986)


class DumpCertificatesScriptTests(SimpleTestCase):
    def test_issued_after_is_compared_in_utc(self):
        script = dump_certificates_script(CA, None, "2026-12-26T14:20:00Z", 1, 10)

        self.assertIn('$issued_after = (Get-Date -Date "2026-12-26T14:20:00Z").ToUniversalTime()', script)


class SubmitCertificateRequestScriptTests(SimpleTestCase):
    def setUp(self):
        self.script = submit_certificate_request_script("REQUEST", CA, TEMPLATE, 250, 7000)

    def test_waits_until_the_configured_timeout(self):
        self.assertIn("Start-Sleep -Milliseconds 250", self.script)
        self.assertIn("$deadline = (Get-Date).AddMilliseconds(7000)", self.script)
        self.assertIn("(Get-Date) -lt $deadline", self.script)

    def test_refused_request_reports_the_reason_of_the_ca(self):
        refused = self.script.index("if ($disposition -in 1, 2)")
        self.assertLess(refused, self.script.index("$req.GetDispositionMessage()"))
        self.assertLess(refused, self.script.index("Timeout waiting for certificate"))


    def test_command_with_a_large_request_fits_the_windows_limit(self):
        script = submit_certificate_request_script("A" * 1900, CA, TEMPLATE)
        command = b"powershell -encodedcommand " + b64encode(script.encode("utf_16_le"))

        self.assertLess(len(command), 8191)


def failing_session(message):
    session = WinRmRemoting("user", "password", "ca.example.local")
    session.connect = MagicMock()
    session.disconnect = MagicMock()
    session.protocol = MagicMock()
    session.protocol.get_command_output.return_value = (b"", message, 1)
    return session


class RefusedRequestTests(SimpleTestCase):
    @patch("PyADCSConnector.services.certificate_management.create_session_from_authority_instance_uuid")
    def test_refused_request_fails_and_closes_the_session(self, create_session):
        session = create_session.return_value = failing_session(b"The CA refused the request 42")

        with self.assertRaisesRegex(WinRMExecutionException, "refused the request 42"):
            issue_new_certificate("uuid", "REQUEST", CertificateRequestFormat.PKCS10, CA, TEMPLATE)

        session.disconnect.assert_called_once()


class RevokeTests(SimpleTestCase):
    def test_script_fails_unless_the_ca_lists_the_certificate_as_revoked(self):
        script = get_revoke_script(CA, "1a2b", "keyCompromise")

        self.assertIn('Revoke-Certificate -Reason "KeyCompromise"', script)
        revoked = script.index('Get-RevokedRequest -Filter "SerialNumber -eq 1a2b"')
        self.assertLess(script.index("Revoke-Certificate"), revoked)
        self.assertLess(revoked, script.index("throw"))

    @patch("PyADCSConnector.services.certificate_management.get_certificate_serial_number", return_value="1a2b")
    @patch("PyADCSConnector.services.certificate_management.get_ca_from_attributes", return_value=CA)
    @patch("PyADCSConnector.services.certificate_management.create_session_from_authority_instance_uuid")
    def test_refused_revocation_fails_and_closes_the_session(self, create_session, _ca, _serial):
        session = create_session.return_value = failing_session(b"The CA did not revoke the certificate")

        with self.assertRaisesRegex(WinRMExecutionException, "did not revoke"):
            revoke({"reason": "keyCompromise", "certificate": ""}, "uuid")

        session.disconnect.assert_called_once()
