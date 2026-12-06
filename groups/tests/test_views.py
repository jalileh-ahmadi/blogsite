from core.testing import TempMediaTestCase, LoginRequiredTestMixin, make_group, make_user, make_image
from django.urls import reverse
from groups.models import Group
import json


class TestGroupsListView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('groups:groups_list')

    def test_get_returns_200_and_uses_correct_template(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'groups/groups_list.html')

    def test_excludes_groups_where_current_user_is_admin(self):
        user_group = make_group(admin=self.user)
        other = make_user('other')
        make_group(admin=other)
        response = self.client.get(self.get_url())
        groups = response.context['groups']
        self.assertEqual(groups.count(), 1)
        self.assertNotIn(user_group, groups)

    def test_paginating(self):
        other = make_user('other')
        for i in range(7):
            make_group(admin=other)
        page1 = self.client.get(self.get_url())
        page2 = self.client.get(self.get_url(), {'page': 2})
        self.assertEqual(page1.context['groups'].count(), 6)
        self.assertEqual(page2.context['groups'].count(), 1)


class TestUserGroupsListView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('groups:user_groups_list')

    def test_get_returns_200_and_uses_correct_template(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'groups/user_groups_list.html')

    def test_groups_contains_only_memberships_not_administered(self):
        other = make_user('other')
        joined = make_group(admin=other, members=(self.user,))
        owned = make_group(admin=self.user)
        response = self.client.get(self.get_url())
        groups = response.context['groups']
        self.assertNotIn(owned, groups)
        self.assertIn(joined, groups)

    def test_usergroups_contains_only_administered_groups(self):
        other = make_user('other')
        joined = make_group(admin=other, members=(self.user,))
        owned = make_group(admin=self.user)
        response = self.client.get(self.get_url())
        groups = response.context['usergroups']
        self.assertNotIn(joined, groups)
        self.assertIn(owned, groups)

    def test_groups_paginated_by_three_using_page_param(self):
        other = make_user('other')
        for i in range(4):
            make_group(admin=other, members=(self.user,))
        page = self.client.get(self.get_url())
        next_page = self.client.get(self.get_url(), {'page': 2})
        self.assertEqual(page.context['groups'].count(), 3)
        self.assertEqual(next_page.context['groups'].count(), 1)

    def test_user_groups_paginated_by_three_using_page1_param(self):
        for i in range(4):
            make_group(admin=self.user)
        page1 = self.client.get(self.get_url())
        next_page1 = self.client.get(self.get_url(), {'page1': 2})
        self.assertEqual(len(page1.context['usergroups']), 3)
        self.assertEqual(len(next_page1.context['usergroups']), 1)

    def test_pagination_params_are_independent(self):
        other = make_user('other')
        for i in range(4):
            make_group(admin=self.user)
            make_group(admin=other, members=(self.user,))
        response = self.client.get(self.get_url(), {'page1': 2, 'page': 2})
        self.assertEqual(len(response.context['usergroups']), 1)
        self.assertEqual(response.context['groups'].count(), 1)
        response = self.client.get(self.get_url(), {'page1': 1, 'page': 2})
        self.assertEqual(len(response.context['usergroups']), 3)
        self.assertEqual(response.context['groups'].count(), 1)
        response = self.client.get(self.get_url(), {'page1': 2, 'page': 1})
        self.assertEqual(len(response.context['usergroups']), 1)
        self.assertEqual(response.context['groups'].count(), 3)

    def test_other_users_groups_not_shown(self):
        other = make_user('other')
        make_group(admin=other)
        response = self.client.get(self.get_url())
        self.assertEqual(len(response.context['usergroups']), 0)
        self.assertEqual(response.context['groups'].count(), 0)


class TestToggleGroupMembershipsView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:toggle_group_membership', args=[pk or self.group.pk])

    def setUp(self):
        super().setUp()
        admin = make_user('admin')
        self.group = make_group(admin=admin)

    def test_get_not_allowed(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 405)

    def test_admin_can_not_leave_own_group(self):
        own_group = make_group(admin=self.user)
        response = self.client.post(self.get_url(own_group.pk))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()['status'], 'unsuccessful')

    def test_join_to_group(self):
        self.assertNotIn(self.user, self.group.members.all())
        response = self.client.post(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.user, self.group.members.all())
        self.assertEqual(response.json(), {'status': 'successful_join'})

    def test_leave_group(self):
        self.group.members.add(self.user)
        response = self.client.post(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.user, self.group.members.all())
        self.assertEqual(response.json(), {'status': 'successful_leave'})

    def test_nonexistent_group_returns_unsuccessful(self):
        response = self.client.post(self.get_url(pk=9999))
        self.assertEqual(response.json()['status'], 'unsuccessful')


