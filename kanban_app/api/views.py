from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import (
    CreateAPIView,
    DestroyAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ..models import Board, Task, Comment
from .serializers import (
    BoardSerializer,
    BoardCreateSerializer,
    BoardDetailSerializer,
    BoardUpdateSerializer,
    TaskListSerializer,
    TaskCreateSerializer,
    TaskUpdateSerializer,
    CommentSerializer,
)


class BoardListView(ListCreateAPIView):
    """List and create Kanban boards."""

    serializer_class = BoardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return only boards owned by or shared with the current user."""
        user = self.request.user

        return Board.objects.filter(
            Q(owner=user) | Q(members=user)
        ).distinct()

    def get_serializer_class(self):
        """Use a separate serializer for board creation requests."""
        if self.request.method == 'POST':
            return BoardCreateSerializer
        return BoardSerializer

    def create(self, request, *args, **kwargs):
        """Set the current user as owner and return full board data."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        board = serializer.save(owner=request.user)

        return Response(
            BoardSerializer(board).data,
            status=status.HTTP_201_CREATED,
        )


class BoardDetailView(RetrieveUpdateDestroyAPIView):
    """Retrieve, update and delete Kanban boards."""

    queryset = Board.objects.all()
    serializer_class = BoardDetailSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = [
        'get', 'patch', 'delete', 'head', 'options'
    ]

    def get_serializer_class(self):
        """Use the update serializer for PATCH requests."""
        if self.request.method == 'PATCH':
            return BoardUpdateSerializer
        return BoardDetailSerializer

    def get_object(self):
        """Retrieve the board and enforce additional access checks."""
        board = super().get_object()
        self._check_board_access(board, self.request.user)
        return board

    def _check_board_access(self, board, user):
        """Grant owners access and check permissions for other users."""
        if board.owner_id == user.id:
            return

        self._check_board_member_access(board, user)

    def _check_board_member_access(self, board, user):
        """Allow board members access but restrict deletion to the owner."""
        if self.request.method == 'DELETE':
            raise PermissionDenied(
                'Only the board owner can delete this board.'
            )

        if board.members.filter(id=user.id).exists():
            return

        raise PermissionDenied(
            'You do not have access to this board.'
        )


class AssignedTasksView(ListAPIView):
    """List tasks assigned to the authenticated user."""

    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return only tasks assigned to the current user."""
        return Task.objects.filter(
            assignee=self.request.user
        )


class ReviewingTasksView(ListAPIView):
    """List tasks requiring review by the authenticated user."""

    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return only tasks where the current user is the reviewer."""
        return Task.objects.filter(
            reviewer=self.request.user
        )


class TaskCreateView(CreateAPIView):
    """Create a task on an accessible board."""

    queryset = Task.objects.all()
    serializer_class = TaskCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        """Check board access, set the creator and return task details."""
        self._validate_board_access(request)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(creator=request.user)
        return Response(
            TaskListSerializer(task).data,
            status=status.HTTP_201_CREATED,
        )

    def _validate_board_access(self, request):
        """Validate the board ID and require board membership."""
        board_id = serializers.IntegerField(
            min_value=1
        ).run_validation(request.data.get('board'))
        board = get_object_or_404(Board, pk=board_id)
        if not board.members.filter(id=request.user.id).exists():
            raise PermissionDenied(
                'You do not have access to this board.'
            )


class TaskUpdateView(RetrieveUpdateDestroyAPIView):
    """Update or delete an existing task."""

    queryset = Task.objects.all()
    serializer_class = TaskUpdateSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['patch', 'delete', 'options']

    def get_object(self):
        """Retrieve the task and enforce additional access checks."""
        task = super().get_object()
        self._check_task_access(task, self.request.user)
        return task

    def _check_task_access(self, task, user):
        """Check board membership for updates and deletion rights."""
        if self.request.method == 'DELETE':
            self._check_task_delete_access(task, user)
            return

        if task.board.members.filter(id=user.id).exists():
            return

        raise PermissionDenied(
            'You do not have access to this task.'
        )

    @staticmethod
    def _check_task_delete_access(task, user):
        """Allow only the task creator or board owner to delete the task."""
        if (
            task.creator_id == user.id
            or task.board.owner_id == user.id
        ):
            return

        raise PermissionDenied(
            'Only the task creator or board owner '
            'can delete this task.'
        )


class CommentListCreateView(ListCreateAPIView):
    """List and create comments for a task."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]

    def get_task(self):
        """Retrieve the task and require board membership."""
        task = get_object_or_404(
            Task,
            pk=self.kwargs['task_id'],
        )
        if not task.board.members.filter(
            id=self.request.user.id
        ).exists():
            raise PermissionDenied(
                'You do not have access to this task.'
            )

        return task

    def get_queryset(self):
        """Return comments for the accessible task in chronological order."""
        task = self.get_task()

        return Comment.objects.filter(
            task=task
        ).order_by('created_at', 'id')

    def create(self, request, *args, **kwargs):
        """Check task access and create a comment for the current user."""
        task = self.get_task()
        serializer = self._create_comment(
            task, request.data, request.user
        )
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

    def _create_comment(self, task, data, author):
        """Validate comment data and save it with its task and author."""
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save(task=task, author=author)
        return serializer


class CommentDeleteView(DestroyAPIView):
    """Delete a comment owned by the authenticated user."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'comment_id'

    def get_queryset(self):
        """Restrict comments to the task specified in the URL."""
        return Comment.objects.filter(
            task_id=self.kwargs['task_id']
        )

    def get_object(self):
        """Retrieve the comment and allow deletion only by its author."""
        comment = super().get_object()

        if comment.author_id != self.request.user.id:
            raise PermissionDenied(
                'Only the comment author can delete '
                'this comment.'
            )

        return comment
