from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override

from .models import SearchQueryLog, ServicePage


@override_settings(SECURE_SSL_REDIRECT=False)
class SearchAnalyticsTests(TestCase):
    def test_search_records_shown_results_and_zero_results(self):
        ServicePage.objects.create(title_uz='Qidiruv sinov xizmati', is_active=True)
        url = reverse('search')
        self.client.get(url, {'q': ' Qidiruv sinov xizmati '})
        self.client.get(url, {'q': 'Noma’lum qidiruv iborasi'})
        for query in ('', '  ', 'a'):
            self.client.get(url, {'q': query})
        self.client.head(url, {'q': 'Qidiruv sinov xizmati'})
        logs = list(SearchQueryLog.objects.order_by('pk'))
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0].query, 'Qidiruv sinov xizmati')
        self.assertEqual(logs[0].normalized_query, 'qidiruv sinov xizmati')
        self.assertEqual(logs[0].result_count, 1)
        self.assertEqual(logs[1].result_count, 0)

    def test_analytics_write_failure_does_not_break_public_search(self):
        with patch.object(SearchQueryLog.objects, 'create', side_effect=DatabaseError), self.assertLogs('core.search_analytics', level='WARNING'):
            response = self.client.get(reverse('search'), {'q': 'sinov'})
        self.assertEqual(response.status_code, 200)

    def test_language_switch_keeps_search_phrase_without_recording_another_search(self):
        query = 'Zarqalam & sinov'
        with override('uz'):
            response = self.client.get(reverse('search'), {'q': query})
        with override('en'):
            english_url = reverse('search')
        self.assertContains(response, f'{english_url}?q=Zarqalam%20%26%20sinov&amp;lang_switch=1')
        response = self.client.get(english_url, {'q': query, 'lang_switch': '1'})
        self.assertEqual(response.context['query'], query)
        self.assertEqual(SearchQueryLog.objects.count(), 1)
        self.assertContains(response, 'aria-current="true"')

    def test_panel_requires_staff(self):
        url = reverse('panel_search_analytics')
        self.assertEqual(self.client.get(url).status_code, 302)
        user = get_user_model().objects.create_user(username='search-visitor')
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_panel_groups_variants_and_filters_by_phrase_language_and_date(self):
        self.client.force_login(get_user_model().objects.create_user(username='search-staff', is_staff=True))
        with override('uz'):
            search_url = reverse('search')
            for term in ('Zarqalam sinovi', ' ZARQALAM   SINOVI '):
                self.client.get(search_url, {'q': term})
        with override('ru'):
            self.client.get(reverse('search'), {'q': 'zarqalam sinovi'})

        today = timezone.localdate()
        old = SearchQueryLog.objects.create(query='Eski', normalized_query='eski', result_count=1, language='uz')
        SearchQueryLog.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=8))
        url = reverse('panel_search_analytics')
        response = self.client.get(url, {'start': today.isoformat(), 'end': today.isoformat()})
        row, = list(response.context['page_obj'])
        self.assertEqual((row['total'], row['query']), (3, 'zarqalam sinovi'))
        self.assertEqual(response.context['stats']['unique'], 1)

        response = self.client.get(url, {'q': 'ZARQALAM', 'language': 'uz', 'sort': 'no-results'})
        row, = list(response.context['page_obj'])
        self.assertEqual(row['total'], 2)
        self.assertEqual(row['query'], 'ZARQALAM   SINOVI')
        self.assertEqual(row['last_result_count'], 0)

        response = self.client.get(reverse('panel_dashboard'))
        self.assertEqual(response.context['search_stats'], {'today': 3, 'week': 3, 'no_results': 3})
        self.assertContains(response, 'zarqalam sinovi')
