from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Board, Task, Comment


User = get_user_model()


class KanbanTests(APITestCase):
    """Test board, task and comment API endpoints."""

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email='owner@example.com',
            fullname='Board Owner',
            password='ExampleTest2026!',
        )

        cls.member = User.objects.create_user(
            email='member@example.com',
            fullname='Board Member',
            password='ExampleTest2026!',
        )

        cls.outsider = User.objects.create_user(
            email='outsider@example.com',
            fullname='Outside User',
            password='ExampleTest2026!',
        )

        cls.owner_token = Token.objects.create(user=cls.owner)
        cls.member_token = Token.objects.create(user=cls.member)
        cls.outsider_token = Token.objects.create(user=cls.outsider)

        cls.board = Board.objects.create(
            title='Test Board',
            owner=cls.owner,
        )
        cls.board.members.add(cls.owner, cls.member)

        cls.shared_board = Board.objects.create(
            title='Shared Board',
            owner=cls.member,
        )
        cls.shared_board.members.add(cls.owner, cls.member)

        cls.private_board = Board.objects.create(
            title='Private Board',
            owner=cls.outsider,
        )
        cls.private_board.members.add(cls.outsider)

        cls.task = Task.objects.create(
            board=cls.board,
            title='Test Task',
            description='Test description',
            status='to-do',
            priority='high',
            creator=cls.member,
            assignee=cls.owner,
            reviewer=cls.member,
        )

        cls.review_task = Task.objects.create(
            board=cls.board,
            title='Review Task',
            description='Review description',
            status='to-do',
            priority='medium',
            creator=cls.owner,
            assignee=cls.member,
            reviewer=cls.owner,
        )

        cls.private_task = Task.objects.create(
            board=cls.private_board,
            title='Private Task',
            description='Private description',
            status='to-do',
            priority='high',
            creator=cls.outsider,
            assignee=cls.outsider,
        )

        cls.comment = Comment.objects.create(
            task=cls.task,
            author=cls.owner,
            content='Own test comment',
        )

        cls.foreign_comment = Comment.objects.create(
            task=cls.task,
            author=cls.member,
            content='Foreign test comment',
        )

    def setUp(self):
        self.authenticate(self.owner_token)

    def authenticate(self, token):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {token.key}'
        )

    def board_url(self, board):
        return f'/api/boards/{board.id}/'

    def task_url(self, task):
        return f'/api/tasks/{task.id}/'

    def comments_url(self, task):
        return f'/api/tasks/{task.id}/comments/'

    def comment_url(self, comment):
        return (
            f'/api/tasks/{comment.task_id}/'
            f'comments/{comment.id}/'
        )

    def task_data(self):
        return {
            'board': self.board.id,
            'title': 'New Task',
            'description': 'New task description',
            'status': 'to-do',
            'priority': 'high',
            'assignee_id': self.owner.id,
            'reviewer_id': self.member.id,
        }

    def test_board_list(self):
        response = self.client.get('/api/boards/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        board_ids = {item['id'] for item in response.data}

        self.assertEqual(
            board_ids,
            {self.board.id, self.shared_board.id},
        )

    def test_board_statistics(self):
        response = self.client.get('/api/boards/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        board = next(
            item for item in response.data
            if item['id'] == self.board.id
        )

        self.assertEqual(board['member_count'], 2)
        self.assertEqual(board['ticket_count'], 2)
        self.assertEqual(board['tasks_to_do_count'], 2)
        self.assertEqual(board['tasks_high_prio_count'], 1)

    def test_board_creation(self):
        response = self.client.post(
            '/api/boards/',
            {
                'title': 'New Board',
                'members': [self.member.id],
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        board = Board.objects.get(title='New Board')

        self.assertEqual(board.owner, self.owner)
        self.assertTrue(
            board.members.filter(id=self.member.id).exists()
        )

    def test_board_creation_invalid_member(self):
        response = self.client.post(
            '/api/boards/',
            {
                'title': 'Invalid Board',
                'members': [99999],
            },
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_board_detail(self):
        response = self.client.get(self.board_url(self.board))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.board.id)
        self.assertEqual(response.data['title'], self.board.title)

    def test_board_detail_member(self):
        self.authenticate(self.member_token)

        response = self.client.get(self.board_url(self.board))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_board_detail_forbidden(self):
        response = self.client.get(
            self.board_url(self.private_board)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_board_detail_not_found(self):
        response = self.client.get('/api/boards/99999/')

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_board_update_title(self):
        response = self.client.patch(
            self.board_url(self.board),
            {'title': 'Updated Board'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.board.refresh_from_db()
        self.assertEqual(self.board.title, 'Updated Board')

    def test_board_update_members(self):
        response = self.client.patch(
            self.board_url(self.board),
            {'members': [self.owner.id, self.member.id]},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.board.members.count(), 2)

    def test_board_update_invalid_member(self):
        response = self.client.patch(
            self.board_url(self.board),
            {'members': [99999]},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_board_update_forbidden(self):
        response = self.client.patch(
            self.board_url(self.private_board),
            {'title': 'Forbidden Update'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.private_board.refresh_from_db()
        self.assertEqual(self.private_board.title, 'Private Board')

    def test_board_delete_owner(self):
        response = self.client.delete(self.board_url(self.board))

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Board.objects.filter(id=self.board.id).exists()
        )

    def test_board_delete_member_forbidden(self):
        self.authenticate(self.member_token)

        response = self.client.delete(self.board_url(self.board))

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_board_delete_cascade(self):
        response = self.client.delete(self.board_url(self.board))

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Task.objects.filter(id=self.task.id).exists()
        )
        self.assertFalse(
            Comment.objects.filter(id=self.comment.id).exists()
        )

    def test_assigned_tasks(self):
        response = self.client.get('/api/tasks/assigned-to-me/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        task_ids = {item['id'] for item in response.data}

        self.assertIn(self.task.id, task_ids)
        self.assertNotIn(self.private_task.id, task_ids)

    def test_reviewing_tasks(self):
        response = self.client.get('/api/tasks/reviewing/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        task_ids = {item['id'] for item in response.data}

        self.assertIn(self.review_task.id, task_ids)
        self.assertNotIn(self.private_task.id, task_ids)

    def test_task_creation(self):
        response = self.client.post(
            '/api/tasks/',
            self.task_data(),
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        task = Task.objects.get(title='New Task')

        self.assertEqual(task.creator, self.owner)
        self.assertEqual(task.board, self.board)
        self.assertEqual(task.assignee, self.owner)
        self.assertEqual(task.reviewer, self.member)

    def test_task_creation_optional_users(self):
        data = self.task_data()
        data.pop('assignee_id')
        data.pop('reviewer_id')

        response = self.client.post(
            '/api/tasks/',
            data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        task = Task.objects.get(title='New Task')

        self.assertIsNone(task.assignee)
        self.assertIsNone(task.reviewer)

    def test_task_creation_private_board(self):
        data = self.task_data()
        data['board'] = self.private_board.id

        response = self.client.post(
            '/api/tasks/',
            data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_task_creation_board_not_found(self):
        data = self.task_data()
        data['board'] = 99999

        response = self.client.post(
            '/api/tasks/',
            data,
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_task_creation_invalid_fields(self):
        invalid_fields = {
            'status': 'invalid',
            'priority': 'invalid',
            'assignee_id': 99999,
            'reviewer_id': 99999,
        }

        for field, value in invalid_fields.items():
            with self.subTest(field=field):
                data = self.task_data()
                data[field] = value

                response = self.client.post(
                    '/api/tasks/',
                    data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_task_create_owner_without_membership(self):
        self.board.members.remove(self.owner)
        self.client.force_authenticate(user=self.owner)
        data = self.task_data()
        data['board'] = self.board.id
        data['assignee_id'] = None
        data['reviewer_id'] = None

        response = self.client.post(
            '/api/tasks/', data, format='json',
        )
        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_task_creation_non_member(self):
        for field in ('assignee_id', 'reviewer_id'):
            with self.subTest(field=field):
                data = self.task_data()
                data[field] = self.outsider.id

                response = self.client.post(
                    '/api/tasks/',
                    data,
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_task_update(self):
        response = self.client.patch(
            self.task_url(self.task),
            {
                'title': 'Updated Task',
                'priority': 'low',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.task.refresh_from_db()

        self.assertEqual(self.task.title, 'Updated Task')
        self.assertEqual(self.task.priority, 'low')
        self.assertEqual(self.task.status, 'to-do')
        self.assertEqual(self.task.assignee, self.owner)

    def test_task_update_same_board(self):
        board_id = self.task.board_id
        response = self.client.patch(
            self.task_url(self.task),
            {'board': board_id, 'title': 'Regression Test'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.board_id, board_id)
        self.assertEqual(self.task.title, 'Regression Test')

    def test_task_update_board_forbidden(self):
        response = self.client.patch(
            self.task_url(self.task),
            {'board': self.shared_board.id},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_task_update_invalid_fields(self):
        invalid_fields = {
            'status': 'invalid',
            'priority': 'invalid',
            'assignee_id': 99999,
            'reviewer_id': 99999,
        }

        for field, value in invalid_fields.items():
            with self.subTest(field=field):
                response = self.client.patch(
                    self.task_url(self.task),
                    {field: value},
                    format='json',
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_task_update_non_member(self):
        response = self.client.patch(
            self.task_url(self.task),
            {'assignee_id': self.outsider.id},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_task_update_forbidden(self):
        response = self.client.patch(
            self.task_url(self.private_task),
            {'title': 'Forbidden Update'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_task_update_not_found(self):
        response = self.client.patch(
            '/api/tasks/99999/',
            {'title': 'Unknown Task'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_task_delete_board_owner(self):
        response = self.client.delete(self.task_url(self.task))

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Task.objects.filter(id=self.task.id).exists()
        )

    def test_task_delete_creator(self):
        self.authenticate(self.member_token)

        response = self.client.delete(self.task_url(self.task))

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_task_delete_member_forbidden(self):
        self.authenticate(self.member_token)

        response = self.client.delete(
            self.task_url(self.review_task)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_task_delete_forbidden(self):
        response = self.client.delete(
            self.task_url(self.private_task)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_task_delete_not_found(self):
        response = self.client.delete('/api/tasks/99999/')

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_comment_list(self):
        response = self.client.get(self.comments_url(self.task))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        comment_ids = [item['id'] for item in response.data]

        self.assertEqual(
            comment_ids,
            [self.comment.id, self.foreign_comment.id],
        )

    def test_comment_list_empty(self):
        response = self.client.get(
            self.comments_url(self.review_task)
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_comment_list_forbidden(self):
        response = self.client.get(
            self.comments_url(self.private_task)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_comment_list_task_not_found(self):
        response = self.client.get(
            '/api/tasks/99999/comments/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_comment_creation(self):
        response = self.client.post(
            self.comments_url(self.task),
            {'content': 'New Comment'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        comment = Comment.objects.get(
            content='New Comment'
        )

        self.assertEqual(comment.author, self.owner)
        self.assertEqual(comment.task, self.task)
        self.assertEqual(
            response.data['author'],
            self.owner.fullname,
        )

    def test_comment_creation_empty(self):
        response = self.client.post(
            self.comments_url(self.task),
            {'content': ''},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_comment_creation_forbidden(self):
        response = self.client.post(
            self.comments_url(self.private_task),
            {'content': 'Forbidden Comment'},
            format='json',
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_comment_delete_own(self):
        response = self.client.delete(
            self.comment_url(self.comment)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Comment.objects.filter(id=self.comment.id).exists()
        )

    def test_comment_delete_foreign(self):
        response = self.client.delete(
            self.comment_url(self.foreign_comment)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertTrue(
            Comment.objects.filter(
                id=self.foreign_comment.id
            ).exists()
        )

    def test_comment_delete_not_found(self):
        response = self.client.delete(
            f'/api/tasks/{self.task.id}/comments/99999/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_comment_delete_wrong_task(self):
        response = self.client.delete(
            f'/api/tasks/{self.review_task.id}/'
            f'comments/{self.comment.id}/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_unauthenticated_endpoints(self):
        self.client.credentials()

        endpoints = [
            ('get', '/api/boards/'),
            ('post', '/api/boards/'),
            ('get', self.board_url(self.board)),
            ('patch', self.board_url(self.board)),
            ('delete', self.board_url(self.board)),
            ('get', '/api/tasks/assigned-to-me/'),
            ('get', '/api/tasks/reviewing/'),
            ('post', '/api/tasks/'),
            ('patch', self.task_url(self.task)),
            ('delete', self.task_url(self.task)),
            ('get', self.comments_url(self.task)),
            ('post', self.comments_url(self.task)),
            ('delete', self.comment_url(self.comment)),
        ]

        for method, url in endpoints:
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url)

                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )
