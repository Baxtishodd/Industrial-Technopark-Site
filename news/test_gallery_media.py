from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils.translation import override
from django.contrib.auth import get_user_model
from core.panel_forms import AlbumForm, AlbumVideoFormSet

from core.panel_forms import AlbumVideoForm
from news.models import Album, AlbumVideo, validate_video_size, youtube_video_id


class GalleryValidationTests(SimpleTestCase):
    def test_youtube_urls(self):
        for url in ('https://youtu.be/abcdefghijk', 'https://www.youtube.com/watch?v=abcdefghijk', 'https://youtube.com/shorts/abcdefghijk'):
            self.assertEqual(youtube_video_id(url), 'abcdefghijk')
        for url in ('https://youtube.com.evil.test/watch?v=abcdefghijk', 'https://youtu.be/not-valid', 'javascript:abcdefghijk'):
            self.assertIsNone(youtube_video_id(url))

    def test_video_size(self):
        class File:
            size = 100 * 1024 * 1024
        validate_video_size(File())
        File.size += 1
        with self.assertRaises(ValidationError):
            validate_video_size(File())

    def test_video_file_validation(self):
        form = AlbumVideoForm(data={'order': 0}, files={'video': SimpleUploadedFile('test.mp4', b'not a valid video')})
        self.assertFalse(form.is_valid())
        self.assertIn('video', form.errors)

    def test_youtube_and_file_are_mutually_exclusive(self):
        form = AlbumVideoForm(data={'order': 0, 'youtube_url': 'https://youtu.be/abcdefghijk'}, files={'video': SimpleUploadedFile('test.mp4', b'\x00\x00\x00\x18ftypisom')})
        self.assertFalse(form.is_valid())


class GalleryDisplayTests(TestCase):
    def test_album_displays_youtube_safely(self):
        album = Album.objects.create(title_uz='Albom', title_ru='Альбом', title_en='Album', cover='gallery/example.jpg', published_at='2026-01-01')
        AlbumVideo.objects.create(album=album, youtube_url='https://youtu.be/abcdefghijk', title='Video')
        response = self.client.get(reverse('gallery_detail', args=[album.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-youtube-id="abcdefghijk"')
        self.assertNotContains(response, 'data-filter=')

    def test_mixed_album_groups_videos_before_photos(self):
        album = Album.objects.create(title_uz='Albom', title_ru='Альбом', title_en='Album',
                                     cover='gallery/example.jpg', published_at='2026-01-01')
        album.images.create(image='gallery/photo.jpg', order=1)
        album.videos.create(video='gallery/clip.mp4', order=3)
        album.videos.create(youtube_url='https://youtu.be/abcdefghijk', order=2)
        response = self.client.get(reverse('gallery_detail', args=[album.pk]))
        self.assertContains(response, 'data-filter=', count=3)
        html = response.content.decode()
        self.assertLess(html.index('data-youtube-id='), html.index('data-video='))
        self.assertLess(html.index('data-video='), html.index('data-photo='))


class AlbumLanguageTests(TestCase):
    def setUp(self):
        self.album = Album.objects.create(title_uz='Albom', title_ru='Альбом', title_en='Album',
                                          cover='gallery/example.jpg', published_at='2026-01-01')

    def test_translated_urls_and_uz_fallback(self):
        clip = self.album.videos.create(youtube_url='https://youtu.be/abcdefghijk',
                                        youtube_url_ru='https://youtu.be/12345678901')
        for lang, expected in [('uz', 'abcdefghijk'), ('ru', '12345678901'), ('en', 'abcdefghijk')]:
            with override(lang):
                response = self.client.get(self.album.get_absolute_url())
                self.assertContains(response, f'data-youtube-id="{expected}"')
                self.assertContains(response, 'VideoObject')
        clip.youtube_url_en = 'https://youtu.be/99887766554'
        with override('en'):
            self.assertEqual(clip.youtube_id, '99887766554')

    def test_reject_missing_uz_or_invalid_translation(self):
        for data in [{'youtube_url_ru': 'https://youtu.be/12345678901'},
                     {'youtube_url': 'https://youtu.be/12345678901', 'youtube_url_en': 'https://invalid.example/'}]:
            self.assertFalse(AlbumVideoForm(data={'order': 0, **data}).is_valid())

    def test_multiple_videos(self):
        data = {'videos-TOTAL_FORMS': '2', 'videos-INITIAL_FORMS': '0'}
        for i in range(2):
            data[f'videos-{i}-order'] = i
            data[f'videos-{i}-youtube_url'] = f'https://youtu.be/abcdefghij{i}'
        forms = AlbumVideoFormSet(data, prefix='videos', instance=self.album)
        self.assertTrue(forms.is_valid(), forms.errors)
        forms.save()
        self.assertEqual(self.album.videos.count(), 2)

    def test_cover_from_existing_photo(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        with self.settings(MEDIA_ROOT=folder.name):
            self.check_uploaded_cover()

    def check_uploaded_cover(self):
        buffer = BytesIO()
        Image.new('RGB', (1024, 576)).save(buffer, 'JPEG')
        photo = self.album.images.create(image=SimpleUploadedFile('chosen.jpg', buffer.getvalue()))
        preview = self.client.get(reverse('album_thumb', args=['photo', photo.pk, 480]))
        self.assertEqual(preview['Content-Type'], 'image/webp')
        self.assertEqual(Image.open(BytesIO(preview.content)).size, (480, 270))
        form = AlbumForm(instance=self.album, data={'existing_cover': photo.pk, 'published_at': '2026-01-01',
                         'title_uz': 'A', 'title_ru': 'B', 'title_en': 'C'})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().cover.name, photo.image.name)

    def test_editors(self):
        self.client.force_login(get_user_model().objects.create_superuser(username='test'))
        for path in (reverse('admin:news_album_add'), reverse('panel_resource_create', args=['albums'])):
            response = self.client.get(path)
            self.assertNotContains(response, 'videos-0-youtube_url_ru')
            self.assertContains(response, 'videos-__prefix__-youtube_url_ru')
            self.assertContains(response, 'videos-__prefix__-youtube_url_en')
            self.assertContains(response, 'album-editor')
