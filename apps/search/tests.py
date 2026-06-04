"""
apps/search/tests.py

Tests for the search system — Module 1.3.
"""
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from apps.profiles.models import ReportedProfile
from apps.search.services import search_profiles


def make_profile(**kwargs):
    """Helper to create a ReportedProfile with sensible defaults."""
    defaults = {
        'platform': 'facebook',
        'platform_username': 'testuser',
        'display_name': 'Test User',
        'status': 'active',
        'threat_level': 1,
        'verified_report_count': 1,
    }
    defaults.update(kwargs)
    return ReportedProfile.objects.create(**defaults)


class SearchServiceTests(TestCase):
    """Unit tests for the search_profiles() service function."""

    def test_exact_username_match_returns_result(self):
        """An exact username query should return the matching profile."""
        profile = make_profile(platform_username='exactmatch', display_name='Exact Match User')
        results = list(search_profiles('exactmatch'))
        ids = [str(r.id) for r in results]
        self.assertIn(str(profile.id), ids)

    def test_fuzzy_match_tolerates_typo(self):
        """A close-enough query should still find the profile via trigram similarity."""
        profile = make_profile(platform_username='johndoe123', display_name='John Doe')
        # 'johndoe' is similar enough to 'johndoe123'
        results = list(search_profiles('johndoe'))
        ids = [str(r.id) for r in results]
        self.assertIn(str(profile.id), ids)

    def test_platform_filter_narrows_results(self):
        """Filtering by platform should only return profiles on that platform."""
        fb_profile = make_profile(platform='facebook', platform_username='fbuser', display_name='FB User')
        ig_profile = make_profile(platform='instagram', platform_username='iguser', display_name='IG User')

        fb_results = list(search_profiles('user', platform='facebook'))
        fb_ids = [str(r.id) for r in fb_results]
        self.assertIn(str(fb_profile.id), fb_ids)
        self.assertNotIn(str(ig_profile.id), fb_ids)

    def test_inactive_profiles_excluded(self):
        """Profiles with status != 'active' must NOT appear in results."""
        pending = make_profile(
            platform_username='pendinguser', display_name='Pending User', status='pending'
        )
        removed = make_profile(
            platform_username='removeduser', display_name='Removed User', status='removed'
        )
        results = list(search_profiles('user'))
        ids = [str(r.id) for r in results]
        self.assertNotIn(str(pending.id), ids)
        self.assertNotIn(str(removed.id), ids)

    def test_short_query_raises_value_error(self):
        """Queries under 2 characters should raise ValueError."""
        with self.assertRaises(ValueError):
            search_profiles('a')

    def test_empty_query_raises_value_error(self):
        """Empty queries should raise ValueError."""
        with self.assertRaises(ValueError):
            search_profiles('')


class SearchAPITests(APITestCase):
    """Integration tests for GET /api/v1/search/."""

    SEARCH_URL = '/api/v1/search/'

    def test_empty_query_returns_400(self):
        """?q= (empty) should return HTTP 400."""
        response = self.client.get(self.SEARCH_URL, {'q': ''})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_short_query_returns_400(self):
        """?q=a (single character) should return HTTP 400."""
        response = self.client.get(self.SEARCH_URL, {'q': 'a'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_valid_query_returns_200_with_results_key(self):
        """A valid query should return HTTP 200 with 'results' and 'count' keys."""
        make_profile(platform_username='searchable', display_name='Searchable Person')
        response = self.client.get(self.SEARCH_URL, {'q': 'searchable'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertIn('count', response.data)

    def test_platform_filter_works_via_api(self):
        """?platform=facebook should only return Facebook profiles."""
        make_profile(platform='facebook', platform_username='fbsearchuser', display_name='FB Search User')
        make_profile(platform='instagram', platform_username='fbsearchuser', display_name='FB Search User')

        response = self.client.get(self.SEARCH_URL, {'q': 'fbsearchuser', 'platform': 'facebook'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for result in response.data['results']:
            self.assertEqual(result['platform'], 'facebook')

    def test_inactive_profiles_not_in_api_results(self):
        """Pending profiles must not appear in API search results."""
        make_profile(platform_username='invisibleuser', display_name='Invisible', status='pending')
        response = self.client.get(self.SEARCH_URL, {'q': 'invisibleuser'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [r['id'] for r in response.data['results']]
        # Should be empty since the only profile is pending
        self.assertEqual(len(ids), 0)

    def test_no_auth_required(self):
        """Search endpoint must be accessible without authentication."""
        # No credentials set — should still return 200 (not 401/403)
        response = self.client.get(self.SEARCH_URL, {'q': 'anyquery'})
        self.assertNotEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotEqual(response.status_code, status.HTTP_403_FORBIDDEN)

class ContentSearchAPITests(APITestCase):
    """Integration tests for GET /api/v1/search/content/."""

    SEARCH_URL = '/api/v1/search/content/'

    def setUp(self):
        from apps.content.models import SourceContent
        self.sc1 = SourceContent.objects.create(
            url="https://facebook.com/post/abc",
            platform="facebook",
            content_type="post",
            title="Abc test post",
            author_username="testuser",
            raw_text="Hello world"
        )
        self.sc2 = SourceContent.objects.create(
            url="https://instagram.com/p/def",
            platform="instagram",
            content_type="post",
            title="Def another post",
            author_username="otheruser",
            raw_text="Some text here"
        )

    def test_search_by_url(self):
        response = self.client.get(self.SEARCH_URL, {'q': 'abc'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], str(self.sc1.id))

    def test_search_by_text(self):
        response = self.client.get(self.SEARCH_URL, {'q': 'Some text'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], str(self.sc2.id))

    def test_platform_filter(self):
        response = self.client.get(self.SEARCH_URL, {'q': 'post', 'platform': 'facebook'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['platform'], 'facebook')

    def test_empty_query_returns_all(self):
        response = self.client.get(self.SEARCH_URL, {'q': ''})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
