from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register, name='register'),
    path('home/', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('prompts/add/', views.add_prompt, name='add_prompt'),
    path('prompts/edit/', views.choose_edit_prompt, name='edit_prompt'),
    path('prompts/edit/<int:prompt_id>/', views.edit_prompt, name='edit_prompt_detail'),
    path('prompts/delete/', views.choose_delete_prompt, name='delete_prompt'),
    path('prompts/delete/<int:prompt_id>/', views.delete_prompt, name='delete_prompt_detail'),
    path('users/<int:user_id>/follow/', views.follow_user, name='follow_user'),
    path('users/<int:user_id>/unfollow/', views.unfollow_user, name='unfollow_user'),
]
