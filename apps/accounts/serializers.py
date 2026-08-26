from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import request, serializers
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

    is_approved = serializers.BooleanField(read_only=True, default=True)

    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'last_name', 'role', 'password', 'is_approved')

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
        is_approved = validated_data.get('is_approved', True)
        user = User.objects.create_user(
            password=password,
            is_active=False,
            is_approved=is_approved,
            **validated_data 
        )

        return user


class EmailVerifySerializer(serializers.Serializer):
    token = serializers.UUIDField(required=True)

    def validate_token(self, value):
        # Look up token by ID/Key
        try:
            token_obj = EmailVerificationToken.objects.get(id=value)  # Adjust to key=value if using a string key
        except EmailVerificationToken.DoesNotExist:
            raise serializers.ValidationError("Invalid or non-existent token.")

        # Check expiration / usage status
        if hasattr(token_obj, "is_valid") and not token_obj.is_valid():
            raise serializers.ValidationError("Token is expired or has already been used.")

        return token_obj

    def save(self, **kwargs):
        token_obj = self.validated_data["token"]
        user = token_obj.user

        # 1. Update BOTH active and approved flags
        user.is_active = True
        user.is_approved = True
        user.save(update_fields=["is_active", "is_approved"])

        # 2. Mark token used (or delete if mark_used isn't defined)
        if hasattr(token_obj, "mark_used"):
            token_obj.mark_used()
        else:
            token_obj.delete()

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