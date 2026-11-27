from io import BytesIO
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import translation
from PIL import Image

from contact.models import ContactSubmission
from core.image_storage import optimize_image
from core.models import InvestmentOpportunity


class InvestmentTests(TestCase):
    def setUp(self):
        self.item = InvestmentOpportunity.objects.create(
            title_uz='Issiqxona', title_ru='Теплица', title_en='Greenhouse', is_active=True,
        )

    def test_active_object_is_visible_and_hidden_object_is_not(self):
        hidden = InvestmentOpportunity.objects.create(title_uz='Yashirin', title_ru='Скрыто', title_en='Hidden')
        with translation.override('en'):
            self.assertContains(self.client.get(reverse('investment_list')), 'Greenhouse')
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)

    @patch('core.views._send_telegram', return_value=(True, ''))
    def test_inquiry_contains_server_selected_object(self, send):
        response = self.client.post(self.item.get_absolute_url(), {
            'name': 'Investor', 'email': 'investor@example.com', 'message': 'Please send more information.'
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn(f'ID: {self.item.pk}', ContactSubmission.objects.latest('pk').message)

    def test_occupied_object_does_not_accept_inquiries(self):
        self.item.status = InvestmentOpportunity.Status.OCCUPIED
        self.item.save()
        self.client.post(self.item.get_absolute_url(), {'name': 'Investor', 'message': 'Please send more information.'})
        self.assertFalse(ContactSubmission.objects.exists())


class ImageOptimizationTests(TestCase):
    def test_large_jpeg_is_reduced(self):
        buffer = BytesIO()
        Image.new('RGB', (3000, 1000), 'red').save(buffer, 'JPEG', quality=100)
        source = SimpleUploadedFile('photo.jpg', buffer.getvalue(), content_type='image/jpeg')
        result = optimize_image(source)
        with Image.open(result) as image:
            self.assertLessEqual(max(image.size), 2560)
            self.assertEqual(image.format, 'JPEG')

    def test_animated_webp_is_preserved(self):
        buffer = BytesIO()
        Image.new('RGB', (4, 4), 'red').save(
            buffer, 'WEBP', save_all=True, append_images=[Image.new('RGB', (4, 4), 'blue')], duration=100, loop=0,
        )
        source = SimpleUploadedFile('animation.webp', buffer.getvalue(), content_type='image/webp')
        self.assertIs(optimize_image(source), source)
