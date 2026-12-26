import tempfile
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from inbox.models import Conversation, Message, Notification
from posts.models import Post, Report, SavedPost
from posts.tests import photo

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}


@override_settings(STORAGES=STORAGES, EMAIL_ENABLED=True,
                   EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user('owner', 'owner@x.edu', 'Str0ng-pass!', first_name='Olive')
        self.other = User.objects.create_user('other', 'other@x.edu', 'Str0ng-pass!', first_name='Ash')
        self.post = self.make(title='Dell laptop', item_type='ELECTRONICS', price=20000)

    def make(self, user=None, **kw):
        data = dict(title='Item', description='Desc', category='BUY_SELL', location='Kharadi',
                    phone='9876543210')
        data.update(kw)
        return Post.objects.create(user=user or self.owner, **data)

    def url(self, name, *args):
        return reverse(name, args=args)


class PageTests(Base):
    def test_public_pages_render(self):
        for name in ('core:home', 'core:about', 'posts:post_list', 'accounts:login',
                     'accounts:register', 'accounts:password_reset', 'core:manifest'):
            self.assertEqual(self.client.get(self.url(name)).status_code, 200, name)
        self.assertContains(self.client.get('/'), 'Everything Campus Life Needs')

    def test_signed_in_pages_render(self):
        self.client.force_login(self.owner)
        for name in ('core:home', 'accounts:profile', 'accounts:edit_profile', 'accounts:password_change',
                     'posts:post_create', 'posts:my_posts', 'posts:saved', 'inbox:list',
                     'inbox:notifications'):
            self.assertEqual(self.client.get(self.url(name)).status_code, 200, name)
        for name in ('posts:post_detail', 'posts:post_edit', 'posts:post_delete'):
            self.assertEqual(self.client.get(self.url(name, self.post.pk)).status_code, 200, name)

    def test_private_pages_require_login(self):
        for url in ('/accounts/profile/', '/posts/create/', '/posts/saved/', '/messages/', '/notifications/'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn('/accounts/login/', response.url)


class AccountTests(Base):
    def register(self, **extra):
        data = {'first_name': 'New', 'username': 'newbie', 'email': 'new@x.edu',
                'password1': 'Str0ng-pass!', 'password2': 'Str0ng-pass!'}
        data.update(extra)
        return self.client.post(self.url('accounts:register'), data)

    def test_register_creates_profile_and_sends_welcome(self):
        self.assertRedirects(self.register(), '/')
        self.assertTrue(User.objects.get(username='newbie').profile)
        self.assertEqual(mail.outbox[0].subject, 'Welcome to Campusly')

    def test_welcome_message_uses_new_name(self):
        response = self.client.post(self.url('accounts:register'), {
            'first_name': 'N', 'username': 'n2', 'email': 'n2@x.edu',
            'password1': 'Str0ng-pass!', 'password2': 'Str0ng-pass!'}, follow=True)
        self.assertContains(response, 'Welcome to Campusly')
        self.assertNotContains(response, 'Welcome to CampusHub')

    def test_register_rejects_duplicate_email_any_case(self):
        self.assertContains(self.register(email='OWNER@x.edu'), 'already registered')

    def test_login_by_email_and_no_open_redirect(self):
        response = self.client.post(
            self.url('accounts:login') + '?next=https://evil.example/',
            {'username': 'owner@x.edu', 'password': 'Str0ng-pass!'})
        self.assertRedirects(response, '/')

    def test_login_is_rate_limited(self):
        for _ in range(10):
            self.client.post(self.url('accounts:login'), {'username': 'owner', 'password': 'bad'})
        response = self.client.post(self.url('accounts:login'), {'username': 'owner', 'password': 'Str0ng-pass!'})
        self.assertEqual(response.status_code, 429)

    def test_logout_needs_post(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url('accounts:logout')).status_code, 405)
        self.client.post(self.url('accounts:logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_reset_sends_link(self):
        self.client.post(self.url('accounts:password_reset'), {'email': 'owner@x.edu'})
        self.assertIn('/accounts/password/reset/', mail.outbox[0].body)

    @override_settings(EMAIL_ENABLED=False)
    def test_password_reset_says_when_email_is_off(self):
        response = self.client.post(self.url('accounts:password_reset'), {'email': 'owner@x.edu'})
        self.assertContains(response, 'Email is not set up')
        self.assertEqual(mail.outbox, [])

    def test_password_change_notifies(self):
        self.client.force_login(self.owner)
        self.client.post(self.url('accounts:password_change'), {
            'old_password': 'Str0ng-pass!', 'new_password1': 'An0ther-pass!', 'new_password2': 'An0ther-pass!'})
        self.assertTrue(self.owner.notifications.filter(kind='ACCOUNT').exists())

    def test_edit_profile_and_privacy(self):
        self.client.force_login(self.owner)
        response = self.client.post(self.url('accounts:edit_profile'), {
            'first_name': 'Olivia', 'college': 'COEP', 'interests': 'chess, art', 'phone': '+91 98765 43210'})
        self.assertRedirects(response, self.url('accounts:profile'))
        self.owner.refresh_from_db()
        self.assertEqual((self.owner.first_name, self.owner.profile.college), ('Olivia', 'COEP'))
        self.assertFalse(self.owner.profile.public_profile)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url('accounts:public_profile', 'owner')).status_code, 404)

    def test_public_profile_hides_contact_and_college_when_asked(self):
        profile = self.owner.profile
        profile.college, profile.show_college, profile.phone = 'Secret College', False, '1112223334'
        profile.save()
        response = self.client.get(self.url('accounts:public_profile', 'owner'))
        for private in ('Secret College', '1112223334', 'owner@x.edu'):
            self.assertNotContains(response, private)


class SearchTests(Base):
    def titles(self, **params):
        response = self.client.get(self.url('posts:post_list'), params)
        self.assertEqual(response.status_code, 200)
        return [p.title for p in response.context['page_obj'].object_list]

    def test_filters_and_sort(self):
        self.make(title='Cheap chair', item_type='FURNITURE', price=500, location='Wagholi')
        self.make(title='Room', category='FLAT_PG', price=8000, room_type='PRIVATE')
        self.assertEqual(self.titles(item='FURNITURE'), ['Cheap chair'])
        self.assertEqual(self.titles(section='housing', room='PRIVATE'), ['Room'])
        self.assertEqual(self.titles(location='wagh'), ['Cheap chair'])
        self.assertEqual(self.titles(min='1000', max='10000'), ['Room'])
        self.assertEqual(self.titles(sort='price_low'), ['Cheap chair', 'Room', 'Dell laptop'])
        self.assertEqual(self.titles(q='electronics'), ['Dell laptop'])

    def test_bad_input_is_ignored(self):
        for params in ({'min': 'NaN'}, {'max': '1e999'}, {'page': 'x'}, {'sort': 'drop'}, {'q': "' OR 1=1"}):
            self.titles(**params)

    def test_closed_hidden_unless_asked(self):
        self.post.status = 'SOLD'
        self.post.save()
        self.assertEqual(self.titles(), [])
        self.assertEqual(self.titles(closed='1'), ['Dell laptop'])

    def test_people_search_respects_privacy(self):
        self.assertContains(self.client.get('/posts/?q=Ash'), '@other')
        self.other.profile.public_profile = False
        self.other.profile.save()
        self.assertNotContains(self.client.get('/posts/?q=Ash'), '@other')

    def test_pagination_keeps_filters(self):
        for i in range(20):
            self.make(title=f'Book {i}')
        response = self.client.get('/posts/?q=Book')
        self.assertEqual(len(response.context['page_obj'].object_list), 15)
        self.assertContains(response, 'q=Book&amp;page=2')

    def test_card_queries_do_not_grow_with_listings(self):
        for i in range(10):
            self.make(title=f'Book {i}')
        self.client.force_login(self.other)
        with self.assertNumQueries(8):
            self.client.get('/posts/')


class ListingPermissionTests(Base):
    def test_others_cannot_edit_delete_or_change_status(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url('posts:post_edit', self.post.pk)).status_code, 403)
        self.assertEqual(self.client.post(self.url('posts:post_delete', self.post.pk)).status_code, 403)
        response = self.client.post(self.url('posts:set_status', self.post.pk), {'status': 'SOLD'})
        self.assertEqual(response.status_code, 404)
        self.post.refresh_from_db()
        self.assertEqual((self.post.status, self.post.is_active), ('ACTIVE', True))

    def test_owner_status_and_delete(self):
        self.client.force_login(self.owner)
        self.client.post(self.url('posts:set_status', self.post.pk), {'status': 'RENTED'})
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, 'ACTIVE')  # an item cannot be rented
        self.client.post(self.url('posts:set_status', self.post.pk), {'status': 'SOLD'})
        self.post.refresh_from_db()
        self.assertEqual(self.post.status, 'SOLD')
        self.client.post(self.url('posts:post_delete', self.post.pk))
        self.assertEqual(self.client.get(self.url('posts:post_detail', self.post.pk)).status_code, 404)

    def test_phone_privacy(self):
        url = self.url('posts:post_detail', self.post.pk)
        self.assertNotContains(self.client.get(url), '9876543210')
        self.client.force_login(self.other)
        self.assertContains(self.client.get(url), '9876543210')
        self.post.show_phone = False
        self.post.save()
        self.assertNotContains(self.client.get(url), '9876543210')

    def test_user_text_is_escaped(self):
        self.post.title = '<script>alert(1)</script>'
        self.post.save()
        self.assertNotContains(self.client.get(self.url('posts:post_detail', self.post.pk)), '<script>alert(1)')

    def test_upload_rejects_non_images(self):
        self.client.force_login(self.owner)
        fake = SimpleUploadedFile('x.png', b'<?php echo 1;', content_type='image/png')
        data = {'category': 'BUY_SELL', 'title': 't', 'description': 'd', 'location': 'l', 'phone': '1'}
        response = self.client.post(self.url('posts:post_create'), {**data, 'images': [fake]})
        self.assertTrue(response.context['form'].errors['images'])
        response = self.client.post(self.url('posts:post_create'), {**data, 'images': [photo('x.bmp')]})
        self.assertContains(response, 'must be a JPG')

    def test_housing_fields_saved_and_irrelevant_ones_dropped(self):
        self.client.force_login(self.owner)
        self.client.post(self.url('posts:post_create'), {
            'category': 'FLAT_PG', 'title': 'PG', 'description': 'd', 'location': 'l', 'phone': '1',
            'room_type': 'SHARED', 'amenities': ['Wi-Fi', 'Meals'], 'item_type': 'BOOKS',
            'images': [photo()]})
        post = Post.objects.get(title='PG')
        self.assertEqual((post.room_type, post.amenities, post.item_type), ('SHARED', ['Wi-Fi', 'Meals'], ''))


