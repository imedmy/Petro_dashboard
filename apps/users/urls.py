# apps/users/urls.py
from django.urls import path
from . import views
from core import permissions_views  # [UPGRADE-V2]
from . import session_views  # [UPGRADE-ADMIN]

app_name = 'users'

urlpatterns = [

    # [UPGRADE-ADMIN] Administration : sessions et connexions (réservé aux administrateurs)
    path('sessions/', session_views.sessions_page, name='sessions'),
    path('api/sessions/', session_views.api_sessions, name='api_sessions'),
    path('api/sessions/<int:pk>/kick/', session_views.api_kick_session, name='api_kick_session'),
    path('api/sessions/user/<int:user_id>/kick/', session_views.api_kick_user, name='api_kick_user'),
    path('api/sessions/user/<int:user_id>/block/', session_views.api_toggle_block, name='api_toggle_block'),
    path('api/sessions/kick-others/', session_views.api_kick_others, name='api_kick_others'),
    path('', views.user_list_view, name='user_list'),
    path('create/', views.user_create_view, name='user_create'),
    path('edit/<int:user_id>/', views.user_edit_view, name='user_edit'),
    path('delete/<int:user_id>/', views.user_delete_view, name='user_delete'),
    path('permissions/', permissions_views.permissions_matrix_view, name='permissions'),
    
    # APIs
    path('api/pages/', views.api_pages, name='api_pages'),
    path('api/save-permission/', views.api_save_permission, name='api_save_permission'),
    path('api/delete-permission/<int:perm_id>/', views.api_delete_permission, name='api_delete_permission'),
]