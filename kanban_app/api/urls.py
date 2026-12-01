from django.urls import path

from .views import (
    BoardListView,
    BoardDetailView,
    AssignedTasksView,
    ReviewingTasksView,
    TaskCreateView,
    TaskUpdateView,
    CommentListCreateView,
    CommentDeleteView,
)


urlpatterns = [
    path('boards/', BoardListView.as_view(), name='boards'),
    path(
        'boards/<int:pk>/',
        BoardDetailView.as_view(),
        name='board-detail',
    ),
    path(
        'tasks/assigned-to-me/',
        AssignedTasksView.as_view(),
        name='assigned-to-me',
    ),
    path(
        'tasks/reviewing/',
        ReviewingTasksView.as_view(),
        name='reviewing',
    ),
    path(
        'tasks/',
        TaskCreateView.as_view(),
        name='task-create',
    ),
    path(
        'tasks/<int:pk>/',
        TaskUpdateView.as_view(),
        name='task-detail',
    ),
    path(
        'tasks/<int:task_id>/comments/',
        CommentListCreateView.as_view(),
        name='task-comments',
    ),
    path(
        'tasks/<int:task_id>/comments/<int:comment_id>/',
        CommentDeleteView.as_view(),
        name='comment-detail',
    ),
]
