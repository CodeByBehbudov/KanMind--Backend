from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404

from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import User
from .serializers import (
    EmailCheckSerializer,
    LoginSerializer,
    RegistrationSerializer,
)


class RegistrationView(APIView):
    """Register a new user and return an authentication token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)

        data = {
            'token': token.key,
            'fullname': user.fullname,
            'email': user.email,
            'user_id': user.id,
        }
        return Response(data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """Authenticate a user and return an authentication token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = self._authenticate_user(
            request, serializer.validated_data
        )

        if user is None:
            return Response(
                {'detail': 'Invalid email or password.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return self._create_token_response(user)

    @staticmethod
    def _authenticate_user(request, credentials):
        return authenticate(
            request=request,
            email=credentials['email'],
            password=credentials['password'],
        )

    @staticmethod
    def _create_token_response(user):
        token, _ = Token.objects.get_or_create(user=user)
        data = {
            'token': token.key,
            'fullname': user.fullname,
            'email': user.email,
            'user_id': user.id,
        }
        return Response(data, status=status.HTTP_200_OK)


class EmailCheckView(APIView):
    """Check whether a registered email exists."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        email = serializers.EmailField().run_validation(
            request.query_params.get('email', '')
        )

        user = get_object_or_404(User, email=email)
        serializer = EmailCheckSerializer(user)

        return Response(serializer.data, status=status.HTTP_200_OK)
