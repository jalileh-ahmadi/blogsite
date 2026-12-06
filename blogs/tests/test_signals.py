from core.testing import TempMediaTestCase, make_user, make_post


class DeletePostImageTest(TempMediaTestCase):
    def setUp(self):
        self.user = make_user('user')
        self.post = make_post(self.user, 'post4')
        self.image_name = self.post.image.name
        self.storage = self.post.image.storage

    def test_deleting_post_removes_image_file(self):
        self.assertTrue(self.storage.exists(self.image_name))
        self.post.delete()
        self.assertFalse(self.storage.exists(self.image_name))

    def test_signal_only_removes_deleted_post_image(self):
        other_post = make_post(self.user, 'other_post')
        self.post.delete()
        self.assertFalse(self.storage.exists(self.image_name))
        self.assertTrue(self.storage.exists(other_post.image.name))