class SavedAndNotificationTests(Base):
    def test_save_toggle_and_no_duplicates(self):
        self.client.force_login(self.other)
        url = self.url('posts:toggle_save', self.post.pk)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertEqual(SavedPost.objects.count(), 1)
        self.assertContains(self.client.get(self.url('posts:saved')), 'Dell laptop')
        with self.assertRaises(IntegrityError), transaction.atomic():
            SavedPost.objects.create(user=self.other, post=self.post)
        self.client.post(url)
        self.assertEqual(SavedPost.objects.count(), 0)

    def test_save_ignores_external_next(self):
        self.client.force_login(self.other)
        response = self.client.post(self.url('posts:toggle_save', self.post.pk), {'next': '//evil.example'})
        self.assertEqual(response.url, self.url('posts:post_detail', self.post.pk))

    def test_read_state_and_ownership(self):
        note = Notification.objects.create(user=self.owner, kind='LISTING', text='hi')
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url('inbox:open', note.pk)).status_code, 404)
        self.client.force_login(self.owner)
        self.client.post(self.url('inbox:read_all'))
        note.refresh_from_db()
        self.assertTrue(note.read)

    def test_expiry_notifies_owner(self):
        Post.objects.filter(pk=self.post.pk).update(created_at=timezone.now() - timedelta(days=31))
        call_command('expire_posts', stdout=mock.Mock())
        self.assertTrue(self.owner.notifications.filter(text__contains='expired').exists())


