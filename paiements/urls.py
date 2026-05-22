from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('etudiants/', views.liste_etudiants, name='liste_etudiants'),
    path('etudiants/ajouter/', views.ajouter_etudiant, name='ajouter_etudiant'),
    path('etudiants/<int:pk>/', views.details_etudiant, name='details_etudiant'),
    path('paiements/ajouter/', views.ajouter_paiement, name='ajouter_paiement'),
    path('impayes/', views.liste_impayes, name='liste_impayes'),
    path('recu/<int:paiement_id>/', views.generer_recu, name='generer_recu'),
    path('rappel/<int:etudiant_id>/<str:solde>/', views.generer_rappel, name='generer_rappel'),
    path('etudiants/<int:pk>/modifier/', views.modifier_etudiant, name='modifier_etudiant'),
    path('etudiants/<int:pk>/supprimer/', views.supprimer_etudiant, name='supprimer_etudiant'),
    path('paiements/<int:pk>/modifier/', views.modifier_paiement, name='modifier_paiement'),
    path('paiements/<int:pk>/supprimer/', views.supprimer_paiement, name='supprimer_paiement'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('export/etudiants/', views.export_etudiants_excel, name='export_etudiants'),
    path('export/paiements/', views.export_paiements_excel, name='export_paiements'),
    path('utilisateurs/', views.gestion_utilisateurs, name='gestion_utilisateurs'),
    path('utilisateurs/<int:user_id>/role/', views.changer_role, name='changer_role'),
]