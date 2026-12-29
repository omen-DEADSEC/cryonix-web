from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("requests/", views.AccountRequestView.as_view(), name="request"),
    path("community/consent/", views.ConsentView.as_view(), name="consent"),
    path("community/send-code/", views.SendPhoneCodeView.as_view(), name="send-code"),
    path("community/sign-up/", views.CommunitySignUpView.as_view(), name="sign-up"),
    path("community/sign-in/code/", views.SignInCodeView.as_view(), name="sign-in-code"),
    path("community/sign-in/", views.CommunitySignInView.as_view(), name="community-sign-in"),
]
