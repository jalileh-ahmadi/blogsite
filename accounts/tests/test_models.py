from model_bakery import baker
from accounts.models import CustomUser
from core.testing import make_image, TempMediaTestCase


DEFAULT_IMAGE = 'profiles/default_profile.png'


class TestCustomModel(TempMediaTestCase):

    def setUp(self):
        self.user = baker.make(CustomUser, username='sam')
        self.storage = self.user.profile_image.storage
        self.storage.save(DEFAULT_IMAGE, make_image('default_profile.png'))

    def test_str(self):
        self.assertEqual(str(self.user), 'sam')

    def test_default_allow_group_invites(self):
        user = CustomUser.objects.create_user(username='ali', password='pass12345')
        self.assertTrue(user.allow_group_invites)

    def test_save_new_user(self):
        user = CustomUser.objects.create_user(username='ali', password='pass12345')
        self.assertIsNotNone(user.pk)

    def test_new_user_gets_default_profile_image(self):
        self.assertEqual(self.user.profile_image.name, DEFAULT_IMAGE)
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))

    def test_new_profile_image_does_not_remove_default_image(self):
        self.user.profile_image = make_image()
        self.user.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.profile_image.name, 'profiles/test.png')
        self.assertTrue(self.storage.exists(self.user.profile_image.name))
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.storage.delete('profiles/test.png')

    def test_old_profile_image_is_deleted_when_changed(self):
        self.user.profile_image = make_image('old_profile.png')
        self.user.save()
        self.user.refresh_from_db()
        self.user.profile_image = make_image('new_profile.png')
        self.user.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.profile_image.name, 'profiles/new_profile.png')
        self.assertTrue(self.storage.exists(self.user.profile_image.name))
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertFalse(self.storage.exists('profiles/old_profile.png'))
        self.storage.delete('profiles/new_profile.png')

    def test_resaving_unchanged_default_image_keeps_file(self):
        self.user.username = 'jak'
        self.user.save()
        self.user.refresh_from_db()
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertEqual(self.user.profile_image.name, DEFAULT_IMAGE)

    def test_resaving_unchanged_custom_image_keeps_file(self):
        self.user.profile_image = make_image('avatar.png')
        self.user.save()
        self.user.refresh_from_db()
        self.user.username = 'jak'
        self.user.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.profile_image.name, 'profiles/avatar.png')
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertTrue(self.storage.exists(self.user.profile_image.name))
        self.storage.delete('profiles/avatar.png')

    def test_clearing_image_deletes_old_and_restores_default(self):
        self.user.profile_image = make_image('profile.png')
        self.user.profile_image = None
        self.user.save()
        self.user.refresh_from_db()
        self.assertTrue(self.storage.exists(DEFAULT_IMAGE))
        self.assertEqual(self.user.profile_image.name, DEFAULT_IMAGE)
        self.assertFalse(self.storage.exists('profiles/profile.png'))

