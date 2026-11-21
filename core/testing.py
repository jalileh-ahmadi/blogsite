import shutil
from PIL import Image
import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
import tempfile
from django.urls import reverse
from accounts.models import CustomUser


def make_image(name='test.png'):
    buffer = io.BytesIO()
    Image.new('RGB', size=(100, 100), color=255).save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

class TempMediaTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp_media = tempfile.mkdtemp()
        cls._media_override = override_settings(MEDIA_ROOT=cls._temp_media)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._temp_media, ignore_errors=True)


class LoginRequiredTestMixin:
    url = None
    def setUp(self):
        super().setUp()
        self.login_url = reverse('accounts:login')
        self.user = CustomUser.objects.create_user(username='test', password='23fffffff', email='test@gmail.com')
        self.client.force_login(self.user)

    def test_get_without_login_redirects_to_login(self):
        self.assertIsNotNone(self.url, "Set `url` on the test class")
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{self.login_url}?next={self.url}')
