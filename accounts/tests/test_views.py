from django.test import TestCase
from django.urls import reverse
from accounts.models import CustomUser
from core.testing import make_image, TempMediaTestCase, LoginRequiredTestMixin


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


class UserEditViewTest(LoginRequiredTestMixin, TestCase):

    def get_url(self):
        return reverse('accounts:edit')

    def setUp(self):
        super().setUp()
        self.other = CustomUser.objects.create_user(username='kevin', password='2323fffff', email='kevin@gmail.com')

    def test_get_renders_form_for_current_user(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/edit.html')
        self.assertEqual(response.context['object'], self.user)

    def test_valid_data_updates_current_user(self):
        response = self.client.post(self.get_url(), data={'username': 'test', 'bio': 'test bio'})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.user.bio, 'test bio')
        self.assertEqual(self.other.bio, None)

    def test_invalid_data_does_not_update_current_user(self):
        response = self.client.post(self.get_url(), data={'username': 'test', 'email': 'invalidEmail@'})
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.user.email, 'test@gmail.com')
        self.assertEqual(self.other.email, 'kevin@gmail.com')

    def test_valid_edit_redirects_to_home(self):
        response = self.client.post(self.get_url(), data={'username': 'test', 'bio': 'test bio'})
        self.assertRedirects(response, reverse('blogs:home'))


class DeleteImageViewTest(LoginRequiredTestMixin, TempMediaTestCase):

    def get_url(self):
        return reverse('accounts:delete_image')

    def setUp(self):
        super().setUp()
        self.default_image = 'profiles/default_profile.png'
        self.user.profile_image.storage.save(self.default_image, make_image('default_profile.png'))

    def test_get_not_allowed(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 405)

    def test_default_image_is_not_deleted(self):
        print(self.user.profile_image)
        self.user.refresh_from_db()
        response = self.client.post(self.get_url())
        self.assertEqual(response.json()['response'], 'default_image')
        self.assertEqual(self.user.profile_image , self.default_image)
        self.assertTrue(self.user.profile_image.storage.exists(self.default_image))

    def test_custom_image_is_deleted(self):
        self.user.profile_image.save('custom.png', make_image('custum.png'))
        self.assertTrue(self.user.profile_image.storage.exists('profiles/custom.png'))
        response = self.client.post(self.get_url())
        self.user.refresh_from_db()
        self.assertEqual(response.json()['response'], 'success')
        self.assertFalse(self.user.profile_image.storage.exists('profiles/custom.png'))
        self.assertTrue(self.user.profile_image.storage.exists(self.default_image))
        self.assertEqual(self.user.profile_image , self.default_image)
