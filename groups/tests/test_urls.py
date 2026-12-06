from django.test import  SimpleTestCase
from django.urls import  reverse, resolve
from groups import views


class TestUrls(SimpleTestCase):
    def test_groups_list_url(self):
        url = reverse('groups:groups_list')
        self.assertEqual(resolve(url).func.view_class, views.GroupsList)

    def test_toggle_group_membership_url(self):
        url = reverse('groups:toggle_group_membership', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func, views.toggle_group_membership)

    def test_user_groups_list_url(self):
        url = reverse('groups:user_groups_list')
        self.assertEqual(resolve(url).func.view_class, views.UserGroupsList)

    def test_members_list_url(self):
        url = reverse('groups:members_list', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func, views.members_list)

    def test_delete_group_url(self):
        url = reverse('groups:delete_group', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func, views.delete_group)

    def test_edit_group_url(self):
        url = reverse('groups:edit_group', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func.view_class, views.EditGroup)

    def test_search_user_url(self):
        url = reverse('groups:search_user')
        self.assertEqual(resolve(url).func, views.search_user)

    def test_add_user_to_group_url(self):
        url = reverse('groups:add_user_to_group', kwargs={'group_id': 1})
        self.assertEqual(resolve(url).func, views.add_user_to_group)

    def test_search_member_url(self):
        url = reverse('groups:search_member', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func, views.search_member)

    def test_remove_member_url(self):
        url = reverse('groups:remove_member', kwargs={'pk': 1})
        self.assertEqual(resolve(url).func, views.remove_member)

    def test_create_group_url(self):
        url = reverse('groups:create_group')
        self.assertEqual(resolve(url).func.view_class, views.CreateGroup)