from datetime import date

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.translation import override

from .models import News, NewsCategory


@override_settings(SECURE_SSL_REDIRECT=False)
class NewsCategoryLanguageTests(TestCase):
    def test_category_filters_and_badges_use_the_page_language(self):
        article = News.objects.create(
            category=NewsCategory.PRESS_RELEASE,
            title_uz='Sinov xabari',
            title_ru='Тестовый материал',
            title_en='Test article',
            published_at=date(2026, 1, 1),
        )
        translations = {
            'uz': ['Yangiliklar', 'Tadbirlar', 'Press-relizlar', 'Hisobotlar'],
            'ru': ['Новости', 'События', 'Пресс-релизы', 'Отчёты'],
            'en': ['News', 'Events', 'Press-reliz', 'Reports'],
        }

        for language, labels in translations.items():
            with self.subTest(language=language), override(language):
                listing = self.client.get(reverse('news_list'), {'category': 'press_release'})
                self.assertEqual([str(label) for _, label in listing.context['categories']], labels)
                self.assertEqual(list(listing.context['news_list']), [article])
                self.assertContains(listing, 'href="?category=press_release"')
                self.assertContains(listing, f'<span class="badge bg-primary text-uppercase" style="font-size:11px;">{labels[2]}</span>', html=True)

                detail = self.client.get(article.get_absolute_url())
                self.assertContains(detail, f'<span class="badge bg-primary text-uppercase">{labels[2]}</span>', html=True)
