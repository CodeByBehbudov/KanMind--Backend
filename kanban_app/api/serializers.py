from rest_framework import serializers

from auth_app.models import User
from ..models import Board, Task, Comment


class BoardSerializer(serializers.ModelSerializer):
    """Serialize board information and task statistics."""

    member_count = serializers.IntegerField(
        source='members.count', read_only=True
    )
    ticket_count = serializers.IntegerField(
        source='tasks.count', read_only=True
    )
    tasks_to_do_count = serializers.SerializerMethodField()
    tasks_high_prio_count = serializers.SerializerMethodField()

    class Meta:
        model = Board
        fields = (
            'id',
            'title',
            'member_count',
            'ticket_count',
            'tasks_to_do_count',
            'tasks_high_prio_count',
            'owner_id',
        )
        read_only_fields = fields

    def get_tasks_to_do_count(self, obj):
        return obj.tasks.filter(status='to-do').count()

    def get_tasks_high_prio_count(self, obj):
        return obj.tasks.filter(priority='high').count()


class BoardCreateSerializer(serializers.ModelSerializer):
    """Validate data for creating a board."""

    class Meta:
        model = Board
        fields = ('title', 'members')


class UserSerializer(serializers.ModelSerializer):
    """Serialize basic user information."""

    class Meta:
        model = User
        fields = ('id', 'email', 'fullname')
        read_only_fields = fields


class TaskSerializer(serializers.ModelSerializer):
    """Serialize task information."""

    assignee = UserSerializer(read_only=True)
    reviewer = UserSerializer(read_only=True)
    comments_count = serializers.IntegerField(
        source='comments.count', read_only=True
    )

    class Meta:
        model = Task
        fields = (
            'id',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'reviewer',
            'due_date',
            'comments_count',
        )
        read_only_fields = fields


class BoardDetailSerializer(serializers.ModelSerializer):
    """Serialize board details, members and tasks."""

    members = UserSerializer(many=True, read_only=True)
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = (
            'id',
            'title',
            'owner_id',
            'members',
            'tasks',
        )
        read_only_fields = fields


class BoardUpdateSerializer(serializers.ModelSerializer):
    """Validate and serialize board updates."""

    owner_data = UserSerializer(
        source='owner', read_only=True
    )
    members_data = UserSerializer(
        source='members', many=True, read_only=True
    )

    class Meta:
        model = Board
        fields = (
            'id',
            'title',
            'members',
            'owner_data',
            'members_data',
        )
        extra_kwargs = {
            'members': {'write_only': True},
        }


class TaskListSerializer(TaskSerializer):
    """Serialize tasks with their board ID."""

    class Meta(TaskSerializer.Meta):
        fields = TaskSerializer.Meta.fields + ('board',)
        read_only_fields = fields


class TaskCreateSerializer(serializers.ModelSerializer):
    """Validate data for creating tasks."""

    assignee_id = serializers.PrimaryKeyRelatedField(
        source='assignee',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    reviewer_id = serializers.PrimaryKeyRelatedField(
        source='reviewer',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Task
        fields = (
            'board',
            'title',
            'description',
            'status',
            'priority',
            'assignee_id',
            'reviewer_id',
            'due_date',
        )

    def validate(self, attrs):
        """Ensure assignees and reviewers belong to the selected board."""
        board = attrs['board']
        for role in ('assignee', 'reviewer'):
            user = attrs.get(role)

            if user and not board.members.filter(
                id=user.id
            ).exists():
                raise serializers.ValidationError({
                    f'{role}_id': 'User must be a board member.'
                })

        return attrs


class TaskUpdateSerializer(serializers.ModelSerializer):
    """Validate and serialize task updates."""

    assignee = UserSerializer(read_only=True)
    reviewer = UserSerializer(read_only=True)

    assignee_id = serializers.PrimaryKeyRelatedField(
        source='assignee',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    reviewer_id = serializers.PrimaryKeyRelatedField(
        source='reviewer',
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
    )

    class Meta:
        model = Task
        fields = (
            'id',
            'title',
            'description',
            'status',
            'priority',
            'assignee',
            'reviewer',
            'assignee_id',
            'reviewer_id',
            'due_date',
        )
        read_only_fields = (
            'id',
            'assignee',
            'reviewer',
        )

    def validate(self, attrs):
        """Prevent board changes and validate assigned users."""
        board = self.instance.board
        self._validate_board(board)
        self._validate_assignees(attrs, board)
        return attrs

    def _validate_board(self, board):
        """Reject attempts to move a task to another board."""
        if str(self.initial_data.get('board', board.id)) != str(board.id):
            raise serializers.ValidationError({
                'board': 'The board cannot be changed.'
            })

    @staticmethod
    def _validate_assignees(attrs, board):
        """Reject assignees and reviewers who are not board members."""
        for role in ('assignee', 'reviewer'):
            user = attrs.get(role)

            if user and not board.members.filter(
                id=user.id
            ).exists():
                raise serializers.ValidationError({
                    f'{role}_id': 'User must be a board member.'
                })


class CommentSerializer(serializers.ModelSerializer):
    """Validate and serialize task comments."""

    author = serializers.CharField(
        source='author.fullname',
        read_only=True,
    )

    class Meta:
        model = Comment
        fields = (
            'id',
            'created_at',
            'author',
            'content',
        )
        read_only_fields = (
            'id',
            'created_at',
            'author',
        )
        extra_kwargs = {
            'content': {
                'required': True,
                'allow_blank': False,
            },
        }
