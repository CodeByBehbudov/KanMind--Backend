from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers

from ..models import User


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate registration data and create users."""

    password = serializers.CharField(
        write_only=True, trim_whitespace=False
    )
    repeated_password = serializers.CharField(
        write_only=True, trim_whitespace=False
    )

    class Meta:
        model = User
        fields = (
            'fullname', 'email', 'password',
            'repeated_password',
        )

    def validate(self, attrs):
        """Check password confirmation and apply Django password rules."""
        if attrs['password'] != attrs['repeated_password']:
            raise serializers.ValidationError(
                {'repeated_password': 'Passwords do not match.'}
            )
        user = User(email=attrs['email'], fullname=attrs['fullname'])
        try:
            validate_password(attrs['password'], user=user)
        except ValidationError as error:
            raise serializers.ValidationError(
                {'password': error.messages}
            ) from error
        return attrs

    def create(self, validated_data):
        """Remove password confirmation and create a user securely."""
        validated_data.pop('repeated_password')
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    """Validate login credentials."""

    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True, trim_whitespace=False
    )


class EmailCheckSerializer(serializers.ModelSerializer):
    """Serialize user information for email lookup."""

    class Meta:
        model = User
        fields = ('id', 'email', 'fullname')
        read_only_fields = fields
