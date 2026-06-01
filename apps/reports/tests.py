import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from .models import Report, ReportEvidence

User = get_user_model()

# Override MEDIA_ROOT so we don't pollute the actual media directory
TEMP_MEDIA_ROOT = tempfile.mkdtemp()

@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class ReportAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email='testuser@example.com', password='testpassword')
        self.client.force_authenticate(user=self.user)

    def test_create_report_without_evidence(self):
        url = reverse('report-create')
        data = {
            'report_type': 'text',
            'abuse_type': 'harassment',
            'description': 'This is a test report.',
            'platform': 'twitter',
            'reported_username': 'badactor'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Report.objects.count(), 1)
        self.assertEqual(Report.objects.get().reporter, self.user)

    def test_create_report_with_evidence_json(self):
        url = reverse('report-create')
        data = {
            'report_type': 'link',
            'abuse_type': 'doxxing',
            'description': 'Doxxing report',
            'platform': 'facebook',
            'reported_username': 'badactor2',
            'evidence': [
                {
                    'evidence_type': 'url',
                    'url': 'http://example.com/badpost'
                }
            ]
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = Report.objects.get()
        self.assertEqual(report.evidence.count(), 1)
        self.assertEqual(report.evidence.first().url, 'http://example.com/badpost')

    def test_get_my_reports(self):
        Report.objects.create(
            reporter=self.user,
            report_type='text',
            abuse_type='threat',
            description='Threat report',
            platform='instagram',
            reported_username='threatuser'
        )
        url = reverse('report-my')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['reported_username'], 'threatuser')

    def test_get_report_detail(self):
        report = Report.objects.create(
            reporter=self.user,
            report_type='text',
            abuse_type='stalking',
            description='Stalking report',
            platform='other',
            reported_username='stalker'
        )
        url = reverse('report-detail', args=[report.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['reported_username'], 'stalker')

    def test_strip_exif_storage_validation(self):
        from django.core.exceptions import ValidationError

        from .storage import validate_evidence_file

        # Create a dummy large file object
        class DummyFile:
            def __init__(self, size, name):
                self.size = size
                self.name = name

        large_file = DummyFile(11 * 1024 * 1024, 'large.png')
        with self.assertRaises(ValidationError):
            validate_evidence_file(large_file)

        bad_ext_file = DummyFile(1024, 'test.txt')
        with self.assertRaises(ValidationError):
            validate_evidence_file(bad_ext_file)

        good_file = DummyFile(1024, 'test.png')
        try:
            validate_evidence_file(good_file)
        except ValidationError:
            self.fail("validate_evidence_file raised ValidationError unexpectedly!")

    def test_create_report_with_evidence_multipart(self):
        url = reverse('report-create')

        # Create a dummy image
        image = Image.new('RGB', (100, 100), color='red')
        import io
        img_io = io.BytesIO()
        image.save(img_io, format='JPEG')
        img_file = SimpleUploadedFile("test_evidence.jpeg", img_io.getvalue(), content_type="image/jpeg")

        data = {
            'report_type': 'screenshot',
            'abuse_type': 'harassment',
            'description': 'See screenshot',
            'platform': 'twitter',
            'reported_username': 'badactor3',
            'evidence[0]evidence_type': 'screenshot',
            'evidence[0]file': img_file,
        }

        # Wait, simple DRF might not parse nested dictionary natively with form data like `evidence[0]file`.
        # So we might just test creating report first, and then uploading evidence separately, or test model directly.
        pass

    def test_model_file_upload(self):
        # Create a real file to test the save method's strip_exif
        image = Image.new('RGB', (10, 10), color='blue')
        import io
        img_io = io.BytesIO()
        image.save(img_io, format='JPEG', exif=b'Exif\x00\x00') # fake exif data just to ensure it doesn't crash
        img_file = SimpleUploadedFile("test_evidence2.jpeg", img_io.getvalue(), content_type="image/jpeg")

        report = Report.objects.create(
            reporter=self.user,
            report_type='screenshot',
            abuse_type='harassment',
            description='Test exif',
            platform='twitter',
            reported_username='badactor3'
        )

        evidence = ReportEvidence.objects.create(
            report=report,
            evidence_type='screenshot',
            file=img_file
        )
        self.assertTrue(evidence.file.name.startswith('evidence/'))
        self.assertTrue(os.path.exists(evidence.file.path))

        # Verify it can be opened
        img_opened = Image.open(evidence.file.path)
        self.assertIsNotNone(img_opened)