class TestMembersListView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:members_list', args=[pk or self.group.pk])

    def setUp(self):
        super().setUp()
        self.admin = make_user('admin')
        self.member= make_user('member')
        self.group = make_group(admin=self.admin, members=(self.member,))

    def test_returns_all_group_members(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        members_username = {m['username'] for m in response.json()['members']}
        self.assertEqual(set(members_username), {'admin', 'member'})

    def test_returns_correct_member_data(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        member = next(m for m in response.json()['members'] if m['username'] == 'member')
        self.assertEqual(len(member), 4)
        self.assertEqual(member['id'], self.member.id)
        self.assertEqual(member['username'], self.member.username)
        self.assertFalse(member['is_admin'])
        self.assertEqual(member['image'], self.member.profile_image.url)

    def test_identifies_group_admin_currectly(self):
        response = self.client.get(self.get_url())
        admin = next(m for m in response.json()['members'] if m['username'] == 'admin')
        self.assertTrue(admin['is_admin'])


class TestDeleteGroupView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:delete_group', args=[pk or self.group.pk])

    def setUp(self):
        super().setUp()
        self.group = make_group(admin=self.user)

    def test_get_not_allowed(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 405)

    def test_non_admin_cannot_delete_group(self):
        admin = make_user('admin')
        other_group = make_group(admin=admin, members=(self.user,))
        response = self.client.post(self.get_url(other_group.pk))
        self.assertTrue(Group.objects.filter(pk=other_group.pk).exists())
        self.assertRedirects(response, reverse('groups:user_groups_list'))

    def test_admin_can_delete_group(self):
        response = self.client.post(self.get_url(self.group.pk))
        self.assertRedirects(response, reverse('groups:user_groups_list'))
        self.assertFalse(Group.objects.filter(pk=self.group.pk).exists())

    def test_non_existent_group_404(self):
        response = self.client.post(self.get_url(9999))
        self.assertEqual(response.status_code, 404)


class TestSearchUserView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('groups:search_user')

    @classmethod
    def setUpTestData(cls):
        cls.bob = make_user('bob')
        cls.alice = make_user('alice')
        cls.aliceia45 = make_user('aliceia45')

    def test_filters_by_username_case_insensitive(self):
        response = self.client.get(self.get_url(), {'q': 'BOb'})
        users = response.json()['users']
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]['username'], 'bob')

    def test_response_shape(self):
        response = self.client.get(self.get_url(), {'q': 'BOb'})
        bob_data = response.json()['users'][0]
        self.assertEqual(len(bob_data), 3)
        self.assertEqual(bob_data['username'], self.bob.username)
        self.assertEqual(bob_data['id'], self.bob.id)
        self.assertEqual(bob_data['image'], self.bob.profile_image.url)

    def test_partial_match(self):
        response = self.client.get(self.get_url(), {'q': 'lic'})
        usernames = {u['username'] for u in response.json()['users']}
        self.assertEqual(usernames, {'alice', 'aliceia45'})

    def test_no_match_returns_empty_list(self):
        response = self.client.get(self.get_url(), {'q': 'qqq'})
        self.assertEqual(response.json()['users'], [])


