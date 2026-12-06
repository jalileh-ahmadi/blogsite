import shutil
from PIL import Image
import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
import tempfile
from django.urls import reverse
from accounts.models import CustomUser
from blogs.models import Post
from groups.models import Group
from model_bakery import baker
from django.contrib.auth.views import redirect_to_login


def make_image(name='test.png'):
    buffer = io.BytesIO()
    Image.new('RGB', size=(100, 100), color=255).save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

def make_group(admin, members=(), name='Test Group'):
    group = baker.make(Group, name=name, admin=admin, image=make_image(f'{name}.png'))
    for member in members:
        group.members.add(member)
    return group

def make_user(username, with_image=False, **kwargs):
    if with_image:
        kwargs['profile_image'] = make_image(f'{username}.png')
    user = CustomUser.objects.create_user(
        username=username,
        **kwargs
    )
    return user

def make_post(user, title='test post title'):
    post = baker.make(Post, author=user, image=make_image(f'{title}.png'), title=title)
    return post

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

    def get_url(self, *args):
        raise NotImplementedError("Override `get_url()` on the test class")

    def setUp(self):
        super().setUp()
        self.login_url = reverse('accounts:login')
        self.user = CustomUser.objects.create_user(username='test', password='23fffffff', email='test@gmail.com')
        self.client.force_login(self.user)

    def test_get_without_login_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(self.get_url())
        self.assertRedirects(response, redirect_to_login(self.get_url(), self.login_url).url)
