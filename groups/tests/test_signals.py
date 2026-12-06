from core.testing import TempMediaTestCase, make_group, make_user

class TestDeletePostSignal(TempMediaTestCase):
    def setUp(self):
        self.target_group = make_group(make_user('admin'), name='target_group')
        self.image_name = self.target_group.image.name
        self.storage = self.target_group.image.storage

    def test_deleting_group_removes_image_file(self):
        self.assertTrue(self.storage.exists(self.image_name))
        self.target_group.delete()
        self.assertFalse(self.storage.exists(self.image_name))

    def test_only_removes_deleted_group_image(self):
        other_group = make_group(make_user('other'), name='other_group')
        self.target_group.delete()
        self.assertFalse(self.storage.exists(self.image_name))
        self.assertTrue(other_group.image.storage.exists(other_group.image.name))