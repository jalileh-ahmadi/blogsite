from django.test import TestCase, override_settings
from django.urls import reverse
from accounts.models import CustomUser
import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
import io
import shutil

def make_image(name='test.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (100, 100), color=255).save(buffer, 'PNG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/png')

TEMP_MEDIA_ROOT = tempfile.mkdtemp()

class LogoutViewTest(TestCase):
    def test_logout(self):
        CustomUser.objects.create_user(username='test', password='1234')
        self.client.login(username='test', password='1234')
        response = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')
        self.assertNotIn('_auth_user_id', self.client.session)


class SignUpViewTest(TestCase):

    def setUp(self):
        self.url = reverse('accounts:sign_up')
        self.valid_data = {
            'username': 'test',
            'password1': '1234dddd',
            'password2': '1234dddd',
            'email': 'test@gmail.com',
            'first_name': 'testFname',
            'last_name': 'testLname',
        }

    def test_get_renders_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/register.html')

    def test_invalid_signup_does_not_create_user(self):
        response = self.client.post(self.url, data={**self.valid_data, 'password2': '23ffffff'})
        self.assertEqual(CustomUser.objects.count(), 0)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(response.status_code, 200)

    def test_valid_signup_creates_user_and_logs_in(self):
        self.client.post(self.url, data=self.valid_data)
        user = CustomUser.objects.get(username='test')
        self.assertEqual(int((self.client.session['_auth_user_id'])), user.pk)

    def test_sign_up_without_next_parameter_redirects_to_home(self):
        response = self.client.post(self.url, data=self.valid_data)
        self.assertRedirects(response, reverse('blogs:home'))

    def test_sign_up_redirects_to_safe_next_parameter(self):
        response = self.client.post(f'{self.url}?next=/search/user/', data=self.valid_data)
        self.assertRedirects(response, '/search/user/', fetch_redirect_response=False)

    def test_sign_up_redirects_to_home_with_unsafe_next_parameter(self):
        response = self.client.post(f'{self.url}?naxt=https://unsafe.com', data=self.valid_data)
        self.assertRedirects(response, reverse('blogs:home'))


class LoginViewTest(TestCase):

    def setUp(self):
        self.user = CustomUser.objects.create_user(username='test', password='23fffffff')
        self.url = reverse('accounts:login')
        self.user_data = {'username': 'test', 'password': '23fffffff'}

    def test_get_renders_login_template(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/login.html')

    def test_login_fails_with_invalid_credentials(self):
        response = self.client.post(self.url, data={'username': 'not_test', 'password': '23f5fffff'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertTemplateUsed(response, 'accounts/login.html')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_success_redirects_to_home(self):
        response = self.client.post(self.url, data=self.user_data)
        self.assertRedirects(response, reverse('blogs:home'))
        self.assertEqual(int((self.client.session['_auth_user_id'])), self.user.pk)

    def test_login_redirects_to_safe_next_parameter(self):
        response = self.client.post(f'{self.url}?next=/search/user/', data=self.user_data)
        self.assertRedirects(response, '/search/user/', fetch_redirect_response=False)

    def test_login_redirects_to_home_with_unsafe_next_parameter(self):
        response = self.client.post(f'{self.url}?naxt=https://unsafe.com', data=self.user_data)
        self.assertRedirects(response, reverse('blogs:home'))

    def test_authenticated_user_is_redirected_away_from_login(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)


class UserEditViewTest(TestCase):
    def setUp(self):
        self.url = reverse('accounts:edit')
        self.login_url = reverse('accounts:login')
        self.user = CustomUser.objects.create_user(username='test', password='23fffffff', email='test@gmail.com')
        self.client.force_login(self.user)
        self.other = CustomUser.objects.create_user(username='kevin', password='2323fffff', email='kevin@gmail.com')

    def test_get_without_login_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, f'{self.login_url}?next={self.url}')

    def test_get_renders_form_for_current_user(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/edit.html')
        self.assertEqual(response.context['object'], self.user)

    def test_valid_data_updates_current_user(self):
        response = self.client.post(self.url, data={'username': 'test', 'bio': 'test bio'})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.user.bio, 'test bio')
        self.assertEqual(self.other.bio, None)

    def test_invalid_data_does_not_update_current_user(self):
        response = self.client.post(self.url, data={'username': 'test', 'email': 'invalidEmail@'})
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.user.email, 'test@gmail.com')
        self.assertEqual(self.other.email, 'kevin@gmail.com')

    def test_valid_edit_redirects_to_home(self):
        response = self.client.post(self.url, data={'username': 'test', 'bio': 'test bio'})
        self.assertRedirects(response, reverse('blogs:home'))


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class DeleteImageViewTest(TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.default_image = 'profiles/default_profile.png'
        self.url = reverse('accounts:delete_image')
        self.user = CustomUser.objects.create_user(username='test', password='23fffffff')
        self.user.profile_image.storage.save(self.default_image, make_image('default_profile.png'))
        self.client.force_login(self.user)

    def test_requires_login(self):
        self.client.logout()
        login_url = reverse('accounts:login')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, f'{login_url}?next={self.url}')

    def test_get_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_default_image_is_not_deleted(self):
        print(self.user.profile_image)
        self.user.refresh_from_db()
        response = self.client.post(self.url)
        self.assertEqual(response.json()['response'], 'default_image')
        self.assertEqual(self.user.profile_image , self.default_image)
        self.assertTrue(self.user.profile_image.storage.exists(self.default_image))

    def test_custom_image_is_deleted(self):
        self.user.profile_image.save('custom.png', make_image('custum.png'))
        self.assertTrue(self.user.profile_image.storage.exists('profiles/custom.png'))
        response = self.client.post(self.url)
        self.user.refresh_from_db()
        self.assertEqual(response.json()['response'], 'success')
        self.assertFalse(self.user.profile_image.storage.exists('profiles/custom.png'))
        self.assertTrue(self.user.profile_image.storage.exists(self.default_image))
        self.assertEqual(self.user.profile_image , self.default_image)