class TestAddUserToGroupView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, group_id=None):
        return reverse('groups:add_user_to_group', args=[group_id or self.group.id])

    def post_json(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type='application/json')

    def setUp(self):
        super().setUp()
        self.group = make_group(admin=self.user)
        self.target = make_user('target')

    def test_get_not_allowed(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 405)

    def test_admin_adds_user(self):
        response = self.post_json(self.get_url(), {'user_id': self.target.id})
        self.assertIn(self.target, self.group.members.all())
        self.assertEqual(self.group.members.all().count(), 2)
        self.assertTrue(response.json()['success'])

    def test_invalid_json(self):
        response = self.client.post(self.get_url(), data='not json', content_type='application/json')
        self.assertFalse(response.json()['success'])
        self.assertEqual(self.group.members.all().count(), 1)

    def test_already_member(self):
        self.group.members.add(self.target)
        response = self.post_json(self.get_url(), {'user_id': self.target.id})
        self.assertFalse(response.json()['success'])

    def test_user_not_found(self):
        response = self.post_json(self.get_url(), {'user_id': 9999})
        self.assertFalse(response.json()['success'])
        self.assertEqual(self.group.members.all().count(), 1)

    def test_group_not_found(self):
        response = self.post_json(self.get_url(9999), {'user_id': self.target.id})
        self.assertFalse(response.json()['success'])

    def test_non_admin_cannot_add(self):
        other = make_user('other')
        other_group = make_group(admin=other, members=(self.user,))
        response = self.post_json(self.get_url(other_group.pk), {'user_id': self.target.id})
        self.assertNotIn(self.target, self.group.members.all())
        self.assertFalse(response.json()['success'])

    def test_missing_user_id(self):
        response = self.post_json(self.get_url(), {'id': self.target.id})
        self.assertFalse(response.json()['success'])
        self.assertEqual(self.group.members.all().count(), 1)

    def test_user_disallows_group_invites(self):
        self.target.allow_group_invites = False
        self.target.save()
        response = self.post_json(self.get_url(), {'user_id': self.target.id})
        self.assertNotIn(self.target, self.group.members.all())
        self.assertFalse(response.json()['success'])


class TestSearchMemberView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:search_member', args=[pk or self.group.pk])

    @classmethod
    def setUpTestData(cls):
        cls.non_member = make_user('non_member')
        cls.bob = make_user('bob', with_image=True)
        cls.alice = make_user('alice')
        cls.aliceia45 = make_user('aliceia45')

    def setUp(self):
        super().setUp()
        self.group = make_group(admin=self.user)
        self.group.members.add(self.bob, self.alice, self.aliceia45)

    def test_partial_match(self):
        response = self.client.get(self.get_url(), {'q': 'lic'})
        members_username = [m['username'] for m in response.json()['members']]
        self.assertEqual(set(members_username), {'alice', 'aliceia45'})

    def test_filters_by_username_case_in_sensitive(self):
        response = self.client.get(self.get_url(), {'q': 'BOb'})
        members = response.json()['members']
        self.assertEqual(len(members), 1)
        self.assertEqual(members[0]['username'], self.bob.username)

    def test_searches_only_within_group(self):
        response = self.client.get(self.get_url(), {'q': f'{self.non_member.username}'})
        members = response.json()['members']
        self.assertEqual(members, [])

    def test_returns_correct_response_shape_and_data(self):
        response = self.client.get(self.get_url(), {'q': 'bob'})
        self.assertEqual(set(response.json().keys()), {'members'})
        bob = response.json().get('members')[0]
        self.assertEqual(set(bob.keys()), {'username', 'id', 'image'})
        self.assertEqual(bob['username'], self.bob.username)
        self.assertEqual(bob['id'], self.bob.id)
        self.assertEqual(bob['image'], self.bob.profile_image.url)

    def test_no_match_returns_empty_list(self):
        response = self.client.get(self.get_url(), {'q': 'hanna'})
        members = response.json()['members']
        self.assertEqual(members, [])

    def test_nonexistent_group_returns_empty_with_error(self):
        response = self.client.get(self.get_url(9999), {'q': 'BOb'})
        self.assertIn('error', response.json())
        self.assertEqual(response.json()['members'], [])


