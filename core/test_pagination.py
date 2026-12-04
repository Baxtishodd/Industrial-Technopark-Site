from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import override

from core.models import InvestmentOpportunity, Leadership, Management, SearchQueryLog, ServicePage
from news.models import Album, Document, News, NewsCategory


@override_settings(SECURE_SSL_REDIRECT=False)
class PaginationTests(TestCase):
    def test_search_ten_does_not_paginate_and_eleven_does(self):
        for number in range(10):
            ServicePage.objects.create(title_uz=f'Pagination & test {number}', is_active=True)
        with override('uz'):
            url = reverse('search')
            query = 'Pagination & test'
            response = self.client.get(url, {'q': query})
            self.assertEqual(len(response.context['results']), 10)
            self.assertNotContains(response, 'page=2')
            ServicePage.objects.create(title_uz='Pagination & test 10', is_active=True)
            response = self.client.get(url, {'q': query})
            self.assertEqual(response.context['paginator'].count, 11)
            self.assertEqual(len(response.context['results']), 10)
            self.assertContains(response, 'q=Pagination+%26+test&amp;browse=1&amp;page=2')
            page_two = self.client.get(response.context['next_url'])
            self.assertEqual(len(page_two.context['results']), 1)
            self.assertNotIn(page_two.context['results'][0], response.context['results'])
            self.client.get(page_two.context['previous_url'])
            self.assertEqual(list(SearchQueryLog.objects.order_by('pk').values_list('result_count', flat=True)), [10, 11])

    def test_search_paginates_across_groups_and_filters_before_pagination(self):
        published_at = date(2026, 1, 1)
        News.objects.bulk_create([
            News(slug=f'pagination-{n}', title_en=f'Pagination news {n}', published_at=published_at)
            for n in range(8)
        ])
        Album.objects.bulk_create([
            Album(title_en=f'Pagination gallery {n}', published_at=published_at)
            for n in range(11)
        ])
        with override('en'):
            url = reverse('search')
            response = self.client.get(url, {'q': 'Pagination'})
            self.assertEqual([r['type'] for r in response.context['results']], ['news'] * 8 + ['gallery'] * 2)
            gallery = next(f for f in response.context['result_filters'] if f['kind'] == 'gallery')
            self.assertEqual(gallery['count'], 11)
            filtered = self.client.get(gallery['url'])
            self.assertEqual(len(filtered.context['results']), 10)
            self.assertContains(filtered, 'type=gallery&amp;page=2')
            last = self.client.get(filtered.context['next_url'])
            self.assertEqual([r['type'] for r in last.context['results']], ['gallery'])
            self.assertContains(last, 'lang_switch=1&amp;type=gallery&amp;page=2')
            self.assertEqual(SearchQueryLog.objects.count(), 1)

    def test_public_lists_have_ten_items_and_page_two_has_distinct_canonical(self):
        published_at = date(2026, 1, 1)
        for n in range(11):
            News.objects.create(title_en=f'Pagination event {n}', category=NewsCategory.EVENTS, published_at=published_at)
            Album.objects.create(title_en=f'Pagination album {n}', published_at=published_at)
            Document.objects.create(title_en=f'Pagination document {n}', file=f'documents/{n}.pdf', published_at=published_at)
            InvestmentOpportunity.objects.create(title_en=f'Pagination opportunity {n}', is_active=True)
            Leadership.objects.create(fullname_en=f'Pagination lead {n}', order=100 + n, avatar='leadership/sample.jpg')
            Management.objects.create(fullname_en=f'Pagination management {n}', order=100 + n, avatar='management/sample.jpg')
        with override('en'):
            for name in ['news_list', 'gallery_list', 'document_list', 'investment_list', 'leadership', 'management']:
                with self.subTest(name=name):
                    url = reverse(name)
                    filters = {'category': NewsCategory.EVENTS} if name == 'news_list' else {}
                    response = self.client.get(url, filters)
                    self.assertEqual(len(response.context['page_obj']), 10)
                    self.assertContains(response, 'page=2')
                    second = self.client.get(response.context['next_url'])
                    self.assertGreaterEqual(len(second.context['page_obj']), 1)
                    self.assertFalse(set(response.context['page_obj']) & set(second.context['page_obj']))
                    seo = second.context.get('seo') or second.context['default_seo']
                    self.assertTrue(seo['canonical_url'].endswith(second.wsgi_request.get_full_path()))
                    if name == 'news_list':
                        self.assertContains(response, 'category=events&amp;page=2')

    def test_search_panel_keeps_filters_and_paginates_ten_rows(self):
        self.client.force_login(get_user_model().objects.create_user(username='pager-staff', is_staff=True))
        SearchQueryLog.objects.bulk_create([
            SearchQueryLog(query=f'pagination {n}', normalized_query=f'pagination {n}', result_count=1, language='uz')
            for n in range(11)
        ])
        url = reverse('panel_search_analytics')
        response = self.client.get(url, {'language': 'uz', 'sort': 'recent'})
        self.assertEqual(len(response.context['page_obj']), 10)
        self.assertContains(response, 'language=uz&amp;sort=recent&amp;page=2')
        second = self.client.get(url, {'language': 'uz', 'sort': 'recent', 'page': 2})
        self.assertEqual(len(second.context['page_obj']), 1)
