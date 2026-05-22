### 5. Formulaires (`paiements/forms.py`)
from django import forms
from .models import Etudiant, Paiement

class EtudiantForm(forms.ModelForm):
    class Meta:
        model = Etudiant
        fields = ['nom', 'email']

class PaiementForm(forms.ModelForm):
    class Meta:
        model = Paiement
        fields = ['etudiant', 'montant', 'mode_paiement', 'reference']
        labels = {
            'mode_paiement': 'Mode de paiement',
        }


