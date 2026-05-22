from django.db import models
from django.utils.timezone import now
from django.contrib.auth.models import User

class Etudiant(models.Model):
    nom = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    date_inscription = models.DateField(default=now)

    def __str__(self):
        return f"{self.nom} ({self.email})"

class Paiement(models.Model):
    MODES = [
        ('carte', 'Carte bancaire'),
        ('especes', 'Espèces'),
        ('virement', 'Virement'),
    ]
    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='paiements')
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    date_paiement = models.DateField(default=now)
    mode_paiement = models.CharField(max_length=20, choices=MODES)
    reference = models.CharField(max_length=100, blank=True, default='')

    def __str__(self):
        return f"Paiement {self.id} - {self.etudiant.nom} : {self.montant}€"
    from django.contrib.auth.models import User

class Profil(models.Model):
    ROLES = [
        ('admin', 'Administrateur'),
        ('comptable', 'Comptable'),
    ]
    utilisateur = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLES, default='comptable')

    def __str__(self):
        return f"{self.utilisateur.username} - {self.role}"