import smtplib
import unittest
from unittest.mock import MagicMock, patch

from application.daily_report.mail import DeliveryError, MailConfig, deliver


class MailTests(unittest.TestCase):
    def setUp(self):
        self.config = MailConfig('smtp.example.test', 465, 'user', 'secret', 'from@example.test', 'to@example.test')

    @patch('application.daily_report.mail.smtplib.SMTP_SSL')
    def test_multipart_and_tls(self, smtp):
        client = smtp.return_value
        deliver(self.config, 'Test', 'plain', '<p>html</p>')
        message = client.send_message.call_args.args[0]
        self.assertEqual(message.get_content_type(), 'multipart/alternative')
        self.assertEqual([p.get_content_type() for p in message.iter_parts()], ['text/plain', 'text/html'])
        self.assertEqual(smtp.call_args.kwargs['timeout'], 30)

    @patch('application.daily_report.mail.smtplib.SMTP_SSL')
    def test_auth_error_never_exposes_response(self, smtp):
        smtp.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b'secret')
        with self.assertRaises(DeliveryError) as caught:
            deliver(self.config, 'Test', 'plain', 'html')
        self.assertNotIn('secret', str(caught.exception))
        self.assertIn('app password', str(caught.exception))
        self.assertEqual(smtp.call_count, 1)

    @patch('application.daily_report.mail.time.sleep')
    @patch('application.daily_report.mail.smtplib.SMTP_SSL', side_effect=OSError('secret'))
    def test_network_failure_retries_and_redacts(self, smtp, sleep):
        with self.assertRaises(DeliveryError) as caught:
            deliver(self.config, 'Test', 'plain', 'html')
        self.assertEqual(smtp.call_count, 3)
        self.assertNotIn('secret', str(caught.exception))

    @patch('application.daily_report.mail.smtplib.SMTP_SSL')
    def test_report_containing_secret_never_sent(self, smtp):
        with self.assertRaises(DeliveryError):
            deliver(self.config, 'Test', 'accidental secret', '<p>test</p>')
        smtp.assert_not_called()

    @patch('application.daily_report.mail.time.sleep')
    @patch('application.daily_report.mail.smtplib.SMTP_SSL')
    def test_retry_reuses_message_identity(self, smtp, sleep):
        first, second = MagicMock(), MagicMock()
        first.send_message.side_effect = smtplib.SMTPServerDisconnected('uncertain')
        smtp.side_effect = [first, second]
        deliver(self.config, 'Test', 'plain', 'html')
        first_id = first.send_message.call_args.args[0]['Message-ID']
        second_id = second.send_message.call_args.args[0]['Message-ID']
        self.assertEqual(first_id, second_id)


if __name__ == '__main__':
    unittest.main()