class MessagingTests(Base):
    def start(self, body='Is it available?'):
        self.client.force_login(self.other)
        return self.client.post(self.url('inbox:start', self.post.pk), {'body': body})

    def test_conversation_unread_and_read(self):
        self.start()
        thread = Conversation.objects.get()
        self.assertEqual(Message.objects.unread_for(self.owner).count(), 1)
        self.assertEqual(self.owner.notifications.get().kind, 'MESSAGE')
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url('inbox:thread', thread.pk)), 'Is it available?')
        self.assertEqual(Message.objects.unread_for(self.owner).count(), 0)

    def test_outsiders_cannot_read_or_write(self):
        self.start('private words')
        thread = Conversation.objects.get()
        self.client.force_login(User.objects.create_user('snoop', password='x'))
        url = self.url('inbox:thread', thread.pk)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {'body': 'hi'}).status_code, 404)
        self.assertNotContains(self.client.get(self.url('inbox:list')), 'private words')
        self.assertEqual(Message.objects.count(), 1)

    def test_opt_out_is_enforced(self):
        self.owner.profile.allow_messages = False
        self.owner.profile.save()
        self.start()
        self.assertFalse(Conversation.objects.exists())


class ModerationTests(Base):
    def test_overview_is_staff_only_and_counts_reports(self):
        self.client.force_login(self.other)
        self.client.post(self.url('posts:report_post', self.post.pk), {'reason': 'SPAM'})
        self.assertEqual(self.client.get(self.url('core:overview')).status_code, 302)
        self.client.force_login(User.objects.create_superuser('boss', 'b@x.edu', 'x'))
        response = self.client.get(self.url('core:overview'))
        self.assertIn(('Pending moderation', 1), response.context['stats'])

        self.client.post(reverse('admin:posts_post_changelist'),
                         {'action': 'remove_listings', '_selected_action': [self.post.pk]})
        self.post.refresh_from_db()
        self.assertFalse(self.post.is_active)
        self.assertTrue(Report.objects.get().resolved)
        self.assertTrue(self.owner.notifications.filter(kind='MODERATION').exists())


class SeedTests(Base):
    def test_seed_and_clear(self):
        call_command('seed_data', stdout=mock.Mock())
        self.assertEqual(Post.objects.filter(user__username__startswith='seed_user_').count(), 100)
        call_command('seed_data', clear=True, stdout=mock.Mock())
        self.assertEqual(Post.objects.count(), 1)
