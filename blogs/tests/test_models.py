from blogs.models import Post
from model_bakery import baker
from core.testing import TempMediaTestCase, make_image
from accounts.models import CustomUser

class TestPostModel(TempMediaTestCase):
    def setUp(self):
        self.post = baker.make(Post, title='test title')

    def test_str(self):
        self.assertEqual(str(self.post), 'test title')

    def test_image_is_uploaded_to_posts_folder(self):
        self.post.image = make_image()
        self.post.save()
        self.post.refresh_from_db()
        self.assertTrue(self.post.image.name.startswith('posts/'))
        self.assertTrue(self.post.image.storage.exists(self.post.image.name))

    def test_author_related_name(self):
        user = CustomUser.objects.create_user(username='test', password='23fffffff')
        self.post.author = user
        self.post.save()
        self.assertIn(self.post, user.posts.all())

    def test_slug_is_generated_from_title(self):
        self.assertEqual(self.post.slug, 'test-title')

    def test_slug_transliterates_persian_title(self):
        self.post.title = 'پست من'
        self.post.save()
        self.post.refresh_from_db()
        self.assertEqual(self.post.slug, 'pst-mn')

    def test_saving_without_changing_title_keeps_slug(self):
        self.post.title = 'chanGed Title'
        self.post.save()
        self.post.refresh_from_db()
        self.assertEqual(self.post.slug, 'changed-title')

    def test_slug_does_not_change_on_post_update(self):
        self.post.content = 'test content'
        self.post.save()
        self.post.refresh_from_db()
        self.assertEqual(self.post.slug, 'test-title')

    def test_replacing_image_deletes_old_image(self):
        self.post.image = make_image('old_image')
        self.post.save()
        self.assertTrue(self.post.image.storage.exists('posts/old_image'))
        self.post.image = make_image('new_image')
        self.post.save()
        self.post.refresh_from_db()
        self.assertEqual(self.post.image.name, 'posts/new_image')
        self.assertFalse(self.post.image.storage.exists('posts/old_image'))
        self.assertTrue(self.post.image.storage.exists('posts/new_image'))

    def test_saving_without_changing_image_keeps_image(self):
        self.post.image = make_image()
        self.post.save()
        image_name = self.post.image.name
        self.post.content = 'updated content'
        self.post.save()
        self.post.refresh_from_db()
        self.assertEqual(self.post.image.name, image_name)
        self.assertTrue(self.post.image.storage.exists(image_name))

    def test_saving_new_post_does_not_fail_when_no_existing_record(self):
        new_post = baker.make(Post, title='New post title')
        self.assertIsNotNone(new_post.pk)
