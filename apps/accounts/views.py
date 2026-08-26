from django.conf import settings
from rest_framework import generics, status, permissions, serializers
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework.views import APIView
from rest_framework.decorators import api_view, permission_classes
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from .models import EmailVerificationToken
from apps.accounts.services import send_verification_email
from .serializers import UserCreateSerializer, UserSerializer, EmailVerifySerializer,CustomTokenObtainPairSerializer,ResendVerificationSerializer
from .permissions import IsAdminUser, IsRegistrar
from rest_framework.generics import RetrieveUpdateDestroyAPIView
from rest_framework import status
from rest_framework.permissions import AllowAny


User = get_user_model()

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class UserCreateView(generics.CreateAPIView):
    serializer_class = UserCreateSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]



class CurrentUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class EmailVerifyView(APIView):
    permission_classes = [AllowAny]

    def _process_verification(self, token_str):
        """Helper method to execute token validation and user activation."""
        if not token_str:
            return Response(
                {"token": ["Verification token parameter is required."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = EmailVerifySerializer(data={"token": token_str})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "message": "Email verified successfully! Your account is now active and approved.",
                "email": user.email,
                "username": user.username,
            },
            status=status.HTTP_200_OK,
        )

    def get(self, request, *args, **kwargs):
        token_str = request.query_params.get("token")
        return self._process_verification(token_str)

    def post(self, request, *args, **kwargs):
        token_str = request.data.get("token")
        return self._process_verification(token_str)


class ResendVerificationView(APIView):
    def post(self, request, *args, **kwargs):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        user = User.objects.get(email=email)

        # Create a new token and send the verification email
        token = EmailVerificationToken.objects.create(user=user)
        send_verification_email(user=user, token=token)

        return Response(
            {
                'message': 'Verification email resent successfully!',
                'email': user.email,
            },
            status=status.HTTP_200_OK,
        )


class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    def get_queryset(self):
        return User.objects.all()

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'detail': 'Refresh token is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except (TokenError, InvalidToken):
            return Response({'detail': 'Invalid refresh token.'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)    

class UserDetailDeleteUpdateView(RetrieveUpdateDestroyAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    queryset = User.objects.all()
    lookup_field = 'id'