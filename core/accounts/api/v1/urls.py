from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

app_name = "api-v1"
urlpatterns = [
    # registeration
    path("registeration/", views.RegistationApiView.as_view(), name="registeration"),
    # login with token
    path("token/login", views.CostumObtainAuthToken.as_view(), name="token-login"),
    # login with jwt
    path("jwt/create/", views.CostumTokenObtainPairView.as_view(), name="jwt-create"),
    path("jwt/refresh/", TokenRefreshView.as_view(), name="jwt-refresh"),
    # logouth token
    path("token/logout", views.CostumDiscardAuthToken.as_view(), name="token-logout"),
    # change password
    path(
        "change-password/",
        views.ChangePasswordApiView.as_view(),
        name="change-password",
    ),
    # profile endpoint
    path("profile/", views.ProfileAPIView.as_view(), name="profile"),
    # activation email
    path(
        "activation/confirm/<str:token>",
        views.ActivationAPIView.as_view(),
        name="activation",
    ),
    path(
        "activation/resend/",
        views.ActivationResendAPIView.as_view(),
        name="activation-resend",
    ),
]
