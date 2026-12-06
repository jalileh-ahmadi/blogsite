from core.testing import TempMediaTestCase,make_image, make_user
from groups.models import Group

class TestGroupModel(TempMediaTestCase):
    def setUp(self):
        self.admin = make_user('admin')
        self.user = make_user('user')
        self.group = Group.objects.create(name='test group name', image=make_image('group.png'), admin=self.admin)

    def test_str(self):
        self.assertEqual(str(self.group), 'test group name')

    def test_image_is_uploaded_to_groups_folder(self):
        self.assertTrue(self.group.image.name.startswith('groups/'))
        self.assertTrue(self.group.image.storage.exists(self.group.image.name))

    def test_user_related_name(self):
        self.group.members.add(self.user)
        self.assertIn(self.group, self.user.group_memberships.all())

    def test_admin_related_name(self):
        self.assertIn(self.group, self.admin.admin_groups.all())

    def test_admin_added_to_members_on_create(self):
        self.assertIn(self.admin, self.group.members.all())

    def test_admin_not_re_added_on_update(self):
        self.group.name = 'updated group name'
        self.group.save()
        self.group.refresh_from_db()
        self.assertEqual(self.group.members.filter(id=self.admin.id).count(), 1)

    def test_image_kept_when_unchanged(self):
        image_name = self.group.image.name
        self.group.name = 'updated group name'
        self.group.save()
        self.group.refresh_from_db()
        self.assertTrue(self.group.image.storage.exists(image_name))
        self.assertEqual(self.group.image.name, image_name)

    def test_old_image_deleted_when_image_changes(self):
        image_name = self.group.image.name
        self.assertTrue(self.group.image.storage.exists(image_name))
        self.group.image = make_image('new_group_image.png')
        self.group.save()
        self.group.refresh_from_db()
        self.assertTrue(self.group.image.storage.exists(self.group.image.name))
        self.assertEqual(self.group.image.name, 'groups/new_group_image.png')
        self.assertFalse(self.group.image.storage.exists(image_name))

    def test_saving_new_group_does_not_fail_when_no_existing_group(self):
        group = Group.objects.create(name='new group name', admin=self.admin)
        self.assertIsNotNone(group.pk)