class TestRemoveMemberView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:remove_member', args=[pk or self.group.pk])

    def post_json(self, url, data):
        return self.client.post(url, data=json.dumps(data), content_type='application/json')

    def setUp(self):
        super().setUp()
        self.group = make_group(admin=self.user)
        self.member = make_user('member')
        self.group.members.add(self.member)

    def test_get_not_allowed(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 405)

    def test_admin_can_remove_member(self):
        response = self.post_json(self.get_url(), {'user_id': self.member.id})
        self.assertTrue(response.json()['success'])
        self.assertNotIn(self.member, self.group.members.all())

    def test_invalid_json(self):
        response = self.client.post(self.get_url(), data='not json', content_type='application/json')
        self.assertFalse(response.json()['success'])

    def test_missing_user_id(self):
        response = self.post_json(self.get_url(), {'id': self.member.id})
        self.assertFalse(response.json()['success'])
        self.assertIn(self.member, self.group.members.all())

    def test_non_admin_cannot_remove(self):
        other_group = make_group(admin=make_user('other'), members=(self.member,))
        response = self.post_json(self.get_url(other_group.pk), {'user_id': self.member.id})
        self.assertIn(self.member, self.group.members.all())
        self.assertFalse(response.json()['success'])

    def test_user_not_in_group(self):
        non_member = make_user('non_member')
        response = self.post_json(self.get_url(), {'user-id': non_member.id})
        self.assertFalse(response.json()['success'])

    def test_admin_cannot_remove_self(self):
        response = self.post_json(self.get_url(), {'user_id': self.user.id})
        self.assertFalse(response.json()['success'])
        self.assertIn(self.user, self.group.members.all())

    def test_member_not_not_found(self):
        response = self.post_json(self.get_url(), {'user_id': 9999})
        self.assertFalse(response.json()['success'])

    def test_group_not_found(self):
        response = self.post_json(self.get_url(9999), {'user_id': self.member.id})
        self.assertFalse(response.json()['success'])


class TestEditGroupView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self, pk=None):
        return reverse('groups:edit_group', args=[pk or self.group.pk])

    def setUp(self):
        super().setUp()
        self.group = make_group(admin=self.user, name='original name')

    def test_get_returns_200_and_uses_correct_template_for_admin(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'groups/edit_group.html')

    def test_form_contains_expected_fields(self):
        response = self.client.get(self.get_url())
        form = response.context['form']
        self.assertEqual(set(form.fields.keys()), {'image', 'name'})

    def test_admin_can_update_name_and_is_redirected_to_user_groups_list(self):
        response = self.client.post(self.get_url(), {'name': 'new name', 'image': make_image('newImage.png')})
        self.assertRedirects(response, reverse('groups:user_groups_list'), fetch_redirect_response=False)
        self.group.refresh_from_db()
        self.assertEqual(self.group.name, 'new name')
        self.assertEqual(self.group.image.name, 'groups/newImage.png')

    def test_non_admin_gets_404_on_get(self):
        other_group = make_group(admin=make_user('other'), members=(self.user,))
        response = self.client.get(self.get_url(other_group.pk))
        self.assertEqual(response.status_code, 404)

    def test_non_admin_cannot_update_group(self):
        other_group = make_group(admin=make_user('other'), members=(self.user,), name='others group name')
        response = self.client.post(self.get_url(other_group.pk), {'name': 'new name'})
        self.assertEqual(response.status_code, 404)
        other_group.refresh_from_db()
        self.assertEqual(other_group.name, 'others group name')


class TestCreateGroupView(LoginRequiredTestMixin, TempMediaTestCase):
    def get_url(self):
        return reverse('groups:create_group')

    def test_get_renders_form(self):
        response = self.client.get(self.get_url())
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'groups/create_group.html')

    def test_form_contains_expected_fields(self):
        response = self.client.get(self.get_url())
        self.assertEqual(set(response.context['form'].fields.keys()), {'image', 'name'})

    def test_post_creates_post_and_sets_user_as_group_admin(self):
        response = self.client.post(self.get_url(), {'name': 'group1', 'image': make_image('group1.png')})
        self.assertEqual(Group.objects.count(), 1)
        self.assertRedirects(response, reverse('blogs:home'), fetch_redirect_response=False)
        group = Group.objects.get(name='group1')
        self.assertEqual(group.admin, self.user)

    def test_admin_cannot_be_spoofed_via_post_data(self):
        other = make_user('other')
        self.client.post(self.get_url(), {'name': 'group1', 'image': make_image('group1.png'), 'admin': other.pk})
        group = Group.objects.get(name='group1')
        self.assertEqual(group.admin, self.user)

    def test_invalid_data_does_not_creates_post(self):
        response = self.client.post(self.get_url())
        self.assertEqual(Group.objects.count(), 0)
        self.assertTrue(response.context['form'].errors)
