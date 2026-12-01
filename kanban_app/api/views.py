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
        user = self.request.user

        return Board.objects.filter(
            Q(owner=user) | Q(members=user)
        ).distinct()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BoardCreateSerializer
        return BoardSerializer

    def create(self, request, *args, **kwargs):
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
        if self.request.method == 'PATCH':
            return BoardUpdateSerializer
        return BoardDetailSerializer

    def get_object(self):
        board = super().get_object()
        user = self.request.user

        if board.owner_id == user.id:
            return board

        if self.request.method == 'DELETE':
            raise PermissionDenied(
                'Only the board owner can delete this board.'
            )

        if board.members.filter(id=user.id).exists():
            return board

        raise PermissionDenied(
            'You do not have access to this board.'
        )


class AssignedTasksView(ListAPIView):
    """List tasks assigned to the authenticated user."""

    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(
            assignee=self.request.user
        )


class ReviewingTasksView(ListAPIView):
    """List tasks requiring review by the authenticated user."""

    serializer_class = TaskListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(
            reviewer=self.request.user
        )


class TaskCreateView(CreateAPIView):
    """Create a task on an accessible board."""

    queryset = Task.objects.all()
    serializer_class = TaskCreateSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        board_id = serializers.IntegerField(
            min_value=1
        ).run_validation(request.data.get('board'))

        board = get_object_or_404(Board, pk=board_id)
        user = request.user

        if not board.members.filter(id=user.id).exists():
            raise PermissionDenied(
                'You do not have access to this board.'
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = serializer.save(creator=user)

        return Response(
            TaskListSerializer(task).data,
            status=status.HTTP_201_CREATED,
        )


class TaskUpdateView(RetrieveUpdateDestroyAPIView):
    """Update or delete an existing task."""

    queryset = Task.objects.all()
    serializer_class = TaskUpdateSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['patch', 'delete', 'options']

    def get_object(self):
        task = super().get_object()
        user = self.request.user

        if self.request.method == 'DELETE':
            if (
                task.creator_id == user.id
                or task.board.owner_id == user.id
            ):
                return task

            raise PermissionDenied(
                'Only the task creator or board owner '
                'can delete this task.'
            )

        if task.board.members.filter(id=user.id).exists():
            return task

        raise PermissionDenied(
            'You do not have access to this task.'
        )


class CommentListCreateView(ListCreateAPIView):
    """List and create comments for a task."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]

    def get_task(self):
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
        task = self.get_task()

        return Comment.objects.filter(
            task=task
        ).order_by('created_at', 'id')

    def create(self, request, *args, **kwargs):
        task = self.get_task()

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        serializer.save(
            task=task,
            author=request.user,
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class CommentDeleteView(DestroyAPIView):
    """Delete a comment owned by the authenticated user."""

    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'comment_id'

    def get_queryset(self):
        return Comment.objects.filter(
            task_id=self.kwargs['task_id']
        )

    def get_object(self):
        comment = super().get_object()

        if comment.author_id != self.request.user.id:
            raise PermissionDenied(
                'Only the comment author can delete '
                'this comment.'
            )

        return comment
