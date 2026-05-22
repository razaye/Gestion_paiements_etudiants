from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Etudiant, Paiement

@admin.register(Etudiant)
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ('nom', 'email', 'date_inscription')

@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = ('id', 'etudiant', 'montant', 'date_paiement', 'mode_paiement')
    list_filter = ('mode_paiement', 'date_paiement')
