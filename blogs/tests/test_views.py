from core.testing import LoginRequiredTestMixin, TempMediaTestCase, make_post, make_group, make_image
from accounts.models import CustomUser
from model_bakery import baker
from django.urls import reverse
from blogs.models import Post


class TestHomeView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('blogs:home')

    @classmethod
    def setUpTestData(cls):
        cls.other = baker.make(CustomUser, username='other')
        cls.stranger = baker.make(CustomUser, username='stranger')

    def test_shows_posts_from_users_in_shared_group(self):
        make_group(admin=self.other, members=(self.user,))
        user_post = make_post(self.user)
        other_post = make_post(self.other)
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        posts = response.context['post_list']
        self.assertEqual(posts.count(), 2)
        self.assertIn(other_post, posts)
        self.assertIn(user_post, posts)

    def hides_posts_from_users_without_shared_group(self):
        make_group(admin=self.other, members=(self.user,), name='shared group')
        make_group(admin=self.stranger, name='not shared group')
        hidden_post = make_post(self.stranger)
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        posts = response.context['post_list']
        self.assertNotIn(hidden_post, posts)

    def test_shows_own_posts_when_in_own_group(self):
        make_group(admin=self.user)
        user_post = make_post(self.user)
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        posts = response.context['post_list']
        self.assertIn(user_post, posts)

    def test_no_duplicate_posts_when_sharing_multiple_groups(self):
        make_group(admin=self.other, members=(self.user,), name='shared group1')
        make_group(admin=self.other, members=(self.user,), name='shared group2')
        make_post(self.other)
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        posts = response.context['post_list']
        self.assertEqual(posts.count(), 1)


    def test_no_posts_when_user_has_no_groups(self):
        make_post(self.user)
        response = self.client.get(self.get_url())
        self.assertEqual(response.context['post_list'].count(), 0)

    def test_pagination(self):
        make_group(admin=self.user)
        for i in range(7):
            make_post(self.user, title=f'post {i}')
        page1 = self.client.get(self.get_url())
        page2 = self.client.get(self.get_url(), {'page':2})
        self.assertEqual(page1.context['post_list'].count(), 6)
        self.assertEqual(page2.context['post_list'].count(), 1)


class TestUserBlogView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        if pk is None:
            pk = self.user.pk
        return reverse('blogs:user_blog', kwargs={'pk': pk})

    def test_lists_only_that_user_posts(self):
        user2 = baker.make(CustomUser, username='other')
        mine = make_post(self.user, title='post1')
        user2_post = make_post(user2, title='post2')
        response = self.client.get(self.get_url(user2.pk))
        posts = response.context['post_list']
        self.assertTemplateUsed(response, 'blogs/user_post.html')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(posts.count(), 1)
        self.assertIn(user2_post, posts)
        self.assertNotIn(mine, posts)

    def test_unknown_user_returns_404(self):
        response = self.client.get(self.get_url(99999))
        self.assertEqual(response.status_code, 404)

    def test_context_contains_requested_user(self):
        response = self.client.get(self.get_url(self.user.pk))
        self.assertEqual(self.user, response.context['user'])

    def test_paginating(self):
        for i in range(7):
            make_post(self.user, title=f'post {i}')
        page1 = self.client.get(self.get_url(self.user.pk))
        page2 = self.client.get(self.get_url(self.user.pk), {'page':2})
        self.assertEqual(page1.context['post_list'].count(), 6)
        self.assertEqual(page2.context['post_list'].count(), 1)


