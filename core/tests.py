from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Follow, Prompt


class PromptSaverTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
        )
        self.other_user = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='otherpass123',
            first_name='Other',
        )

    def test_public_pages_render(self):
        for name in ['index', 'login', 'register']:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)

    def test_authenticated_index_redirects_to_home(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('index'))

        self.assertRedirects(response, reverse('home'))

    def test_protected_pages_redirect_to_login(self):
        prompt = Prompt.objects.create(
            user=self.user,
            title='Protected Prompt',
            category='Test',
            content='Protected content.',
        )

        protected_urls = [
            reverse('home'),
            reverse('dashboard'),
            reverse('add_prompt'),
            reverse('edit_prompt'),
            reverse('delete_prompt'),
            reverse('edit_prompt_detail', args=[prompt.id]),
            reverse('delete_prompt_detail', args=[prompt.id]),
        ]

        for url in protected_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login'), response['Location'])

    def test_authenticated_pages_render_or_redirect_cleanly(self):
        self.client.force_login(self.user)
        prompt = Prompt.objects.create(
            user=self.user,
            title='Route Prompt',
            category='Test',
            content='Route content.',
        )

        expected_statuses = {
            reverse('home'): 200,
            reverse('dashboard'): 200,
            reverse('add_prompt'): 200,
            reverse('edit_prompt'): 200,
            reverse('delete_prompt'): 200,
            reverse('edit_prompt_detail', args=[prompt.id]): 200,
            reverse('delete_prompt_detail', args=[prompt.id]): 200,
        }

        for url, expected_status in expected_statuses.items():
            response = self.client.get(url)
            self.assertEqual(response.status_code, expected_status)

    def test_edit_and_delete_selection_pages_show_own_prompts(self):
        self.client.force_login(self.user)
        own_prompt = Prompt.objects.create(
            user=self.user,
            title='Own Prompt',
            category='Mine',
            content='Editable content.',
        )
        Prompt.objects.create(
            user=self.other_user,
            title='Other Prompt',
            category='Other',
            content='Someone else content.',
        )

        edit_response = self.client.get(reverse('edit_prompt'))
        delete_response = self.client.get(reverse('delete_prompt'))

        self.assertContains(edit_response, 'Own Prompt')
        self.assertContains(edit_response, reverse('edit_prompt_detail', args=[own_prompt.id]))
        self.assertNotContains(edit_response, 'Other Prompt')

        self.assertContains(delete_response, 'Own Prompt')
        self.assertContains(delete_response, reverse('delete_prompt_detail', args=[own_prompt.id]))
        self.assertNotContains(delete_response, 'Other Prompt')

    def test_register_creates_user(self):
        response = self.client.post(reverse('register'), {
            'fullname': 'New User',
            'email': 'new@example.com',
            'password': 'newpass123',
        })

        self.assertRedirects(response, reverse('login'))
        self.assertTrue(User.objects.filter(username='new@example.com').exists())

    def test_login_redirects_to_home(self):
        response = self.client.post(reverse('login'), {
            'email': 'test@example.com',
            'password': 'testpass123',
        })

        self.assertRedirects(response, reverse('home'))

    def test_prompt_add_edit_delete_flow(self):
        self.client.force_login(self.user)

        add_response = self.client.post(reverse('add_prompt'), {
            'title': 'Image Prompt',
            'category': 'Images',
            'content': 'Create a vertical 4k image.',
        })
        prompt = Prompt.objects.get(title='Image Prompt')

        self.assertRedirects(add_response, reverse('add_prompt'))
        self.assertEqual(prompt.user, self.user)

        dashboard_response = self.client.get(reverse('dashboard'))
        self.assertContains(dashboard_response, 'Image Prompt')

        edit_response = self.client.post(reverse('edit_prompt_detail', args=[prompt.id]), {
            'title': 'Updated Image Prompt',
            'category': 'Design',
            'content': 'Create a clean poster.',
        })
        prompt.refresh_from_db()

        self.assertRedirects(edit_response, reverse('dashboard'))
        self.assertEqual(prompt.title, 'Updated Image Prompt')
        self.assertEqual(prompt.category, 'Design')

        delete_response = self.client.post(reverse('delete_prompt_detail', args=[prompt.id]))

        self.assertRedirects(delete_response, reverse('dashboard'))
        self.assertFalse(Prompt.objects.filter(id=prompt.id).exists())

    def test_dashboard_shows_other_users_prompts(self):
        Prompt.objects.create(
            user=self.other_user,
            title='Other User Prompt',
            category='Shared',
            content='Prompt from another user.',
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse('dashboard'))

        self.assertContains(response, 'Other User Prompt')
        self.assertContains(response, 'other@example.com')

    def test_user_search_follows_and_unfollows(self):
        self.client.force_login(self.user)

        search_response = self.client.get(reverse('dashboard'), {'q': str(self.other_user.id)})
        self.assertContains(search_response, 'Other')
        self.assertContains(search_response, f'ID: {self.other_user.id}')

        follow_response = self.client.post(reverse('follow_user', args=[self.other_user.id]), {
            'next': reverse('dashboard'),
        })
        self.assertRedirects(follow_response, reverse('dashboard'))
        self.assertTrue(Follow.objects.filter(
            follower=self.user,
            following=self.other_user,
        ).exists())

        unfollow_response = self.client.post(reverse('unfollow_user', args=[self.other_user.id]), {
            'next': reverse('dashboard'),
        })
        self.assertRedirects(unfollow_response, reverse('dashboard'))
        self.assertFalse(Follow.objects.filter(
            follower=self.user,
            following=self.other_user,
        ).exists())
