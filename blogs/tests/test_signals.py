from core.testing import TempMediaTestCase, make_image
from blogs.models import Post
from accounts.models import CustomUser


class DeletePostImageTest(TempMediaTestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(username='kevin', password='1234dddd')
        self.post = Post.objects.create(title='my post', author=self.user, image=make_image('post_image.png'))
        self.image_name = self.post.image.name
        self.storage = self.post.image.storage

    def test_deleting_post_removes_image_file(self):
        self.assertTrue(self.storage.exists(self.image_name))
        self.post.delete()
        self.assertFalse(self.storage.exists(self.image_name))

    def test_signal_only_removes_deleted_post_image(self):
        Post.objects.create(title='new post', author=self.user, image=make_image('new_image.png'))
        self.post.delete()
        self.assertFalse(self.storage.exists(self.image_name))
        self.assertTrue(self.storage.exists('posts/new_image.png'))

    def test_queryset_delete_removes_image_files(self):
        new_post = Post.objects.create(title='new post', author=self.user, image=make_image('new_image.png'))
        new_post_image_name = new_post.image.name
        Post.objects.all().delete()
        self.assertFalse(self.storage.exists(self.image_name))
        self.assertFalse(self.storage.exists(new_post_image_name))

    def test_deleting_author_removes_post_images(self):
        self.user.delete()
        self.assertFalse(self.storage.exists(self.image_name))

    def test_deleting_post_without_image_does_not_raise(self):
        self.post.image = ''
        try:
            self.post.delete()
        except Exception as exc:
            self.fail(f"Deleting a post without an image raised {exc!r}")
