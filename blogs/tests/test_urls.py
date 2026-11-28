from django.test import SimpleTestCase
from django.urls import reverse, resolve
from blogs import views


class TestUrls(SimpleTestCase):
    def test_home_url(self):
        url = reverse('blogs:home')
        self.assertEqual(resolve(url).func.view_class, views.Home)

    def test_user_blog_url(self):
        url = reverse('blogs:user_blog', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func.view_class, views.UserBlog)

    def test_create_post_url(self):
        url = reverse('blogs:create_post')
        self.assertEqual(resolve(url).func.view_class, views.CreatePost)

    def test_post_detail_url(self):
        url = reverse('blogs:post_detail', kwargs={'pk': 1, 'slug': 'test-post'})
        self.assertEqual(resolve(url).func.view_class, views.PostDetail)

    def test_edit_post_url(self):
        url = reverse('blogs:edit_post', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func.view_class, views.EditPost)

    def test_delete_post_url(self):
        url = reverse('blogs:delete_post', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func.view_class, views.DeletePost)