from django.test import TestCase, override_settings
import shutil
import tempfile
from .test_models import make_image, DEFAULT_IMAGE
from accounts.models import CustomUser

TEMP_MEDIA_ROOT = tempfile.mkdtemp()

@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class DeleteAccountImageSignalTest(TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT)
        super().tearDownClass()

    def setUp(self):
        self.user = CustomUser.objects.create_user(username='test', password='1234dddd')
        self.storage = self.user.profile_image.storage
        self.storage.save(DEFAULT_IMAGE, make_image('default_profile.png'))

    def test_default_image_is_not_deleted(self):
        self.user.delete()
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))

    def test_custom_profile_image_is_deleted(self):
        self.user.profile_image = make_image('custom_profile.png')
        self.user.save()
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertTrue(self.storage.exists('profiles/custom_profile.png'))
        self.user.delete()
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertFalse(self.storage.exists('profiles/custom_profile.png'))

    def test_signal_only_removes_deleted_user_image(self):
        user2 = CustomUser.objects.create_user(username='test2', password='1234dddd')
        self.user.profile_image = make_image('test.png')
        self.user.save()
        user2.profile_image = make_image('test2.png')
        user2.save()
        self.user.delete()
        self.assertFalse(self.storage.exists('profiles/test.png'))
        self.assertTrue(self.storage.exists('profiles/test2.png'))