class TestCreatePostView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('blogs:create_post')

    def test_get_renders_form(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blogs/create_post.html')

    def test_form_contains_expected_fields(self):
        response = self.client.get(self.get_url())
        form = response.context['form']
        self.assertEqual(set(form.fields.keys()), {'title', 'content', 'image'})

    def test_invalid_data_data_does_not_create_post(self):
        response = self.client.post(self.get_url(), {'content':'new post', 'image':make_image()})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blogs/create_post.html')
        self.assertEqual(Post.objects.count(), 0)
        self.assertTrue(response.context['form'].errors)

    def test_post_creates_post_with_current_user_as_author(self):
        response = self.client.post(self.get_url(), {'title':'new post', 'content':'new post', 'image':make_image()})
        self.assertRedirects(response, reverse('blogs:home'), fetch_redirect_response=False)
        self.assertEqual(Post.objects.count(), 1)
        post = Post.objects.get(title='new post')
        self.assertEqual(post.author, self.user)

    def test_author_cannot_be_spoofed_via_post_data(self):
        other = baker.make(CustomUser, username='other')
        self.client.post(
            self.get_url(), {'title': 'new post', 'content': 'new post', 'image': make_image(), 'author': other.pk}
        )
        post = Post.objects.get(title='new post')
        self.assertEqual(post.author, self.user)

    def test_anonymous_user_cannot_creates_post(self):
        self.client.logout()
        self.client.post(self.get_url(), {'title':'new post', 'content':'new post', 'image':make_image()})
        self.assertEqual(Post.objects.count(), 0)


class TestPostDetailView(LoginRequiredTestMixin, TempMediaTestCase):

    def get_url(self, pk=None, slug=None):
        if pk is None:
            pk = self.post.pk
        if slug is None:
            slug = self.post.slug
        return reverse('blogs:post_detail', kwargs={'pk':pk, 'slug':slug})

    def setUp(self):
        super().setUp()
        self.post = make_post(self.user, title='post1')

    def test_correct_slug_renders_page(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blogs/post_detail.html')
        self.assertEqual(response.context['post'], self.post)

    def test_wrong_slug_redirects_to_canonical_url(self):
        response = self.client.get(self.get_url(slug='wrong-slug'))
        self.assertRedirects(response, self.get_url(), fetch_redirect_response=False)

    def test_unknown_pk_returns_404(self):
        response = self.client.get(self.get_url(pk=99999))
        self.assertEqual(response.status_code, 404)


class TestEditPostView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        if pk is None:
            pk = self.post.pk
        return reverse('blogs:edit_post', kwargs={'pk':pk})

    def setUp(self):
        super().setUp()
        self.post = make_post(self.user, title='original title')

    def test_author_can_open_form(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blogs/edit_post.html')

    def test_non_author_gets_404_on_get(self):
        non_author = baker.make(CustomUser, username='non_author')
        non_author_post = make_post(non_author, title='non_author post title')
        response = self.client.get(self.get_url(non_author_post.pk))
        self.assertEqual(response.status_code, 404)

    def test_non_author_cannot_modify_post(self):
        non_author = baker.make(CustomUser, username='non_author')
        non_author_post = make_post(non_author, title='non_author post title')
        response = self.client.post(self.get_url(non_author_post.pk), {'title':'updated non_author post title','content':'updated non_author post content'})
        self.assertEqual(response.status_code, 404)
        non_author_post.refresh_from_db()
        self.assertEqual(non_author_post.title, 'non_author post title')

    def test_form_contains_expected_fields(self):
        response = self.client.get(self.get_url())
        self.assertEqual(set(response.context['form'].fields.keys()), {'title', 'content', 'image'})

    def test_author_can_update_and_is_redirected_to_detail_page(self):
        response = self.client.post(self.get_url(), {'title':'updated title','content':'updated content'})
        self.post.refresh_from_db()
        self.assertEqual(self.post.content, 'updated content')
        self.assertEqual(self.post.title, 'updated title')
        self.assertRedirects(
            response,
            reverse('blogs:post_detail', kwargs={'pk': self.post.pk, 'slug': 'updated-title'}),
            fetch_redirect_response=False
        )


class TestDeletePostView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        if pk is None:
            pk = self.post.pk
        return reverse('blogs:delete_post', kwargs={'pk':pk})

    def setUp(self):
        super().setUp()
        self.post = make_post(self.user, title='post1')

    def test_author_can_delete(self):
        response = self.client.post(self.get_url())
        self.assertRedirects(response, reverse('blogs:home'), fetch_redirect_response=False)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())


    def test_non_author_cannot_delete(self):
        non_author = baker.make(CustomUser, username='non_author')
        non_author_post = make_post(non_author, title='non author post title')
        response = self.client.post(self.get_url(non_author_post.pk))
        self.assertTrue(Post.objects.filter(pk=non_author_post.pk).exists())
        self.assertEqual(response.status_code, 404)

