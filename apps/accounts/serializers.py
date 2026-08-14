from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from .models import EmailVerificationToken
from .services import send_verification_email
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


User = get_user_model()



class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'is_approved')
        read_only_fields = ('id', 'is_active')


class UserCreateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(
            queryset=User.objects.all(), 
            message='A user with this email already exists.'
        )]
    )
    username = serializers.CharField(
        required=True,
        allow_blank=False,
        validators=[UniqueValidator(
            queryset=User.objects.all(), 
            message='A user with this username already exists.'
        )]
    )
    first_name = serializers.CharField(required=True, allow_blank=False)
    last_name = serializers.CharField(required=True, allow_blank=False)
    role = serializers.ChoiceField(
        choices=[('student', 'Student'), ('teacher', 'Teacher'), ('bursar', 'Bursar'), ('registrar', 'Registrar')],  # 'admin' omitted from allowed signups
        required=True,
        error_messages={
            'invalid_choice': 'Invalid role. Must be either student, teacher, bursar, or registrar.'
        }
    )
    password = serializers.CharField(
        write_only=True, 
        required=True, 
        min_length=8,
        style={'input_type': 'password'}
    )

    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'last_name', 'role', 'password')

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        email = validated_data.get('email')
        user = User.objects.create_user(
            password=password,
            is_active=False,
            **validated_data 
        )

        return user


class EmailVerifySerializer(serializers.Serializer):
    token = serializers.UUIDField()

    def validate_token(self, value):
        try:
            token = EmailVerificationToken.objects.get(id=value)
        except EmailVerificationToken.DoesNotExist:
            raise serializers.ValidationError('Invalid token')
        if not token.is_valid():
            raise serializers.ValidationError('Token is expired or already used')
        return token

    def save(self):
        token = self.validated_data['token']
        user = token.user
        user.is_active = True
        user.save(update_fields=['is_active'])
        token.mark_used()
        return user

class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        user = User.objects.filter(email=value).first()
        if not user:
            raise serializers.ValidationError("No account found with this email address.")
        if user.is_active:  # Or user.is_verified depending on your model
            raise serializers.ValidationError("This account is already verified.")
        return value        


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Additional token claims
        token['user_id'] = user.id
        token['email'] = user.email
        token['username'] = user.username
        token['role'] = getattr(user, 'role', None)
        return token

    def validate(self, attrs):
        # Base validation handles password check and user authentication
        data = super().validate(attrs)
        user = self.user

        # Account status checks
        if hasattr(user, 'is_approved') and not user.is_approved:
            raise serializers.ValidationError({'detail': 'Account is pending administrator approval.'})

        # Serialize user details
        user_data = UserSerializer(user).data
        role = user_data.get('role')

        # Determine dashboard redirection route
        if user.is_superuser or role == 'ADMIN':
            redirect_url = '/admin/dashboard/'
        elif role == 'TEACHER':
            redirect_url = '/teacher/dashboard/'
        elif role == 'BURSAR':
            redirect_url = '/bursar/dashboard/'
        elif role == 'REGISTRAR':
            redirect_url = '/registrar/dashboard/'
        elif role == 'STUDENT':
            redirect_url = '/student/dashboard/'
        else:
            redirect_url = '/dashboard/'

        # Attach custom key-values directly to response body
        data['email'] = user.email
        data['user_id'] = user.id
        data['user'] = user_data
        data['redirect_url'] = redirect_url

        return data