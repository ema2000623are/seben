"""URLs publiques et espace cabinet."""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("connexion/", views.SebenLoginView.as_view(), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("clients/", views.clients_list, name="clients"),
    path("clients/nouveau/", views.client_create, name="client_create"),
    path("clients/<int:pk>/", views.client_detail, name="client_detail"),
    path("clients/<int:pk>/modifier/", views.client_update, name="client_update"),
    path("clients/<int:pk>/statut/", views.client_toggle_status, name="client_toggle_status"),
    path("clients/<int:pk>/portail/regenerer/", views.regenerate_portal, name="regenerate_portal"),
    path("clients/<int:pk>/relance/", views.reminder, name="reminder"),
    path("clients/<int:pk>/relance/envoyee/", views.reminder_sent, name="reminder_sent"),
    path("clients/<int:pk>/periode/<str:period>/statut/<str:code>/", views.item_status, name="item_status"),
    path("clients/<int:pk>/periode/<str:period>/notes/", views.save_notes, name="save_notes"),
    path("clients/<int:pk>/periode/<str:period>/depot/<str:code>/", views.upload_document, name="upload_document"),
    path("documents/", views.documents, name="documents"),
    path("documents/<int:pk>/telecharger/", views.document_download, name="document_download"),
    path("documents/<int:pk>/supprimer/", views.document_delete, name="document_delete"),
    path("echeances/", views.deadlines, name="deadlines"),
    path("journal/", views.journal, name="journal"),
    path("abonnement/", views.billing, name="billing"),
    path("parametres/", views.settings_view, name="settings"),
    path("exports/clients.csv", views.export_clients_csv, name="export_clients_csv"),
    path("exports/sauvegarde.json", views.export_backup, name="export_backup"),
    path("p/<uuid:token>/", views.portal, name="portal"),
]
