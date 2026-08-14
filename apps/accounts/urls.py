from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import CustomTokenObtainPairView, EmailVerifyView, ResendVerificationView, UserCreateView, CurrentUserView, UserDetailDeleteUpdateView, UserListView, LogoutView

urlpatterns = [
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('verify-email/', EmailVerifyView.as_view(), name='verify_email'),
    path('users/', UserCreateView.as_view(), name='user_create'),
    path('users/me/', CurrentUserView.as_view(), name='user_me'),
    path('users/list/', UserListView.as_view(), name='user_list'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('users/<int:id>/', UserDetailDeleteUpdateView.as_view(), name='user_detail_delete_update'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend_verification')
]
