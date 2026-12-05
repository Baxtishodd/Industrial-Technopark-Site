from datetime import date
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import override

from core.models import InvestmentOpportunity, Leadership, Management, PageVisit, ProjectPage, SearchQueryLog, SearchResultClick
from news.models import Album, Document, News, NewsCategory


@override_settings(SECURE_SSL_REDIRECT=False)
class PaginationTests(TestCase):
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

    def test_public_search_boundary_and_page_two_click_position(self):
        query = 'Zarqalam pagination'
        for n in range(10):
            ProjectPage.objects.create(header_title_en=f'{query} {n}')
        with override('uz'):
            url = reverse('search')
            first = self.client.get(url, {'q': query, 'type': 'project'})
            self.assertEqual(len(first.context['results']), 10)
            self.assertEqual(first.context['next_url'], '')
            self.assertNotContains(first, 'page=2')
            ProjectPage.objects.create(header_title_en=f'{query} final')
            first = self.client.get(url, {'q': query, 'type': 'project'})
            self.assertEqual(len(first.context['results']), 10)
            self.assertContains(first, 'type=project&amp;page=2')
            second = self.client.get(url + first.context['next_url'])
            result, = second.context['results']
            self.assertNotIn(result['url'], [item['url'] for item in first.context['results']])
            self.client.get(result['click_url'], follow=True)
        self.assertEqual(SearchQueryLog.objects.count(), 2)
        click = SearchResultClick.objects.get()
        self.assertEqual(click.position, 11)
        self.assertEqual(click.search.result_count, 11)
        self.assertEqual(PageVisit.objects.get(search_click=click).path, result['url'])

    def test_panel_search_history_uses_ten_rows(self):
        self.client.force_login(get_user_model().objects.create_user(username='history-staff', is_staff=True))
        SearchQueryLog.objects.bulk_create([
            SearchQueryLog(query=f'pagination {n}', normalized_query=f'pagination {n}', result_count=1, language='uz')
            for n in range(11)
        ])
        url = reverse('panel_search_analytics')
        first = self.client.get(url, {'view': 'history', 'language': 'uz', 'q': 'pagination'})
        self.assertEqual(len(first.context['page_obj']), 10)
        self.assertContains(first, 'view=history&amp;language=uz&amp;q=pagination&amp;page=2')
        second = self.client.get(url, {'view': 'history', 'language': 'uz', 'q': 'pagination', 'page': 2})
        self.assertEqual(len(second.context['page_obj']), 1)

    def test_visits_aggregate_and_drilldown_use_ten_rows_and_keep_filters(self):
        self.client.force_login(get_user_model().objects.create_user(username='visits-staff', is_staff=True))
        with override('uz'):
            url = reverse('panel_search_analytics')
        target = '/uz/pagination-visit-00/'
        for drilldown in (False, True):
            with self.subTest(drilldown=drilldown):
                PageVisit.objects.all().delete()
                query = {'view': 'visits', 'language': 'uz', 'q': 'pagination-visit'}
                if drilldown:
                    query['path'] = target

                for n in range(11):
                    if n == 10:
                        response = self.client.get(url, query)
                        self.assertEqual(len(response.context['page_obj']), 10)
                        self.assertNotContains(response, 'page=2')
                    PageVisit.objects.create(
                        path=target if drilldown else f'/uz/pagination-visit-{n:02d}/',
                        route='test', language='uz', visitor_id=uuid4(),
                    )
                PageVisit.objects.create(path=target, route='test', language='en', visitor_id=uuid4())
                first = self.client.get(url, query)
                self.assertEqual(len(first.context['page_obj']), 10)
                link = 'view=visits&amp;language=uz&amp;q=pagination-visit'
                if drilldown:
                    link += '&amp;path=%2Fuz%2Fpagination-visit-00%2F'
                self.assertContains(first, link + '&amp;page=2')
                second = self.client.get(url, {**query, 'page': 2})
                row, = second.context['page_obj']
                self.assertNotIn(row, first.context['page_obj'])
                self.assertEqual(second.context['path'], target if drilldown else '')
