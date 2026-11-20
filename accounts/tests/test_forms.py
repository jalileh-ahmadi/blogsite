import tempfile
from accounts.forms import SignUpForm, UserEditForm
from model_bakery import baker
from accounts.models import CustomUser
from django.test import TestCase, override_settings
from PIL import Image
import shutil
import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import FileInput


class TestSignUpForm(TestCase):
    @classmethod
    def setUpTestData(cls):
        baker.make(CustomUser, username='kev345')

    def test_validate_data(self):
        form = SignUpForm(
            data={
                'first_name': 'kevin',
                'last_name': 'kev',
                'username': 'kev123',
                'email': 'kevin123@gmail.com',
                'password1': '123fffggg@',
                'password2': '123fffggg@'
            }
        )
        self.assertTrue(form.is_valid())

    def test_unmatched_password(self):
        form = SignUpForm(
            data={
                'first_name': 'kevin',
                'last_name': 'kev',
                'username': 'kev123',
                'email': 'kevin123@gmail.com',
                'password1': '123fffggg',
                'password2': '123fffggg@'
            }
        )
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 1)
        self.assertTrue(form.has_error)

    def test_empty_data(self):
        form = SignUpForm(data={})
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 6)
        self.assertTrue(form.has_error)

    def test_duplicate_username(self):
        form = SignUpForm(
            data={
                'first_name': 'kevin',
                'last_name': 'kev',
                'username': 'kev345',
                'email': 'kevin123@gmail.com',
                'password1': '123fffggg@',
                'password2': '123fffggg@'
            }
        )
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 1)
        self.assertTrue(form.has_error('username'))


TEMP_MEDIA_ROOT = tempfile.mkdtemp()

def make_image(name='test.png'):
    buffer = io.BytesIO()
    Image.new('RGB', size=(100, 100), color=255).save(buffer, format='PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class TestUserEditForm(TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = baker.make(CustomUser, username='kev345', first_name='kevin', last_name='kev')

    def test_fields(self):
        self.assertEqual(
            list(UserEditForm().fields),
            ['profile_image','first_name', 'last_name','username', 'email', 'allow_group_invites', 'bio']
        )

    def test_profile_image_file_input(self):
        self.assertIsInstance(UserEditForm().fields['profile_image'].widget, FileInput)

    def test_valid_update(self):
        form = UserEditForm(
            data={'username':'jak123', 'first_name':'jak', "bio":'hi'},
            instance=self.user
        )
        self.assertTrue(form.is_valid())
        self.user = form.save()
        self.assertEqual(self.user.first_name, 'jak')
        self.assertEqual(self.user.bio, 'hi')
        self.assertEqual(self.user.username, 'jak123')

    def test_bio_is_optional(self):
        form = UserEditForm(
            data={'username': self.user.username, "bio": ''},
            instance=self.user
        )
        self.assertTrue(form.is_valid())
        self.user = form.save()
        self.assertEqual(self.user.bio, '')

    def test_valid_upload_profile_image(self):
        form = UserEditForm(
            data={'username':self.user.username},
            files={'profile_image': make_image()},
            instance=self.user
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.user = form.save()
        self.assertEqual(self.user.profile_image.name, 'profiles/test.png')
        self.assertTrue(self.user.profile_image.storage.exists('profiles/test.png'))

    def test_invalid_upload_profile_image(self):
        image = SimpleUploadedFile('invalid.png', b'not image', 'image/png')
        form = UserEditForm(
            data={'username': self.user.username},
            files={'profile_image': image},
            instance=self.user
        )
        self.assertFalse(form.is_valid(), form.errors)
        self.assertEqual(len(form.errors), 1)
        self.assertIn('profile_image', form.errors)

    def test_invalid_email(self):
        form = UserEditForm(
            data={'username': self.user.username, 'email':'kkk'},
            instance=self.user
        )
        self.assertFalse(form.is_valid(), form.errors)
        self.assertEqual(len(form.errors), 1)
        self.assertIn('email', form.errors)

    def test_username_required(self):
        form = UserEditForm(data={}, instance=self.user)
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 1)
        self.assertIn('username', form.errors)

    def test_duplicate_username_rejected(self):
        user2 = baker.make(CustomUser, username='kev123')
        form = UserEditForm(data={'username':'kev123'}, instance=self.user)
        self.assertFalse(form.is_valid())
        self.assertEqual(len(form.errors), 1)
        self.assertIn('username', form.errors)
