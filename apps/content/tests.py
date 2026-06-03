from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from apps.content.services import normalize_url, get_or_create_source
from apps.content.models import SourceContent
from apps.reports.models import Report
from apps.profiles.models import ReportedProfile
from apps.accounts.models import User

class ContentTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(email="test@example.com")
        self.profile = ReportedProfile.objects.create(platform="facebook", platform_username="testuser", display_name="Test")

    def test_url_normalization(self):
        url = "https://www.facebook.com/post/123/?fbclid=abc&utm_source=test"
        norm = normalize_url(url)
        self.assertEqual(norm, "https://facebook.com/post/123")
        
        # Test trailing slash
        url2 = "https://twitter.com/user/status/123/"
        norm2 = normalize_url(url2)
        self.assertEqual(norm2, "https://twitter.com/user/status/123")

    def test_two_reports_share_source_content(self):
        url1 = "https://facebook.com/post/123"
        url2 = "https://www.facebook.com/post/123/?fbclid=xyz"
        
        s1 = get_or_create_source(url1, "facebook", "post")
        s2 = get_or_create_source(url2, "facebook", "post")
        
        self.assertEqual(s1.id, s2.id)
        self.assertEqual(SourceContent.objects.count(), 1)

    def test_content_lookup_api(self):
        url = "https://facebook.com/post/123"
        source = get_or_create_source(url, "facebook", "post")
        
        lookup_url = reverse('content-lookup') + f'?url={url}'
        response = self.client.get(lookup_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], str(source.id))
        
        lookup_url_not_found = reverse('content-lookup') + '?url=https://other.com'
        response2 = self.client.get(lookup_url_not_found)
        self.assertEqual(response2.status_code, 404)

    def test_profile_evidence_endpoint(self):
        source = get_or_create_source("https://facebook.com/post/123", "facebook", "post")
        report = Report.objects.create(
            reporter=self.user,
            reported_profile=self.profile,
            source_content=source,
            status='verified',
            abuse_type='harassment',
            platform='facebook'
        )
        report2 = Report.objects.create(
            reporter=self.user,
            reported_profile=self.profile,
            status='verified',
            abuse_type='hate_speech',
            platform='facebook'
        ) # standalone

        response = self.client.get(reverse('profiles:public-profile-evidence', kwargs={'pk': self.profile.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['grouped_by_source']), 1)
        self.assertEqual(len(response.data['standalone']), 1)
        
        # Test no reporter identity
        first_group = response.data['grouped_by_source'][0]
        self.assertNotIn('reporter', first_group['reports'][0])
        self.assertNotIn('reporter_name', first_group['reports'][0])

    def test_content_detail_report_count(self):
        source = get_or_create_source("https://facebook.com/post/123", "facebook", "post")
        source.total_reports = 5
        source.save()
        
        response = self.client.get(reverse('content-detail', kwargs={'pk': source.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_reports'], 5)

    def test_content_reports_endpoint(self):
        source = get_or_create_source("https://facebook.com/post/123", "facebook", "post")
        Report.objects.create(
            reporter=self.user,
            reported_profile=self.profile,
            source_content=source,
            status='verified',
            abuse_type='harassment',
            platform='facebook'
        )
        
        response = self.client.get(reverse('content-reports', kwargs={'pk': source.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.assertNotIn('reporter', response.data['results'][0])
